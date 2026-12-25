"""Small, local FFmpeg operations. No network protocols or shell commands."""

import hashlib
import json
import math
import re
import shutil
import subprocess
from fractions import Fraction
from pathlib import Path

FORMATS = (
    "mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,wav,mp3,flac,aac,aiff,ogg,png_pipe,jpeg_pipe,image2"
)
INPUT = ["-protocol_whitelist", "file", "-format_whitelist", FORMATS]
FF = ["ffmpeg", "-hide_banner", "-nostdin", "-loglevel", "error", "-xerror", "-n"]
PROBE = ["ffprobe", "-v", "error", *INPUT]
VIDEO = {".mp4", ".m4v", ".mov", ".mkv", ".webm"}
AUDIO = VIDEO | {".mp3", ".m4a", ".wav", ".flac", ".aac", ".ogg", ".aiff"}
STILLS = {".png", ".jpeg", ".jpg"}


class Error(ValueError):
    pass


def file_digest(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def need(ok, message):
    if not ok:
        raise Error(message)


def command(args, *, cwd=None):
    try:
        result = subprocess.run(
            list(map(str, args)),
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            check=False,
            text=True,
            errors="replace",
        )
    except FileNotFoundError as e:
        raise Error(f"Missing {args[0]}. Check 'doctor'.") from e
    need(result.returncode == 0, f"{args[0]} failed. {result.stderr.strip()[-1500:]}")
    return result.stdout


def version_status(line):
    """Require a numbered FFmpeg release. Snapshot dates are not major versions."""
    match = re.match(r"^ff(?:mpeg|probe) version n?([0-9]{1,2})(?:[.\s-]|$)", line)
    if match is None:
        return "unknown"
    return "supported" if int(match[1]) >= 7 else "too old"


def doctor():
    result = {}
    for binary in ("ffmpeg", "ffprobe", "blender", "node"):
        result[binary] = shutil.which(binary) is not None
    if not result["blender"]:
        result["blender"] = Path("/Applications/Blender.app/Contents/MacOS/Blender").is_file()
    try:
        import PIL.ImageFont as font

        result["pillow_freetype"] = hasattr(font.core, "getfont")
    except ImportError:
        result["pillow_freetype"] = False
    for binary in ("ffmpeg", "ffprobe"):
        if result[binary]:
            line = command([binary, "-version"]).partition("\n")[0].split(" Copyright")[0]
            result[binary + "_version"] = line
            result[binary + "_status"] = version_status(line)
        else:
            result[binary + "_status"] = "missing"
    if result["ffmpeg"]:
        encoders = command(["ffmpeg", "-hide_banner", "-encoders"])
        filters = command(["ffmpeg", "-hide_banner", "-filters"])
        result["libx264"] = " libx264 " in encoders
        result["aac"] = " aac " in encoders
        result["filters"] = all(
            " " + item + " " in filters
            for item in (
                "scale",
                "crop",
                "pad",
                "fps",
                "concat",
                "overlay",
                "aresample",
                "amix",
                "drawbox",
                "setpts",
                "settb",
                "setsar",
                "format",
                "trim",
                "aformat",
                "atrim",
                "asetpts",
                "apad",
                "anullsrc",
                "volume",
                "metadata",
                "silencedetect",
                "select",
            )
        )
    result["core"] = result["ffmpeg_status"] == result["ffprobe_status"] == "supported" and all(
        result.get(i) for i in ("libx264", "aac", "filters")
    )
    return result


def local(root, name, suffixes):
    need(
        isinstance(name, str) and name.strip() and not any(ord(c) < 32 for c in name),
        "Provide a nonempty relative media path.",
    )
    rel = Path(name)
    need(
        not rel.is_absolute() and ".." not in rel.parts and ":" not in name,
        "Media must be inside this project.",
    )
    path = (root / rel).resolve()
    need(
        path.is_relative_to(root) and path.is_file() and path.suffix.lower() in suffixes,
        f"Missing, unsupported, or outside the project: {name}",
    )
    return path


def probe(path, count=False):
    path = Path(path).resolve()
    need(
        path.is_file() and path.suffix.lower() in AUDIO | STILLS, f"Unsupported input: {path.name}"
    )
    options = ["-count_frames"] if count else []
    if path.suffix.lower() in STILLS:
        options.extend(["-f", "image2", "-pattern_type", "none"])
    return json.loads(
        command([*PROBE, *options, "-show_streams", "-show_format", "-of", "json", path])
    )


def streams(info, kind):
    return [
        s
        for s in info["streams"]
        if s["codec_type"] == kind and not s.get("disposition", {}).get("attached_pic")
    ]


def duration(info, stream):
    value = stream.get("duration", info.get("format", {}).get("duration"))
    need(value not in (None, "N/A"), "Missing duration. Conform this source to a timed local file.")
    number = float(value)
    need(math.isfinite(number) and number > 0, "Invalid duration.")
    return number


def covers_audio(src, start, end, rate):
    """Verify that a selected source interval is within the reported sync track."""
    if not src["audio"] or not src["video"]:
        return False
    audio, video = src["audio"][0], src["video"][0]
    try:
        origin = Fraction(src["info"]["format"]["start_time"])
        audio_start = Fraction(audio["start_time"]) - origin
        video_start = Fraction(video["start_time"]) - origin
        length = (
            int(audio["duration_ts"]) * Fraction(audio["time_base"])
            if "duration_ts" in audio
            else Fraction(audio["duration"])
        )
    except (ValueError, KeyError, TypeError, ZeroDivisionError):
        return False
    tolerance = Fraction(1, 1000)
    return (
        abs(video_start) <= tolerance
        and audio_start <= start / rate + tolerance
        and audio_start + length >= end / rate - tolerance
    )


def describe(path):
    info = probe(path)
    fields = [
        "index",
        "codec_type",
        "codec_name",
        "width",
        "height",
        "sample_aspect_ratio",
        "pix_fmt",
        "avg_frame_rate",
        "r_frame_rate",
        "color_space",
        "color_transfer",
        "color_primaries",
        "color_range",
        "channels",
        "channel_layout",
        "sample_rate",
        "start_time",
        "duration",
        "nb_frames",
    ]
    out = {"file": Path(path).name, "duration": info["format"].get("duration"), "streams": []}
    for s in info["streams"]:
        item = {key: s[key] for key in fields if key in s}
        for side in s.get("side_data_list", []):
            if "rotation" in side:
                item["rotation"] = side["rotation"]
        out["streams"].append(item)
    return out


def verify(path, expected=None):
    info = probe(path, count=True)
    video = streams(info, "video")
    audio = streams(info, "audio")
    need(len(video) == 1, "Expected one visible video stream.")
    v = video[0]
    command(
        [*FF, *INPUT, "-i", Path(path).resolve(), "-map", "0:V", "-map", "0:a?", "-f", "null", "-"]
    )
    result = {
        "size": [v["width"], v["height"]],
        "fps": v["avg_frame_rate"],
        "frames": int(v["nb_read_frames"]),
        "duration": duration(info, v),
        "audio_tracks": len(audio),
        "codec": v["codec_name"],
        "decoded": True,
    }
    if expected:
        fps = Fraction(expected["fps"])
        need(
            result["size"] == expected["size"] and Fraction(result["fps"]) == fps,
            "Unexpected size or frame rate.",
        )
        need(
            result["frames"] == expected["frames"],
            f"Decoded {result['frames']} frames, expected {expected['frames']}. Check source limits.",
        )
        need(len(audio) == 1 and int(audio[0]["sample_rate"]) == 48000, "Missing 48 kHz mix.")
        a = audio[0]
        need(
            abs(duration(info, a) - result["duration"]) <= 0.04
            and abs(float(a.get("start_time", 0)) - float(v.get("start_time", 0))) <= 0.025,
            "Audio and video duration or start mismatch.",
        )
    return result


def track_signature(path, kind):
    # Hash packet payloads with timestamps in the stream's own time base.
    # The digest contains the checked properties too. A mismatch proves a
    # technical difference, not an audible or visible one.
    data = probe(path)
    tracks = streams(data, kind)
    need(tracks, f"No {kind} track to compare in {Path(path).name}.")
    results = []
    for stream in tracks:
        fields = [
            "codec_name",
            "profile",
            "codec_tag_string",
            "level",
            "time_base",
            "start_pts",
            "duration_ts",
            "width",
            "height",
            "pix_fmt",
            "sample_aspect_ratio",
            "color_range",
            "color_space",
            "color_transfer",
            "color_primaries",
            "sample_fmt",
            "sample_rate",
            "channels",
            "channel_layout",
            "side_data_list",
        ]
        values = {key: stream[key] for key in fields if key in stream}
        # Keep timing and codec side data. Ignore the muxer's descriptive encoder label.
        values["disposition"] = stream.get("disposition", {})
        digest = hashlib.sha256(json.dumps(values, sort_keys=True).encode())
        args = [
            *PROBE,
            "-select_streams",
            str(stream["index"]),
            "-show_packets",
            "-show_streams",
            "-show_data_hash",
            "sha256",
            "-show_entries",
            "packet=pts,dts,duration,size,flags,data_hash:stream=extradata_hash:stream_tags=:stream_disposition=",
            "-of",
            "compact=p=0",
            str(Path(path).resolve()),
        ]
        count = 0
        with subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE) as proc:
            for line in proc.stdout:
                digest.update(line)
                count += int(b"data_hash=SHA256:" in line and b"extradata_hash=" not in line)
            need(proc.wait() == 0 and count > 0, f"Could not read {kind} packets.")
        results.append({"packets": count, "sha256": digest.hexdigest()})
    return results


