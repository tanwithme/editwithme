"""Map reviewed SRT text onto an edit. Never guess which words survived a trim."""

import re
from pathlib import Path

from media import file_digest, need
from plan import read
from render import save


def cues(path, rate):
    path = Path(path)
    need(
        path.suffix.lower() == ".srt" and path.is_file() and path.stat().st_size <= 4000000,
        "Use a small UTF-8 SRT file.",
    )

    def frame(code):
        h, m, s, ms = map(int, re.split("[:,]", code))
        need(0 <= m < 60 and 0 <= s < 60, "Invalid minutes or seconds in SRT.")
        return round((((h * 60 + m) * 60 + s) * 1000 + ms) * rate / 1000)

    source = path.read_text(encoding="utf-8-sig").strip("\n")
    fmt = r"([0-9]{2}:[0-9]{2}:[0-9]{2},[0-9]{3})"
    last = 0
    for i, block in enumerate(re.split(r"\n[ \t]*\n+", source), 1):
        lines = block.splitlines()
        if lines and lines[0].isdigit():
            lines.pop(0)
        match = re.fullmatch(fmt + r"\s+-->\s+" + fmt, lines[0].strip()) if lines else None
        need(match and len(lines) > 1, f"Invalid SRT block {i}.")
        start, end = (frame(value) for value in match.groups())
        need(start >= last and end > start, f"Review the duration or overlap of SRT block {i}.")
        text = "\n".join(lines[1:])
        need(
            text.strip()
            and "-->" not in text
            and len(text) <= 1024
            and all(ord(c) >= 32 or c == "\n" for c in text),
            f"Invalid text in SRT block {i}.",
        )
        last = end
        yield start, end, text


def mapped(plan, source, file):
    """Collapse contiguous source runs so a picture-only split can retain a cue."""
    need(
        source in plan.sources and plan.sources[source]["audio"],
        "Use an exact shot file with source audio.",
    )
    runs = []
    for shot in plan.spans:
        if shot["file"] != source or shot.get("mute"):
            continue
        start, at = shot["in"], shot["at"]
        end = start + shot["frames"]
        if runs and runs[-1][1] == start and runs[-1][2] + (start - runs[-1][0]) == at:
            runs[-1][1] = end
        else:
            runs.append([start, end, at])
    need(runs, f"No audible shots of {source} in the edit.")
    for i, (start, end, text) in enumerate(cues(file, plan.rate), 1):
        for left, right, dest in runs:
            if start >= right or end <= left:
                continue
            need(
                left <= start and end <= right,
                f"{source} SRT block {i} crosses a cut. Review the words at frames {left}–{right} or use the final mix.",
            )
            yield {"at": dest + start - left, "frames": end - start, "text": text}


def import_srt(plan, out, final, sources):
    need(
        out.parent.resolve() == plan.root and out.suffix.lower() == ".json" and not out.exists(),
        "Write a new plan beside the original.",
    )
    need(
        not plan.captions, "Start with a clean plan. Keep existing captions on their own revision."
    )
    result = []
    if final:
        result = [{"at": a, "frames": b - a, "text": text} for a, b, text in cues(final, plan.rate)]
    else:
        used = set()
        for name, srt in sources:
            need(name not in used, "Specify each source once.")
            result.extend(mapped(plan, name, srt))
            used.add(name)
    need(result, "No captions in selected intervals.")
    result.sort(key=lambda item: item["at"])
    last = 0
    for cue in result:
        need(cue["at"] >= last, "Cue overlaps another.")
        last = cue["at"] + cue["frames"]
        need(last <= plan.total, "Cue exceeds the final timeline.")
    save(out, {**plan.data, "captions": result})
    return {
        "plan": out.name,
        "cues": len(result),
        "review": "Check against the final mix, including names, negatives and meaningful sounds.",
    }


def subtitles(plan, movie, output):
    """Apply a text-only revision to a matching clean export, preserving both versions."""
    movie = movie.resolve()
    need(movie.name == "cut.mp4" and movie.is_file(), "Choose the original rendered cut.mp4.")
    report = read(movie.parent / "timeline.json")
    need(
        isinstance(report, dict) and report.get("movie_sha256") == file_digest(movie),
        "Movie has changed or has no matching export fingerprint.",
    )
    need(
        plan.captions and not plan.data.get("caption_style") and not report.get("caption_style"),
        "Use a clean movie and a plan with sidecar captions. Burned captions need new pictures.",
    )
    now = plan.handoff()
    for key in ("size", "fps", "frames", "shots", "layers_pixels", "bed", "silent_sources"):
        need(
            now[key] == report.get(key),
            f"Plan changed at {key}. Recheck the sound edit and timeline.",
        )
    need(output.suffix.lower() == ".srt", "Use a new SRT path.")
    with output.open("x", encoding="utf-8") as stream:
        stream.write(plan.srt())
    return {
        "movie_sha256": report["movie_sha256"],
        "subtitle": str(output),
        "cues": len(plan.captions),
        "review": "Select the new subtitle track in the player. Check words and timing against this movie.",
    }
