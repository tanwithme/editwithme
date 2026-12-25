"""Look inside an edit without rendering it or guessing the words in the room."""

import re
import unicodedata
from fractions import Fraction
from itertools import pairwise

from captions import cues
from media import AUDIO, duration, file_digest, local, need, probe, streams
from openings import prepare
from plan import RATES, Plan, array, integer, interval, label, number, read


def words(text):
    text = unicodedata.normalize("NFKC", text).casefold().replace("’", "").replace("'", "")
    return re.findall(r"[^\W_]+", text)


def matches(cues, query, rate, max_gap):
    tokens, owner = [], []
    for i, cue in enumerate(cues):
        parts = words(cue["text"])
        tokens.extend(parts)
        owner.extend([i] * len(parts))
    last = None
    for i in range(len(tokens) - len(query) + 1):
        if tokens[i : i + len(query)] != query:
            continue
        first, end = owner[i], owner[i + len(query) - 1]
        if (first, end) == last:
            continue
        last = first, end
        group = cues[first : end + 1]
        if any(b["at"] - (a["at"] + a["frames"]) > max_gap * rate for a, b in pairwise(group)):
            continue
        yield group[0]["at"], group[-1]["at"] + group[-1]["frames"], [c["text"] for c in group]


def mapping(path):
    data = read(path)
    need(isinstance(data, dict), "Choose a plan or a rendered timeline.")
    if "timeline" not in data:
        return Plan(path, data=data).handoff(), "current plan"
    # An archived map must work offline. Read only the map and never follow its file names.
    need(
        data.get("timeline") == "zero-based output frames, end exclusive"
        and data.get("fps") in RATES,
        "Unrecognized timeline or rate.",
    )
    total = integer(data.get("frames"), "frames", 1, 10**12)
    opening = data.get("opening", {})
    need(isinstance(opening, dict), "Invalid opening.")
    for name in ("stills", "silent_sources"):
        need(
            all(isinstance(f, str) for f in array(data.get(name, []), name)), "Invalid source list."
        )
    for name in ("shots", "layers_pixels", "captions"):
        need(name in data, f"Missing {name} in the saved timeline.")
    if data.get("bed") is not None:
        bed = data["bed"]
        need(isinstance(bed, dict), "Invalid bed.")
        label(bed.get("file"), "bed file")
        integer(bed.get("in"), "bed in")
    previous = 0
    for name in ("shots", "layers_pixels", "markers", "captions"):
        for row in array(data.get(name, []), name):
            need(isinstance(row, dict) and "at" in row and "frames" in row, "Invalid map row.")
            interval(row, total)
            if name == "captions":
                need(isinstance(row.get("text"), str), "Missing caption text.")
                need(row["at"] >= previous, "Captions are out of order or overlapping.")
                previous = row["at"] + row["frames"]
            elif name == "layers_pixels":
                need(row.get("role") in ("overlay", "cutaway", "caption"), "Invalid layer.")
                if row["role"] != "caption":
                    label(row.get("file"), "layer file")
                    integer(row.get("in", 0), "layer in")
            elif name == "markers":
                label(row.get("label"), "marker")
    for group, length in [
        (data.get("shots"), total),
        (opening.get("picture", []), opening.get("join", 0)),
    ]:
        at = 0
        for row in array(group, "shots"):
            need(isinstance(row, dict) and row.get("at") == at, "Invalid shot order.")
            integer(row.get("in"), "in")
            at += integer(row.get("frames"), "frames", 1)
            label(row.get("file"), "file")
            if "beat" in row:
                label(row["beat"], "shot note")
        if group:
            need(at == length and at <= total, "Incomplete shot map.")
    need(data.get("shots"), "No shots in map.")
    if opening:
        integer(opening.get("join"), "join", 1, total - 1)
    return data, "saved map, source availability unverified"


def tracks(data):
    """Describe contributing layers, without inferring visibility through an overlay."""
    opening = data.get("opening", {})
    prefix = opening.get("picture", [])
    join = opening["join"] if prefix else 0
    for shot in prefix:
        yield "picture", shot, 0
    for shot in data["shots"]:
        if shot["at"] + shot["frames"] > join:
            yield "picture", shot, join
        if not shot.get("mute") and shot["file"] not in data.get("silent_sources", []):
            yield "sync" if "silent_sources" in data else "possible sync", shot, 0
    for layer in data["layers_pixels"]:
        if layer["role"] != "caption":
            yield layer["role"], layer, 0
    if data.get("bed"):
        yield "bed", {**data["bed"], "at": 0, "frames": data["frames"]}, 0


