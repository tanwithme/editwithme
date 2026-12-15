"""Locate possible edit points and quiet intervals without sending media anywhere."""

import re

from media import FF, INPUT, duration, need, probe, streams
from plan import number


def study(path, threshold=0.32, db=-40, hold=0.25):
    import subprocess
    from collections import deque

    number(threshold, "scene threshold", 0.01, 1)
    number(db, "silence threshold", -100, -1)
    number(hold, "minimum quiet duration", 0.01, 120)
    info = probe(path)
    v, a = streams(info, "video"), streams(info, "audio")
    need(len(v) == 1 and len(a) <= 1, "Choose one video stream and at most one audio stream.")
    total = duration(info, v[0])
    # Reduced picture for an inexpensive *lead*, never for final timing.
    vf = (
        f"scale=320:-2,select='gt(scene,{threshold:.6f})',metadata=mode=print:key=lavfi.scene_score"
    )
    cmd = [*FF, *INPUT, "-threads", "2", "-i", str(path.resolve()), "-map", "0:V:0", "-vf", vf]
    if a:
        cmd += ["-map", "0:a:0", "-af", f"silencedetect=noise={db:.3f}dB:d={hold:.6f}"]
    cmd += ["-f", "null", "-"]
    cmd[cmd.index("error")] = "info"
    flags = []
    gaps = []
    opened = None
    last = deque(maxlen=6)
    with subprocess.Popen(
        cmd,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        errors="replace",
    ) as proc:
        for line in proc.stderr:
            last.append(line)
            if "Parsed_metadata" in line:
                change = re.search(r"pts_time:\s*([\d.eE+-]+)", line)
                if change:
                    flags.append(round(float(change[1]), 4))
            if "silencedetect" in line:
                match = re.search(r"silence_(start|end):\s*([\d.eE+-]+)", line)
                if match:
                    t = round(float(match[2]), 4)
                    if match[1] == "start":
                        opened = t
                    elif opened is not None:
                        start = max(0, opened)
                        end = min(total, t)
                        if end - start >= hold:
                            gaps.append([start, end])
                        opened = None
        need(proc.wait() == 0, "".join(last))
    return {
        "file": path.name,
        "duration_s": total,
        "change_candidates_s": flags,
        "quiet_intervals_s": gaps if a else None,
        "settings": {"scene_threshold": threshold, "quiet_db": db, "min_seconds": hold},
        "use": "Inspect nearby motion and sound. These can be flashes, pauses or room tone. No automatic cuts or saved preferences.",
    }
