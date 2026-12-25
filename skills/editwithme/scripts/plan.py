"""Validate a project edit in output-frame units before opening an encoder."""

import json
import math
import re
from fractions import Fraction
from pathlib import Path

from media import (
    AUDIO,
    STILLS,
    VIDEO,
    Error,
    covers_audio,
    duration,
    local,
    need,
    probe,
    streams,
)

RATES = ("24", "25", "30", "48", "50", "60", "24000/1001", "30000/1001", "60000/1001")


def keys(obj, required, optional="", where="plan"):
    need(isinstance(obj, dict), f"{where} must be an object.")
    missing = set(required.split()) - obj.keys()
    extra = obj.keys() - set((required + " " + optional).split())
    need(not missing, f"{where} missing {', '.join(sorted(missing))}.")
    need(not extra, f"{where} unknown field(s): {', '.join(sorted(extra))}.")
    return obj


def read(path):
    def strict(pairs):
        data = {}
        for name, value in pairs:
            need(name not in data, f"Repeated field {name}.")
            data[name] = value
        return data

    need(path.stat().st_size <= 4_000_000, "Split large timelines into scenes.")
    return json.loads(
        path.read_text(encoding="utf-8"),
        object_pairs_hook=strict,
        parse_constant=lambda _: invalid("Use finite numbers."),
    )


def invalid(message):
    raise Error(message)


def array(value, name, count=None):
    need(
        isinstance(value, list) and (count is None or len(value) == count), f"Invalid {name} array."
    )
    return value


def integer(value, name, low=0, high=10_000_000):
    need(
        type(value) is int and low <= value <= high,
        f"Invalid {name}. Expected an integer from {low} to {high}.",
    )
    return value


def number(value, name, low=0, high=1):
    need(
        type(value) in (float, int) and low <= value <= high,
        f"{name} must be between {low} and {high}.",
    )
    return value


def label(value, name):
    need(
        isinstance(value, str)
        and 0 < len(value.strip()) <= 512
        and all(ord(c) >= 32 for c in value),
        f"Provide a short {name} on one line.",
    )
    return value


def point(value):
    return [number(v, "anchor") for v in array(value, "anchor", 2)]


def region(value, size, inside=False):
    coords = [
        number(n, "guide coordinate") * size[i % 2] for i, n in enumerate(array(value, "box", 4))
    ]
    lo, hi = (math.ceil, math.floor) if inside else (math.floor, math.ceil)
    box = [lo(coords[0]), lo(coords[1]), hi(coords[2]), hi(coords[3])]
    need(box[2] - box[0] >= 2 and box[3] - box[1] >= 2, "A box needs positive width and height.")
    return box


def contains(big, small):
    return big[0] <= small[0] and big[1] <= small[1] and big[2] >= small[2] and big[3] >= small[3]