def bounds(a, b, rate):
    return {"frames": [a, b], "seconds": [float(a / rate), float(b / rate)]}


def trace(data, a, b, rate):
    parts = []
    for role, item, floor in tracks(data):
        start = max(a, item["at"], floor)
        end = min(b, item["at"] + item["frames"])
        if start >= end:
            continue
        offset = item.get("in", 0) - item["at"]
        still = item["file"] in data.get("stills", [])
        part = {
            "track": role,
            "file": item["file"],
            "cut": bounds(start, end, rate),
            "source": "still" if still else bounds(start + offset, end + offset, rate),
        }
        for key in ("crop", "gain_db", "box", "beat"):
            if key in item:
                part[key] = item[key]
        parts.append(part)
    return sorted(parts, key=lambda x: x["cut"]["frames"][0])


def from_source(data, source, query, max_gap, rate):
    """Trace a supplied source SRT forward, including partial uses and unused lines."""
    filename, srt = source
    label(filename, "source file")
    lines = [{"at": a, "frames": b - a, "text": text} for a, b, text in cues(srt, rate)]
    hits = []
    for a, b, text in matches(lines, query, rate, max_gap):
        uses = []
        for role, item, floor in tracks(data):
            if item["file"] != filename:
                continue
            offset = item.get("in", 0) - item["at"]
            start = max(a, max(item["at"], floor) + offset)
            end = min(b, item["at"] + item["frames"] + offset)
            if start < end:
                uses.append(
                    {
                        "track": role,
                        "cut": bounds(start - offset, end - offset, rate),
                        "source": bounds(start, end, rate),
                        "partial": start > a or end < b,
                    }
                )
        hits.append(
            {
                "matched": text,
                "source": bounds(a, b, rate),
                "uses": sorted(uses, key=lambda item: item["cut"]["frames"][0]),
            }
        )
    return {
        "file": filename,
        "matches": hits,
        "fps": str(rate),
        "listed": any(item["file"] == filename for _, item, _ in tracks(data)),
        "limit": "Supplied source SRT on the edit grid. Check the exact file name, speech, track offsets and each partial use.",
    }


def find(path, phrase=None, frame=None, marker=False, max_gap=1.0, source=None):
    need((phrase is None) != (frame is None), "Choose one phrase or --frame.")
    need(frame is None or not marker, "Use --marker with a phrase.")
    need(not source or (phrase and not marker), "Use --source with a phrase only.")
    number(max_gap, "maximum gap in seconds", 0, 3600)
    data, evidence = mapping(path)
    rate = Fraction(data["fps"])
    rows = []
    if frame is not None:
        a = integer(frame, "frame", 0, data["frames"] - 1)
        rows.append(
            (
                a,
                a + 1,
                [c["text"] for c in data["captions"] if c["at"] <= frame < c["at"] + c["frames"]],
                "frame",
            )
        )
    else:
        query = words(phrase)
        need(query, "Supply a word, phrase or saved marker label.")
        if source:
            return {
                **from_source(data, source, query, max_gap, rate),
                "map": path.name,
                "basis": evidence,
            }
        if marker:
            marks = [
                *(
                    {**s, "label": s["beat"], "kind": "opening shot note"}
                    for s in data.get("opening", {}).get("picture", [])
                    if s.get("beat")
                ),
                *data.get("markers", []),
                *(
                    {**s, "label": s["beat"], "kind": "shot note"}
                    for s in data["shots"]
                    if s.get("beat")
                ),
            ]
            for mark in sorted(marks, key=lambda m: m["at"]):
                if matches_label(mark["label"], query):
                    rows.append(
                        (*interval(mark, data["frames"]), [mark["label"]], mark.get("kind", "note"))
                    )
        else:
            rows = [
                (a, b, text, "caption")
                for a, b, text in matches(data["captions"], query, rate, max_gap)
            ]
    hits = [
        {"kind": kind, "matched": text, "cut": bounds(a, b, rate), "parts": trace(data, a, b, rate)}
        for a, b, text, kind in rows
    ]
    return {
        "map": path.name,
        "basis": evidence,
        "fps": str(rate),
        "matches": hits,
        "limit": "Whole cues, end exclusive. Check actual sound, speaker, visibility and joins. A layer can hide the picture under it.",
    }