def compare(first, second, keep):
    checks = {}
    for name, kind in (("picture", "video"), ("sound", "audio")):
        if keep in (name, "both"):
            a, b = track_signature(first, kind), track_signature(second, kind)
            checks[name] = {"match": a == b, "before": a, "after": b}
    return {"match": all(t["match"] for t in checks.values()), "tracks": checks}


def replace(baseline, change, keep, output):
    original, other = probe(baseline), probe(change)
    need(
        output.suffix.lower() == ".mp4" and not output.exists() and not output.is_symlink(),
        "Use a new MP4 output.",
    )
    fields = ("video", "audio") if keep == "picture" else ("audio", "video")
    a, b = streams(original, fields[0]), streams(other, fields[1])
    need(len(a) == len(b) == 1, "Use one track of each requested kind.")
    need(
        abs(duration(original, a[0]) - duration(other, b[0])) <= 0.04
        and abs(float(a[0].get("start_time", 0)) - float(b[0].get("start_time", 0))) <= 0.025,
        "Conform replacement duration and start first.",
    )
    maps = ["0:V:0", "1:a:0"] if keep == "picture" else ["1:V:0", "0:a:0"]
    # The default MP4 muxer may expand a 1/24 time base to 1/12288. Preserve the
    # actual video time base instead of weakening the protected packet comparison.
    clock = Fraction((a if keep == "picture" else b)[0]["time_base"])
    timing = ["-video_track_timescale", str(clock.denominator)] if clock.numerator == 1 else []
    command(
        [
            *FF,
            *INPUT,
            "-i",
            Path(baseline).resolve(),
            *INPUT,
            "-i",
            Path(change).resolve(),
            "-map",
            maps[0],
            "-map",
            maps[1],
            "-map_metadata",
            "-1",
            "-map_chapters",
            "-1",
            "-c",
            "copy",
            *timing,
            "-movflags",
            "+faststart",
            output.resolve(),
        ]
    )
    result = verify(output)
    result["protected"] = compare(baseline, output, keep)
    need(
        result["protected"]["match"],
        "Protected track changed on remux. Keep this file for diagnosis only.",
    )
    return result
