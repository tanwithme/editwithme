#!/usr/bin/env python3
"""Write a cuts-only .otio assembly with relative media references."""

import argparse
import sys
from fractions import Fraction
from pathlib import Path
from urllib.parse import quote

sys.dont_write_bytecode = True
from media import duration, need
from plan import Plan


def export(plan, output):
    try:
        import opentimelineio as otio
    except ImportError as exc:
        raise ValueError(
            "Install opentimelineio in a compatible private environment first."
        ) from exc
    need(
        output.suffix.lower() == ".otio" and output.parent.resolve() == plan.root,
        "Use a new .otio file beside the edit plan.",
    )
    rate = float(plan.rate)

    def span(start, frames):
        return otio.opentime.TimeRange(
            otio.opentime.RationalTime(start, rate), otio.opentime.RationalTime(frames, rate)
        )

    tl = otio.schema.Timeline(name=plan.placement)
    video = otio.schema.Track(name="Source", kind=otio.schema.TrackKind.Video)
    audio = otio.schema.Track(name="Sync", kind=otio.schema.TrackKind.Audio)
    tl.tracks.extend([video, audio])
    tl.metadata["cut_with_me"] = {"canvas": plan.size, "scope": "rough cut only"}
    for index, item in enumerate(plan.spans):
        src = plan.sources[item["file"]]
        v = src["video"][0]
        info = src["info"]
        need(
            not src["still"]
            and all(
                v.get(k) not in (None, "0/0") and Fraction(v[k]) == plan.rate
                for k in ("avg_frame_rate", "r_frame_rate")
            ),
            "Conform stills and mixed or variable rates in the target editor.",
        )
        for stream in [v, *src["audio"], info["format"], *info["streams"]]:
            need(
                abs(float(stream.get("start_time", 0))) < 0.0001
                and stream.get("tags", {}).get("timecode", "00:00:00:00")
                in ("00:00:00:00", "00:00:00;00"),
                "Conform source offsets and timecode in the target editor.",
            )
        count = round(duration(info, v) * plan.rate)
        rng = span(item["in"], item["frames"])
        name = item.get("beat", f"Shot {index + 1}")
        for track in [video, audio]:
            if track is audio and (not src["audio"] or item.get("mute")):
                track.append(otio.schema.Gap(source_range=span(0, item["frames"])))
                continue
            if track is audio:
                need(
                    duration(info, src["audio"][0]) + 0.001 >= (item["in"] + item["frames"]) / rate,
                    "Audio ends before the selected shot. Conform the gap manually.",
                )
            url = quote(src["file"].relative_to(plan.root).as_posix(), safe="/")
            media = otio.schema.ExternalReference(target_url=url, available_range=span(0, count))
            track.append(otio.schema.Clip(name=name, media_reference=media, source_range=rng))
    payload = otio.adapters.write_to_string(tl, adapter_name="otio_json")
    parsed = otio.adapters.read_from_string(payload, adapter_name="otio_json")
    need(
        len(parsed.tracks) == 2
        and all(
            len(t) == len(plan.spans)
            and abs(t.duration().rescaled_to(rate).value - plan.total) < 0.001
            for t in parsed.tracks
        ),
        "The serialized timeline did not round-trip.",
    )
    for item, clip in zip(plan.spans, parsed.tracks[0]):
        need(
            clip.source_range.start_time.value == item["in"]
            and clip.source_range.duration.value == item["frames"],
            "Source interval changed on round trip.",
        )
    with output.open("x", encoding="utf-8") as f:
        f.write(payload)
    print(
        "Rough cut checked in OpenTimelineIO. Verify relink, timing and all finishing in the destination."
    )
    print(
        "Includes source picture and sync sound only. Rebuild crop, gain, bed, graphics and captions."
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("plan", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    try:
        export(Plan(args.plan), args.output)
    except (OSError, ValueError, RuntimeError) as exc:
        sys.exit(f"handoff: {exc}")
