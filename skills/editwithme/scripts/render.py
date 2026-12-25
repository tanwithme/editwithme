"""One edit map drives picture, mix, overlays, SRT and the proof copy."""

import json
import tempfile
from pathlib import Path

from media import FF, INPUT, command, file_digest, need, verify


def save(path, data):
    with path.open("x", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write("\n")


def build(plan, temp, *, split_at=None, picture_only=False):
    rate = plan.rate
    clock = f"settb=expr=1/{rate.numerator},setpts=N*{rate.denominator}"
    graph = []
    inputs = []
    w, h = plan.size

    def seconds(ticks):
        return f"{float(ticks / rate):.9f}"

    def source(path, still, start, frames):
        i = len(inputs)
        args = [*INPUT, "-threads", "2"]
        if still:
            args += ["-f", "image2", "-pattern_type", "none", "-loop", "1", "-framerate", str(rate)]
        elif start:
            args += ["-ss", seconds(start)]
        args += ["-t", seconds(frames + 2), "-i", str(path)]
        inputs.append(args)
        return i

    def audio(i, entry, samples, silence):
        if silence:
            prefix = "anullsrc=r=48000:cl=stereo,"
        else:
            gain = entry.get("gain_db", 0)
            prefix = (
                f"[{i}:a:0]aresample=48000:async=1:first_pts=0,"
                f"volume={gain}dB,apad=whole_len={samples},"
            )
        graph.append(
            f"{prefix}atrim=end_sample={samples},aformat=sample_fmts=fltp:"
            f"sample_rates=48000:channel_layouts=stereo,asetpts=N/SR/TB[a{i}]"
        )

    def video(i, frames):
        return f"[{i}:V:0]fps=fps={rate}:start_time=0:round=near,trim=end_frame={frames},{clock}"

    def fit(width, height, mode, anchor=None):
        expand = "increase" if mode == "cover" else "decrease"
        scale = (
            f"scale=w={width}:h={height}:force_original_aspect_ratio={expand}:"
            "force_divisible_by=2:flags=lanczos:out_color_matrix=bt709:out_range=tv,setsar=1"
        )
        if mode == "cover":
            x, y = anchor or [0.5, 0.5]
            return f"{scale},crop={width}:{height}:(iw-ow)*{x}:(ih-oh)*{y}"
        if mode == "contain":
            return f"{scale},pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black"
        return scale

    for shot in plan.spans:
        src = plan.sources[shot["file"]]
        i = source(src["file"], src["still"], shot["in"], shot["frames"])
        sizing = fit(w, h, shot.get("fit", "cover"), shot.get("anchor"))
        crop = ""
        if "crop" in shot:
            x, y, cw, ch = shot["crop"]
            crop = f"crop={cw}:{ch}:{x}:{y},"
        graph.append(f"{video(i, shot['frames'])},{crop}{sizing},format=yuv420p[v{i}]")
        sample_count = round(shot["end"] * 48000 / rate) - round(shot["at"] * 48000 / rate)
        if not picture_only:
            audio(i, shot, sample_count, shot.get("mute") or not src["audio"])
    n = len(plan.spans)
    graph.append("".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0,{clock}[base]")
    if not picture_only:
        graph.append(
            "".join(f"[a{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1,asetpts=N/SR/TB[sync]"
        )
    mix = "sync"
    if "bed" in plan.data and not picture_only:
        bed = plan.data["bed"]
        i = source(plan.sources[bed["file"]]["file"], False, bed["in"], plan.total)
        audio(i, bed, round(plan.total * 48000 / rate), False)
        graph.append(f"[sync][a{i}]amix=inputs=2:duration=first:normalize=0[mix]")
        mix = "mix"
    picture = "base"
    for j, item in enumerate(plan.art):
        x, y, right, bottom = item["box"]
        if item["role"] == "caption":
            image, box = plan.make_caption(item["text"])
            need(box == item["box"], "Type metrics changed since preflight.")
            path = temp / f"caption-{j}.png"
            image.save(path)
            i = source(path, True, 0, item["frames"])
            position = f"{x}:{y}"
            sizing = "setsar=1"
        else:
            src = plan.sources[item["file"]]
            i = source(src["file"], src["still"], item.get("in", 0), item["frames"])
            sizing = fit(right - x, bottom - y, "layer")
            position = f"{x}+({right - x}-w)/2:{y}+({bottom - y}-h)/2"
        start = item["at"]
        stop = start + item["frames"]
        graph.append(
            f"{video(i, item['frames'])},{sizing},format=yuva420p,"
            f"setpts=PTS+{start * rate.denominator}[l{j}]"
        )
        graph.append(
            f"[{picture}][l{j}]overlay={position}:eof_action=pass:repeatlast=0:"
            f"enable='between(n,{start},{stop - 1})'[p{j}]"
        )
        picture = f"p{j}"
    if split_at is not None:
        graph += [
            f"[{picture}]split=2[first][rest]",
            f"[first]trim=end_frame={split_at},{clock}[head]",
            f"[rest]trim=start_frame={split_at},{clock}[tail]",
        ]
    filter_graph = ";\n".join(graph)
    # Avoid long OS command lines. Older FFmpeg builds use the script option.
    if len(filter_graph) < 12000:
        options = ["-filter_complex", filter_graph]
    else:
        script = temp / "graph.txt"
        script.write_text(filter_graph, encoding="utf-8")
        flags = command(["ffmpeg", "-hide_banner", "-h", "full"])
        options = [
            "-filter_complex_script" if "-filter_complex_script" in flags else "-/filter_complex",
            str(script),
        ]
    inputs_and_graph = [
        *FF,
        "-filter_complex_threads",
        "2",
        *(a for group in inputs for a in group),
        *options,
    ]
    clean = ["-map_metadata", "-1", "-map_chapters", "-1"]
    video_options = [
        "-r",
        str(rate),
        "-fps_mode",
        "cfr",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-pix_fmt",
        "yuv420p",
        "-preset",
        "fast",
        "-crf",
        "17",
        "-colorspace",
        "bt709",
        "-color_range",
        "tv",
    ]
    audio_options = ["-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    if split_at is not None or picture_only:
        # Independent closed segments. All variants copy the very same tail and AAC stream.
        part = [*clean, *video_options, "-bf", "0", "-video_track_timescale", str(rate.numerator)]
        if picture_only:
            return [*inputs_and_graph, "-map", f"[{picture}]", *part]
        return [
            *inputs_and_graph,
            "-map",
            "[head]",
            *part,
            temp / "head.mp4",
            "-map",
            "[tail]",
            *part,
            temp / "tail.mp4",
            "-map",
            f"[{mix}]",
            *clean,
            *audio_options,
            temp / "mix.m4a",
        ]
    return [
        *inputs_and_graph,
        "-map",
        f"[{picture}]",
        "-map",
        f"[{mix}]",
        *clean,
        *video_options,
        *audio_options,
        "-movflags",
        "+faststart",
    ]


def proof(plan, master, output):
    need(plan.guide, "A guide proof needs a guide.")

    def box(coords, color, at, frames):
        x, y, r, b = coords
        return (
            f"drawbox=x={x}:y={y}:w={r - x}:h={b - y}:t=3:c={color}@0.9:"
            f"enable='between(n,{at},{at + frames - 1})'"
        )

    guides = [box(plan.guide, "lime", 0, plan.total)]
    for item in plan.protected + plan.art:
        color = "red" if "label" in item else "cyan"
        guides.append(box(item["box"], color, item["at"], item["frames"]))
    command(
        [
            *FF,
            *INPUT,
            "-i",
            master,
            "-vf",
            ",".join(guides),
            "-c:v",
            "libx264",
            "-threads",
            "2",
            "-preset",
            "veryfast",
            "-crf",
            "19",
            "-c:a",
            "copy",
            "-map_metadata",
            "-1",
            output,
        ]
    )
    verify(output, plan.handoff())


def render(plan, folder, guides=False):
    folder = Path(folder).absolute()
    need(not folder.exists(), "Choose a new output directory. Existing edits are protected.")
    need(not guides or plan.guide, "Supply a guide to make a proof.")
    folder.mkdir(mode=0o700, parents=True, exist_ok=False)
    master = folder / "cut.mp4"
    # Temporary media never becomes the named deliverable on failure.
    with tempfile.TemporaryDirectory(prefix=".render-", dir=folder) as work:
        temp = Path(work)
        command([*build(plan, temp), temp / "picture.mp4"])
        report = plan.handoff()
        report["verification"] = verify(temp / "picture.mp4", report)
        report["movie_sha256"] = file_digest(temp / "picture.mp4")
        report["status"] = "decoded locally, editorial review and release permission separate"
        if guides:
            proof(plan, temp / "picture.mp4", temp / "guides.mp4")
        if plan.captions:
            # Give a sidecar the movie stem for auto-discovery, except when already burned in.
            subtitle = "captions.srt" if "caption_style" in plan.data else "cut.srt"
            (folder / subtitle).write_text(plan.srt(), encoding="utf-8")
        save(folder / "timeline.json", report)
        if guides:
            (temp / "guides.mp4").rename(folder / "guides-review-only.mp4")
        (temp / "picture.mp4").rename(master)
    return {"output": str(master), "warnings": plan.warnings, **report["verification"]}
