"""Give different first pictures one exact soundtrack and one shared ending."""

import hashlib
import tempfile
from pathlib import Path

from media import (
    FF,
    INPUT,
    command,
    file_digest,
    local,
    need,
    probe,
    streams,
    track_signature,
    verify,
)
from plan import Plan, array, integer, keys, label, read
from render import build, save


def first_picture(base, join, shots):
    """Make a silent prefix with the same captions and overlay timing as the main cut."""
    data = {"size": base.size, "fps": str(base.rate), "shots": []}
    for shot in array(shots, "picture"):
        keys(shot, "file in frames", "crop anchor fit beat", "opening shot")
        data["shots"].append({**shot, "mute": True})
    for key in ("layers", "protect", "captions"):
        data[key] = [
            {**event, "frames": min(event["frames"], join - event["at"])}
            for event in base.data.get(key, [])
            if event["at"] < join
        ]
    if base.guide:
        data["guide"] = base.data["guide"]
    if data["captions"] and "caption_style" in base.data:
        data["caption_style"] = base.data["caption_style"]
    head = Plan(base.path, data=data)
    need(head.total == join, "Each opening picture must fill exactly the frames before the join.")
    return head


def prepare(path):
    path = Path(path).resolve()
    spec = keys(read(path), "cut join openings", where="openings")
    cut = local(path.parent, spec["cut"], {".json"})
    need(cut.parent == path.parent, "Keep the cut and openings together.")
    base = Plan(cut)
    join = integer(spec["join"], "join", 1, base.total - 1)
    choices = array(spec["openings"], "openings")
    need(len(choices) >= 2, "Include the original picture and at least one alternative.")
    heads = {}
    for i, choice in enumerate(choices):
        keys(choice, "name why" if i == 0 else "name why picture", where="opening")
        name = label(choice["name"], "opening name")
        need(name not in heads, "Give each opening a different name.")
        label(choice["why"], "reason for this opening")
        heads[name] = first_picture(base, join, choice["picture"]) if i else None
    # A shared MP4 track cannot switch transfer functions at the join.
    for field in ("color_transfer", "color_primaries"):
        tags = {
            src["video"][0][field]
            for plan in [base, *heads.values()]
            if plan
            for src in (plan.sources[shot["file"]] for shot in plan.spans)
            if not src["still"] and src["video"][0].get(field) not in (None, "unknown")
        }
        need(len(tags) <= 1, f"Match {field} across the source pictures before comparing openings.")
    return base, join, choices, heads


def assemble(head, join, rate, movie):
    # Only generated basenames reach the concat file. An explicit duration prevents
    # a millisecond MP4 container rounding from shifting a fractional-rate join.
    temp = head.parent
    playlist = head.with_suffix(".ffconcat")
    playlist.write_text(
        f"ffconcat version 1.0\nfile {head.name}\nduration {float(join / rate):.9f}\nfile tail.mp4\n",
        encoding="ascii",
    )
    command(
        [
            *FF,
            "-protocol_whitelist",
            "file",
            "-f",
            "concat",
            "-safe",
            "1",
            "-i",
            playlist.name,
            *INPUT,
            "-i",
            "mix.m4a",
            "-map",
            "0:V:0",
            "-map",
            "1:a:0",
            "-map_metadata",
            "-1",
            "-map_chapters",
            "-1",
            "-c",
            "copy",
            "-video_track_timescale",
            str(rate.numerator),
            "-movflags",
            "+faststart",
            movie.name,
        ],
        # FFmpeg interprets '?' in an absolute playlist path as a URL delimiter.
        cwd=temp,
    )


def pictures(path, rate, frames, join):
    """Digest decoded frames in order, checking their presentation times as well."""
    rows = command(
        [
            *FF,
            *INPUT,
            "-i",
            path,
            "-map",
            "0:V:0",
            "-fps_mode",
            "passthrough",
            "-enc_time_base",
            f"1/{rate.numerator}",
            "-threads",
            "1",
            "-f",
            "framehash",
            "-hash",
            "sha256",
            "-",
        ]
    )
    head, tail = hashlib.sha256(), hashlib.sha256()
    n = 0
    for line in rows.splitlines():
        if line.startswith("#") or not line.strip():
            continue
        fields = line.split(",")
        need(
            len(fields) >= 6 and int(fields[2]) == n * rate.denominator,
            f"Unexpected picture time at frame {n}.",
        )
        (head if n < join else tail).update(bytes.fromhex(fields[5].strip()))
        n += 1
    need(n == frames, "Incomplete picture comparison.")
    return head.hexdigest(), tail.hexdigest()


def sound(path):
    return {
        "packets": track_signature(path, "audio"),
        "pcm": command(
            [
                *FF,
                *INPUT,
                "-i",
                path,
                "-map",
                "0:a:0",
                "-c:a",
                "pcm_f32le",
                "-f",
                "hash",
                "-hash",
                "sha256",
                "-",
            ]
        ).strip(),
    }