def overlap(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def interval(event, total):
    start = integer(event["at"], "at")
    end = start + integer(event["frames"], "frames", 1)
    need(end <= total, "Event runs past the end of the cut.")
    return start, end


def caption_layout(root, style, size):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError as exc:
        raise Error("Burning captions needs Pillow. Omit caption_style for SRT only.") from exc
    keys(style, "font px center", "stroke fill lines", "caption_style")
    file = local(root, style["font"], {".ttf", ".otf"})
    px = integer(style["px"], "font size", 8, min(600, size[1]))
    stroke = integer(style.get("stroke", 0), "stroke", 0, 40)
    lines = integer(style.get("lines", 2), "lines", 1, 5)
    fill = style.get("fill", "#ffffff")
    need(isinstance(fill, str) and re.fullmatch("#[a-fA-F0-9]{6}", fill), "Use #RRGGBB for fill.")
    cx, cy = (round(n * d) for n, d in zip(point(style["center"]), size))
    font = ImageFont.truetype(str(file), px)
    options = {"font": font, "stroke_width": stroke, "align": "center", "spacing": round(px * 0.21)}

    def make(text):
        need(len(text.splitlines()) <= lines, "Recompose the caption into fewer lines.")
        # Pad before computing painted bounds, so an off-canvas caption cannot pass via clipping.
        scratch = ImageDraw.Draw(Image.new("L", (1, 1)))
        x, y, r, b = scratch.multiline_textbbox((0, 0), text, **options)
        need(
            r - x <= size[0] + 8 and b - y <= size[1] + 8,
            "Caption exceeds the canvas. Split the phrase.",
        )
        pad = px + stroke + 4
        image = Image.new("RGBA", (math.ceil(r - x) + 2 * pad, math.ceil(b - y) + 2 * pad))
        ImageDraw.Draw(image).multiline_text(
            (pad - x, pad - y), text, fill=fill, stroke_fill="#000000", **options
        )
        visible = image.getchannel("A").getbbox()
        need(
            visible
            and min(visible[:2]) > 0
            and visible[2] < image.width
            and visible[3] < image.height,
            "Caption is empty or clipped.",
        )
        image = image.crop(visible)
        # Even placement and dimensions keep chroma alignment explicit.
        left = 2 * round((cx - image.width / 2) / 2)
        top = 2 * round((cy - image.height / 2) / 2)
        return image, [left, top, left + image.width, top + image.height]

    return make


class Plan:
    def __init__(self, path, *, data=None):
        self.path = Path(path).resolve()
        self.root = self.path.parent
        data = self.data = keys(
            read(self.path) if data is None else data,
            "size fps shots",
            "guide protect layers captions caption_style bed placement markers",
        )
        self.placement = label(data.get("placement", "local review"), "placement")
        self.size = [integer(n, "canvas", 64, 8192) for n in array(data["size"], "size", 2)]
        need(all(n % 2 == 0 for n in self.size), "Use even output dimensions.")
        need(str(data["fps"]) in RATES, "Use a supported fps. " + ", ".join(RATES))
        self.rate = Fraction(data["fps"])
        self.sources = {}
        self.warnings = []
        self.spans = []
        self.total = 0
        for i, shot in enumerate(array(data["shots"], "shots")):
            keys(shot, "file in frames", "fit anchor gain_db mute beat crop", "shot")
            fit = shot.get("fit", "cover")
            need(fit in ("cover", "contain"), "Choose cover or contain.")
            if "anchor" in shot:
                point(shot["anchor"])
                need(fit == "cover", "Anchor applies to cover only.")
            if "beat" in shot:
                label(shot["beat"], "beat")
            self.audio_settings(shot)
            clip = self.source(shot, "video")
            if "crop" in shot:
                # The renderer crops after FFmpeg's automatic display rotation.
                v = clip["video"][0]
                width, height = v["width"], v["height"]
                rotate = next(
                    (d["rotation"] for d in v.get("side_data_list", []) if "rotation" in d), 0
                )
                need(rotate % 90 == 0, "Conform unusual rotation before cropping.")
                if rotate % 180:
                    width, height = height, width
                x, y, w, h = [integer(n, "crop") for n in array(shot["crop"], "crop", 4)]
                need(
                    all(v % 2 == 0 for v in (x, y, w, h))
                    and w >= 2
                    and h >= 2
                    and x + w <= width
                    and y + h <= height,
                    "Use an even [left, top, width, height] crop inside the upright picture.",
                )
            if not clip["audio"] and not shot.get("mute"):
                self.warnings.append(f"Shot {i + 1} has no audio. Inserting silence.")
            self.spans.append({**shot, "at": self.total, "end": self.total + shot["frames"]})
            self.total += shot["frames"]
        need(self.total > 0, "Add at least one shot.")
        if "bed" in data:
            bed = keys(data["bed"], "file in gain_db", where="bed")
            self.audio_settings(bed)
            self.source({**bed, "frames": self.total}, "audio")
        self.markers = array(data.get("markers", []), "markers")
        for marker in self.markers:
            keys(marker, "at frames label", "kind", "marker")
            interval(marker, self.total)
            label(marker["label"], "marker label")
            need(marker.get("kind", "note") in ("sound", "picture", "note"), "Invalid marker kind.")
        self.guide = None
        self.protected = []
        self.art = []
        self.captions = array(data.get("captions", []), "captions")
        if "guide" in data:
            g = keys(data["guide"], "box source", where="guide")
            self.guide = region(g["box"], self.size, True)
            label(g["source"], "guide source")
        else:
            self.warnings.append("No placement guide supplied. Check framing in the destination.")
        for rect in array(data.get("protect", []), "protect"):
            keys(rect, "box label at frames", where="protected subject")
            interval(rect, self.total)
            self.protected.append(
                {
                    **rect,
                    "box": region(rect["box"], self.size),
                    "label": label(rect["label"], "protected subject"),
                }
            )
            if self.guide and not contains(self.guide, self.protected[-1]["box"]):
                self.warnings.append(
                    f"Review {rect['label']} outside the inner guide at frame {rect['at']}."
                )
        for layer in array(data.get("layers", []), "layers"):
            keys(layer, "file at frames box", "in role", "layer")
            role = layer.get("role", "overlay")
            need(role in ("overlay", "cutaway"), "Choose overlay or cutaway.")
            interval(layer, self.total)
            self.source(layer, "video", layer=True)
            area = region(layer["box"], self.size, True)
            # The overlay filter works on even pixel coordinates in yuv420p.
            area = [n + n % 2 if i < 2 else n - n % 2 for i, n in enumerate(area)]
            need(area[2] - area[0] >= 2 and area[3] - area[1] >= 2, "Layer too small.")
            self.add_art(layer, area, role)
        style = data.get("caption_style")
        if "caption_style" in data:
            need(self.captions, "No captions to style.")
            self.make_caption = caption_layout(self.root, style, self.size)
        end = 0
        for cue in self.captions:
            keys(cue, "at frames text", where="caption")
            start, stop = interval(cue, self.total)
            need(start >= end, "Order captions without overlaps.")
            end = stop
            text = cue["text"]
            need(
                isinstance(text, str)
                and len(text) <= 1024
                and text.strip()
                and "\r" not in text
                and "-->" not in text
                and all(t.strip() for t in text.split("\n"))
                and all(ord(c) >= 32 or c == "\n" for c in text),
                "Invalid subtitle text or blank line.",
            )
            if style:
                _, area = self.make_caption(text)
                self.add_art(cue, area, "caption")
        if self.captions and not style:
            self.warnings.append("SRT only. The player sets caption placement.")
        self.warnings = list(dict.fromkeys(self.warnings))

    def audio_settings(self, entry):
        need(type(entry.get("mute", False)) is bool, "mute must be true or false.")
        number(entry.get("gain_db", 0), "gain_db", -90, 12)
        need(not (entry.get("mute") and "gain_db" in entry), "Set mute or gain.")

    def source(self, entry, kind, layer=False):
        name = entry["file"]
        start = integer(entry.get("in", 0), "in")
        frames = integer(entry["frames"], "frames", 1)
        path = local(self.root, name, AUDIO if kind == "audio" else VIDEO | STILLS)
        still = path.suffix.lower() in STILLS
        need(not still or start == 0, "Still images start at 0.")
        if name not in self.sources:
            info = probe(path)
            v, a = streams(info, "video"), streams(info, "audio")
            self.sources[name] = {
                "info": info,
                "file": path,
                "still": still,
                "video": v,
                "audio": a,
            }
        src = self.sources[name]
        need(len(src[kind]) == 1, f"Use one {kind} stream for {name}.")
        track = src[kind][0]
        if kind == "video":
            need(
                track.get("sample_aspect_ratio", "1:1") in ("1:1", "0:1", "N/A"),
                f"Conform non-square pixels before editing {name}.",
            )
            need(
                track.get("color_transfer")
                not in ("smpte2084", "arib-std-b67", "log100", "log316", "smpte428")
                and track.get("color_primaries") not in ("bt2020", "smpte432", "smpte431")
                and "bt2020" not in track.get("color_space", "")
                and not any(
                    "dovi" in d.get("side_data_type", "").lower()
                    for d in track.get("side_data_list", [])
                ),
                f"Use a color-managed conversion or native HDR project for {name}.",
            )
            if not still and not track.get("color_transfer"):
                self.warnings.append(
                    f"{name} has no transfer tag. Check for log/HDR and confirm SDR before use."
                )
            if not still and track.get("r_frame_rate") != track.get("avg_frame_rate"):
                self.warnings.append(f"Check variable source cadence and sync for {name}.")
        if kind == "audio" or not layer and not entry.get("mute"):
            need(
                len(src["audio"]) <= 1
                and all(t.get("channels", 0) in (1, 2) for t in src["audio"]),
                f"Select and mix multi-track or surround audio before using {name}.",
            )
        if not still:
            need(
                float(Fraction(start + frames, 1) / self.rate)
                <= duration(src["info"], track) + 0.001,
                f"Source range exceeds {name} at {self.rate} fps.",
            )
        if (
            kind == "video"
            and not layer
            and not entry.get("mute")
            and src["audio"]
            and not covers_audio(src, start, start + frames, self.rate)
        ):
            self.warnings.append(
                f"Check sound coverage and offsets in {name}. The mix can include silent padding."
            )
        return src

    def add_art(self, event, area, role):
        if role != "cutaway":
            need(
                self.guide and contains(self.guide, area),
                f"{role} at frame {event['at']} needs a guide and must fit inside it. Bounds {area}.",
            )
        for other in self.protected + self.art:
            if (
                event["at"] >= other["at"] + other["frames"]
                or other["at"] >= event["at"] + event["frames"]
            ):
                continue
            if (role == "cutaway" and other.get("role")) or other.get("role") == "cutaway":
                continue
            need(
                not overlap(other["box"], area),
                f"{role} at frame {event['at']} intersects {other.get('label', other.get('role'))}.",
            )
        self.art.append({**event, "box": area, "role": role})

    def handoff(self):
        return {
            "placement": self.placement,
            "size": self.size,
            "fps": str(self.rate),
            "frames": self.total,
            "seconds": float(self.total / self.rate),
            "timeline": "zero-based output frames, end exclusive",
            "shots": self.spans,
            "markers": self.markers,
            "silent_sources": [name for name, src in self.sources.items() if not src["audio"]],
            "stills": [name for name, src in self.sources.items() if src["still"]],
            "guide": self.data.get("guide"),
            "safe_pixels": self.guide,
            "protect_pixels": self.protected,
            "layers_pixels": self.art,
            "captions": self.captions,
            "caption_style": self.data.get("caption_style"),
            "bed": self.data.get("bed"),
            "warnings": self.warnings,
            "status": "plan only, verify picture, sound and permissions separately",
        }

    def srt(self):
        def stamp(frame):
            ms = round(frame * 1000 / self.rate)
            h, m = divmod(ms, 3600000)
            minutes, m = divmod(m, 60000)
            sec, ms = divmod(m, 1000)
            return f"{h:02}:{minutes:02}:{sec:02},{ms:03}"

        return "".join(
            f"{i}\n{stamp(c['at'])} --> {stamp(c['at'] + c['frames'])}\n{c['text']}\n\n"
            for i, c in enumerate(self.captions, 1)
        )