def matches_label(text, query):
    tokens = words(text)
    return any(tokens[i : i + len(query)] == query for i in range(len(tokens) - len(query) + 1))


def pace(path, cps=30.0, seconds=0.4):
    number(cps, "characters per second", 0.01, 10000)
    number(seconds, "minimum seconds", 0, 3600)
    data, evidence = mapping(path)
    rate = Fraction(data["fps"])
    rows = []
    for i, cue in enumerate(data["captions"], 1):
        start, end = interval(cue, data["frames"])
        length = (end - start) / rate
        count = len(cue["text"].replace("\n", " "))
        speed = count / length
        flags = []
        if float(speed) > cps:
            flags.append("dense")
        if float(length) < seconds:
            flags.append("brief")
        rows.append(
            {
                "cue": i,
                "text": cue["text"],
                "at": start,
                "end": end,
                "seconds": float(length),
                "cps": round(float(speed), 2),
                "review": flags,
            }
        )
    return {
        "map": path.name,
        "basis": evidence,
        "fps": str(rate),
        "cues": len(rows),
        "flagged": [r["cue"] for r in rows if r["review"]],
        "lines": rows,
        "limit": "Reading prompts only. Check the language, contrast, timing and speaker in motion.",
    }


def selects(paths):
    for path in paths:
        data = read(path)
        if isinstance(data, dict) and "openings" in data:
            base, _, _, heads = prepare(path)
            yield base
            yield from (head for head in heads.values() if head)
        else:
            yield Plan(path, data=data)


def unused(paths, source, track):
    """Find unselected spans of one known original across the supplied edits."""

    paths = list(dict.fromkeys(p.resolve() for p in paths))
    root = paths[0].parent
    need(all(p.parent == root for p in paths), "Compare plans from one project folder.")
    need(track in ("picture", "sound", "either"), "Choose picture, sound or either.")
    path = local(root, source, AUDIO)
    info = probe(path)
    videos, audio = streams(info, "video"), streams(info, "audio")
    need(len(videos) <= 1 and len(audio) <= 1, "Conform multi-track sources first.")
    selected = (videos if track != "sound" else []) + (audio if track != "picture" else [])
    need(selected, f"No {track} track to check.")
    for stream in selected:
        need(abs(float(stream.get("start_time", 0))) <= 0.001, "Conform source offsets first.")
    lengths = [Fraction(str(duration(info, s))) for s in selected]
    # The common interval avoids labelling a sound-only overhang as unseen footage.
    end = min(lengths)
    digest = file_digest(path)
    cache = {path: digest}
    aliases = {source}
    used = []
    size = path.stat().st_size
    for plan in selects(paths):
        for role, event, _ in tracks(plan.handoff()):
            kind = "sound" if role in ("sync", "bed") else "picture"
            if track not in ("either", kind):
                continue
            other = plan.sources[event["file"]]["file"]
            if other not in cache:
                cache[other] = file_digest(other) if other.stat().st_size == size else None
            if cache[other] != digest:
                continue
            aliases.add(event["file"])
            start = event.get("in", 0) / plan.rate
            stop = start + event["frames"] / plan.rate
            if start < end:
                used.append((start, min(stop, end)))
    gaps = []
    cursor = Fraction(0)
    for a, b in sorted(used):
        if a > cursor:
            gaps.append([float(cursor), float(min(a, end))])
        cursor = max(b, cursor)
        if cursor >= end:
            break
    if cursor < end:
        gaps.append([float(cursor), float(end)])
    return {
        "source": source,
        "sha256": digest,
        "names": sorted(aliases),
        "plans": [p.name for p in paths],
        "track": track,
        "unused_seconds": gaps,
        "limit": "Unselected in the listed plans only. A covered shot counts as used. Check trims, re-encodes, other versions and the original media.",
    }