def compare_openings(movies, base, join):
    """Inspect finished movies. An identical picture under a new name is no test."""
    need(len(movies) >= 2 and 0 < join < base.total, "Choose two cuts and an interior join.")
    common = None
    choices = []
    seen = set()
    for movie in movies:
        info = verify(movie, base.handoff())
        head, tail = pictures(movie, base.rate, base.total, join)
        audio = sound(movie)
        if common is None:
            common = {"tail_sha256": tail, "sound": audio}
        need(audio == common["sound"], "Opening variants have different sound or timing.")
        need(tail == common["tail_sha256"], f"Pictures differ from the join at frame {join}.")
        need(head not in seen, "Two openings decode to identical pictures. Try a different view.")
        seen.add(head)
        choices.append({"opening_sha256": head, "verification": info})
    return common, choices


def together(movies, target, base):
    """A small private viewing copy. Preserve the verified common sound once."""
    width, height = base.size
    scale = min(1, 960 / width, 1080 / height)
    tracks = [streams(probe(path), "video")[0] for path in movies]
    color = []
    params = []
    fields = (
        ("color_primaries", "-color_primaries"),
        ("color_transfer", "-color_trc"),
        ("color_space", "-colorspace"),
        ("color_range", "-color_range"),
    )
    for field, option in fields:
        tag = tracks[0].get(field)
        need(tag == tracks[1].get(field), "Match both color paths before side-by-side review.")
        if tag and tag != "unknown":
            color.extend([option, tag])
            key = "range" if option == "-color_range" else option[1:]
            params.append(f"{key}={tag}")
    # hstack may discard the common primaries and transfer on its output frames.
    restore = ",setparams=" + ":".join(params) if params else ""
    w, h = [max(2, 2 * round(n * scale / 2)) for n in (width, height)]
    command(
        [
            *FF,
            *INPUT,
            "-i",
            movies[0],
            *INPUT,
            "-i",
            movies[1],
            "-filter_complex",
            f"[0:V:0]scale={w}:{h},setsar=1[l];[1:V:0]scale={w}:{h},setsar=1[r];[l][r]hstack=inputs=2{restore}[v]",
            "-map",
            "[v]",
            "-map",
            "0:a:0",
            "-map_metadata",
            "-1",
            "-map_chapters",
            "-1",
            "-c:v",
            "libx264",
            "-threads",
            "2",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            *color,
            "-c:a",
            "copy",
            "-movflags",
            "+faststart+write_colr",
            target,
        ]
    )
    verify(target, {**base.handoff(), "size": [2 * w, h]})
    check = streams(probe(target), "video")[0]
    need(
        all(check.get(field) == tracks[0].get(field) for field, _ in fields),
        "The review copy changed color tags.",
    )
    need(sound(movies[0]) == sound(target), "The review copy changed the sound.")


def openings(path, folder=None, side_by_side=False):
    base, join, choices, heads = prepare(path)
    need(not side_by_side or len(heads) == 2, "The side-by-side review needs exactly two cuts.")
    outputs = []
    for i, choice in enumerate(choices, 1):
        head = heads[choice["name"]]
        warnings = list(dict.fromkeys(base.warnings + (head.warnings if head else [])))
        outputs.append(
            {
                "name": choice["name"],
                "why": choice["why"],
                "folder": f"cut-{i}",
                "warnings": warnings,
            }
        )
    report = {
        "cut": base.path.name,
        "join": join,
        "fps": str(base.rate),
        "frames": base.total,
        "openings": outputs,
        "status": "plan only",
    }
    if folder is None:
        return report
    folder = Path(folder).absolute()
    folder.mkdir(mode=0o700, parents=True, exist_ok=False)
    with tempfile.TemporaryDirectory(prefix=".openings-", dir=folder) as work:
        temp = Path(work)
        command(build(base, temp, split_at=join))
        movies = []
        for i, head in enumerate(heads.values()):
            prefix = temp / "head.mp4"
            if head:
                prefix = temp / f"head-{i}.mp4"
                command([*build(head, temp, picture_only=True), prefix])
            movie = temp / f"cut-{i}.mp4"
            assemble(prefix, join, base.rate, movie)
            movies.append(movie)
        common, proofs = compare_openings(movies, base, join)
        report.update(common)
        if side_by_side:
            together(movies, temp / "together.mp4", base)
            report["review_only"] = "together.mp4"
        for item, head, movie, proof in zip(outputs, heads.values(), movies, proofs):
            target = folder / item["folder"]
            target.mkdir(mode=0o700)
            item.update(proof, movie_sha256=file_digest(movie))
            timeline = base.handoff()
            timeline["opening"] = {
                "name": item["name"],
                "join": join,
                "picture": head.spans if head else [],
            }
            if head:
                timeline["stills"] = sorted(set(timeline["stills"] + head.handoff()["stills"]))
            timeline["warnings"] = item["warnings"]
            timeline["verification"] = proof["verification"]
            timeline["movie_sha256"] = item["movie_sha256"]
            timeline["status"] = "decoded locally, check the opening, rejoin and meaning in motion"
            save(target / "timeline.json", timeline)
            if base.captions:
                srt = "captions.srt" if "caption_style" in base.data else "cut.srt"
                (target / srt).write_text(base.srt(), encoding="utf-8")
            movie.rename(target / "cut.mp4")
        if side_by_side:
            (temp / "together.mp4").rename(folder / "together.mp4")
        report["status"] = "different opening frames, matching decoded endings and matching sound"
        save(folder / "openings.json", report)
    return report
