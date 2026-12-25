#!/usr/bin/env python3
"""editwithme. Local editorial utilities. Run with --help."""

import argparse
import base64
import html
import json
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True

import inputs
import media
import moments
from captions import import_srt, subtitles
from media import need
from openings import openings
from plan import Plan, array, integer, keys, label, read
from render import render, save
from study import study


def campaign(manifest, folder=None, guides=False):
    path = Path(manifest).resolve()
    data = keys(read(path), "versions", "must_keep", "campaign")
    versions = {}
    for item in array(data["versions"], "versions"):
        keys(item, "name cut frames size", "must_keep", "version")
        name = label(item["name"], "version name")
        need(
            re.fullmatch("[a-z0-9][a-z0-9-]{0,55}", name) and name not in versions,
            "Choose unique lowercase version names with letters, numbers and hyphens.",
        )
        cut = media.local(path.parent, item["cut"], {".json"})
        need(
            cut.parent == path.parent,
            "Keep the edit plans beside the campaign manifest.",
        )
        plan = Plan(cut)
        need(
            plan.total == integer(item["frames"], "version frames", 1)
            and plan.size == item["size"],
            f"{name} misses the requested frame count or canvas.",
        )
        need(not guides or plan.guide, f"{name} needs a guide.")
        locks = array(data.get("must_keep", []), "must_keep") + array(
            item.get("must_keep", []), "must_keep"
        )
        for lock in locks:
            keys(lock, "file in frames fps reason", "sound", "required interval")
            reason = label(lock["reason"], "reason")
            start = integer(lock["in"], "required in")
            end = start + integer(lock["frames"], "required frames", 1)
            sound = lock.get("sound", False)
            need(type(sound) is bool, "sound must be true or false.")
            need(
                str(lock["fps"]) == str(plan.rate),
                "Express required intervals at each version's rate.",
            )
            need(
                any(
                    shot["file"] == lock["file"]
                    and shot["in"] <= start
                    and shot["in"] + shot["frames"] >= end
                    and (
                        not sound
                        or (
                            not shot.get("mute")
                            and plan.sources[shot["file"]]["audio"]
                            and shot.get("gain_db", 0) == 0
                        )
                    )
                    for shot in plan.spans
                ),
                f"{name} drops, splits or alters a required interval: {reason}",
            )
            if sound:
                src = plan.sources[lock["file"]]
                need(
                    media.covers_audio(src, start, end, plan.rate),
                    f"{name} cannot verify source audio throughout the required interval: {reason}",
                )
        versions[name] = plan
    need(versions, "List the requested versions.")
    if folder is None:
        return {name: plan.handoff() for name, plan in versions.items()}
    folder.mkdir(mode=0o700, parents=True, exist_ok=False)
    outputs = {name: render(plan, folder / name, guides) for name, plan in versions.items()}
    save(folder / "campaign.json", outputs)
    return outputs


def audition(a, b, output, difference=None, a_srt=None, b_srt=None):
    need(output.suffix.lower() == ".html", "Choose a new HTML file.")
    template = (Path(__file__).resolve().parent.parent / "assets" / "audition.html").read_text(
        encoding="utf-8"
    )
    if difference:
        template = template.replace(
            "<!--DIFFERENCE-->",
            '<details id="difference"><summary>What changed?</summary><p id="change">'
            + html.escape(label(difference, "difference"))
            + "</p></details>",
        )
    for token, path, subtitle in [("A", a, a_srt), ("B", b, b_srt)]:
        need(
            path.is_file()
            and path.suffix.lower() == ".mp4"
            and 0 < path.stat().st_size <= 24 * 1024 * 1024,
            "Use short MP4 excerpts up to 24 MiB each, or open the blank comparison page.",
        )
        info = media.verify(path)
        need(info["codec"] == "h264", "Use a browser-friendly H.264 MP4.")
        template = template.replace(
            f"<!--CLIP-{token}-->",
            '<source type="video/mp4" src="data:video/mp4;base64,'
            + base64.b64encode(path.read_bytes()).decode("ascii")
            + '">',
        )
        if subtitle:
            need(
                subtitle.suffix.lower() == ".srt" and subtitle.stat().st_size <= 500000,
                "Choose a short SRT.",
            )
            srt = subtitle.read_text(encoding="utf-8-sig")
            lines = []
            for line in srt.splitlines():
                if re.fullmatch(r"\d{2}:\d{2}:\d{2},\d{3} --> \d{2}:\d{2}:\d{2},\d{3}", line):
                    lines.append(line.replace(",", "."))
                else:
                    lines.append(html.escape(line, quote=False))
            payload = base64.b64encode(("WEBVTT\n\n" + "\n".join(lines) + "\n").encode()).decode()
            template = template.replace(
                f"<!--TRACK-{token}-->",
                '<track kind="captions" label="Captions" src="data:text/vtt;base64,'
                + payload
                + '">',
            )
    with output.open("x", encoding="utf-8") as f:
        f.write(template)
    return {
        "output": str(output),
        "privacy": "This HTML contains both complete clips, including their metadata.",
    }


def dispatch(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    sub.add_parser("doctor", help="check local dependencies")
    ins = sub.add_parser("inspect", help="inspect local streams, timing, rotation and color tags")
    ins.add_argument("media", nargs="+", type=Path)
    link = sub.add_parser("reference", help="identify a share link or inspect a local video")
    link.add_argument(
        "source",
        help="Instagram, TikTok or YouTube HTTPS link, video path or - for stdin",
    )
    taste = sub.add_parser(
        "taste", help="read this project’s rules or save one at the maker’s request"
    )
    taste.add_argument("project", type=Path)
    taste.add_argument(
        "--save", metavar="NAME", help="create a new rule only with explicit permission"
    )
    taste.add_argument("--when")
    taste.add_argument("--do", dest="action_to_take")
    taste.add_argument("--because")
    taste.add_argument("--unless")
    ref = sub.add_parser("study", help="find possible shot changes and quiet spans for review")
    ref.add_argument("media", type=Path)
    ref.add_argument("--threshold", type=float, default=0.32)
    ref.add_argument("--db", type=float, default=-40)
    ref.add_argument("--hold", type=float, default=0.25)
    subs = sub.add_parser("captions", help="map a reviewed final or source SRT to a new plan")
    subs.add_argument("plan", type=Path)
    subs.add_argument("output", type=Path)
    srt = subs.add_mutually_exclusive_group(required=True)
    srt.add_argument("--final", type=Path, help="SRT timed on the final mix")
    srt.add_argument(
        "--source",
        nargs=2,
        action="append",
        metavar=("FILE", "SRT"),
        help="shot file and source SRT, repeat as needed",
    )
    find = sub.add_parser(
        "find", help="trace a caption, marked moment or frame to sound and picture"
    )
    find.add_argument("plan", type=Path, help="edit plan or saved timeline.json")
    find.add_argument("phrase", nargs="?")
    find.add_argument("--frame", type=int)
    find.add_argument(
        "--source",
        nargs=2,
        metavar=("FILE", "SRT"),
        help="look for a line in a source transcript and trace it forward",
    )
    find.add_argument("--marker", action="store_true", help="look in marker labels and shot notes")
    find.add_argument("--max-gap", type=float, default=1.0, help="seconds allowed between cues")
    pace = sub.add_parser("pace", help="flag dense or brief cues for a reading check")
    pace.add_argument("plan", type=Path)
    pace.add_argument("--cps", type=float, default=30)
    pace.add_argument("--seconds", type=float, default=0.4)
    gaps = sub.add_parser("unused", help="find unselected picture or sound in one source")
    gaps.add_argument("plan", type=Path)
    gaps.add_argument("source", help="source name relative to the plan")
    gaps.add_argument("--also", type=Path, action="append", default=[])
    gaps.add_argument("--track", choices=["picture", "sound", "either"], default="either")
    side = sub.add_parser(
        "subtitles", help="give a verified clean movie a revised SRT without re-encoding"
    )
    side.add_argument("plan", type=Path)
    side.add_argument("movie", type=Path)
    side.add_argument("output", type=Path)
    cut = sub.add_parser("check", help="validate a plan and print the timeline for a native editor")
    cut.add_argument("plan", type=Path)
    cut = sub.add_parser("render", help="render a plan into a new private directory")
    cut.add_argument("plan", type=Path)
    cut.add_argument("folder", type=Path)
    cut.add_argument("--guides", action="store_true")
    heads = sub.add_parser(
        "openings", help="compare different first pictures over the same sound and ending"
    )
    heads.add_argument("manifest", type=Path)
    heads.add_argument("--out", type=Path, help="new folder for all cuts, omit for preflight")
    heads.add_argument(
        "--side-by-side", action="store_true", help="also make a private two-up viewing copy"
    )
    batch = sub.add_parser("campaign", help="check every version first, render only with --out")
    batch.add_argument("manifest", type=Path)
    batch.add_argument("--out", type=Path)
    batch.add_argument("--guides", action="store_true")
    check = sub.add_parser("verify", help="decode an export, optionally check it against a plan")
    check.add_argument("movie", type=Path)
    check.add_argument("--plan", type=Path)
    cmp = sub.add_parser(
        "compare",
        help="test protected streams including timing and compressed packet hashes",
    )
    cmp.add_argument("original", type=Path)
    cmp.add_argument("revision", type=Path)
    cmp.add_argument("--keep", required=True, choices=["picture", "sound", "both"])
    swap = sub.add_parser(
        "replace", help="copy one track and use an aligned replacement for the other"
    )
    swap.add_argument("original", type=Path)
    swap.add_argument("replacement", type=Path)
    swap.add_argument("output", type=Path)
    swap.add_argument("--keep", required=True, choices=["picture", "sound"])
    ab = sub.add_parser(
        "audition",
        help="embed two small H.264 MP4 excerpts into one private offline page",
    )
    ab.add_argument("a", type=Path)
    ab.add_argument("b", type=Path)
    ab.add_argument("output", type=Path)
    ab.add_argument("--difference", help="a factual, optional reveal after viewing")
    ab.add_argument("--a-srt", type=Path)
    ab.add_argument("--b-srt", type=Path)
    args = parser.parse_args(argv)
    match args.action:
        case "doctor":
            return media.doctor()
        case "inspect":
            return [media.describe(path) for path in args.media]
        case "reference":
            source = sys.stdin.read(8194).rstrip("\r\n") if args.source == "-" else args.source
            return inputs.reference(source)
        case "taste":
            return inputs.taste(
                args.project,
                args.save,
                args.when,
                args.action_to_take,
                args.because,
                args.unless,
            )
        case "study":
            return study(args.media, args.threshold, args.db, args.hold)
        case "captions":
            return import_srt(Plan(args.plan), args.output, args.final, args.source)
        case "find":
            return moments.find(
                args.plan, args.phrase, args.frame, args.marker, args.max_gap, args.source
            )
        case "pace":
            return moments.pace(args.plan, args.cps, args.seconds)
        case "unused":
            return moments.unused([args.plan, *args.also], args.source, args.track)
        case "subtitles":
            return subtitles(Plan(args.plan), args.movie, args.output)
        case "check":
            return Plan(args.plan).handoff()
        case "render":
            return render(Plan(args.plan), args.folder, args.guides)
        case "openings":
            return openings(args.manifest, args.out, args.side_by_side)
        case "campaign":
            return campaign(args.manifest, args.out, args.guides)
        case "verify":
            return media.verify(args.movie, Plan(args.plan).handoff() if args.plan else None)
        case "compare":
            return media.compare(args.original, args.revision, args.keep)
        case "replace":
            return media.replace(args.original, args.replacement, args.keep, args.output)
        case "audition":
            return audition(args.a, args.b, args.output, args.difference, args.a_srt, args.b_srt)


if __name__ == "__main__":
    try:
        result = dispatch()
        print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
        if isinstance(result, dict) and (
            result.get("match") is False
            or result.get("core") is False
            or result.get("matches") == []
        ):
            sys.exit(1)
    except (OSError, ValueError, OverflowError, RecursionError) as error:
        print(f"cut: {error}", file=sys.stderr)
        sys.exit(2)
