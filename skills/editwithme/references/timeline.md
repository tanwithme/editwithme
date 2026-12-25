# Local timeline and commands

Run these commands from the `editwithme` skill folder. Or pass the absolute path to `scripts/cut.py` from any private project. On Windows use an appropriate Python launcher. Paths below are examples.

## Requirements and boundaries

Python 3.10+, FFmpeg and ffprobe on PATH with libx264, AAC and the listed filters. Use version 7 or newer of both tools. `doctor` reports a missing binary, an old version or an unknown build separately. If a snapshot has no recognizable release number, confirm its capabilities before use. No Python dependencies for basic cuts, inspection, subtitles, guide proofs or comparisons. Optional burned captions use Pillow with FreeType and a cleared local TTF or OTF. Use a private virtual environment for optional packages. See [FFmpeg filters](https://ffmpeg.org/ffmpeg-filters.html) and [ffprobe](https://ffmpeg.org/ffprobe.html).

Use trusted local media normalized to compatible SDR. Keep camera originals. Preflight phone rotation, non-square pixels, cadence, mixed color, log/HDR, edit lists, channel layouts and offsets. The tool does not grade or tone map, perform tracking, transcribe speech, denoise, measure legal compliance or supply fonts or music. It rejects known HDR/wide-gamut cases. Missing tags can hide them. Check the actual sources. Use the native project for complex timelines and finish work.

```sh
python3 scripts/cut.py doctor
python3 scripts/cut.py inspect /project/take.mp4 /project/room.wav
python3 scripts/cut.py study /project/reference.mp4
python3 scripts/cut.py check /project/cut.json
python3 scripts/cut.py render /project/cut.json /project/v01 --guides
python3 scripts/cut.py verify /project/v01/cut.mp4 --plan /project/cut.json
```

`study` suggests change points and quiet intervals. `--threshold 0.32 --db -40 --hold 0.25` are its default detection settings. The minimum quiet duration is in seconds. A cut hidden by a matched motion may be missed. Inspect the event. No automatic removals.

For a [line, frame or unused source range](review.md), a [caption pace check](review.md#can-i-read-it) or [several pictures over one soundtrack](openings.md), use the same timeline. No second editor is required.

## Minimal plan

Create a new JSON file beside the media. A single two-second selection at 24 fps can be this small.

```json
{
  "size": [1080, 1920],
  "fps": 24,
  "shots": [{"file": "take.mp4", "in": 12, "frames": 48}]
}
```

All times are **zero-based frames at the output rate**, end exclusive. `in` is time from the source start converted to that grid. `at` is time from the start of the edit. `frames` is a duration. At 24 fps, `in: 12` starts half a second in. `frames: 48` ends at source time 2.5 seconds, excluding that instant. For a 29.97 timeline use `"30000/1001"`. Convert seconds to ticks by multiplying by the exact rate and rounding once at each boundary. Verify mixed or variable frame rates against decoded motion.

The plan accepts 24, 25, 30, 48, 50 and 60 or strings `"24000/1001"`, `"30000/1001"` and `"60000/1001"`. Width and height must be even integers from 64 to 8192. Use relative files within the plan directory and its subfolders. No URLs, parent paths or media symlinks that escape the project. Stage authorized working copies when needed. Never commit a real project to the public toolkit.

## A fuller example

An **illustrative** rehearsal with a two-second sound-led close-up, then three seconds of a wider angle. Replace the files, exact cues and working guide with the current source evidence. Omit any unrequested layer.

```json
{
  "placement": "Vertical review",
  "size": [1080, 1920],
  "fps": 24,
  "guide": {"source": "Provisional example only", "box": [0.09, 0.12, 0.86, 0.76]},
  "protect": [
    {"at": 0, "frames": 48, "label": "latch", "box": [0.18, 0.29, 0.64, 0.53]}
  ],
  "shots": [
    {"file": "close.mov", "in": 72, "frames": 48, "beat": "Click", "anchor": [0.4, 0.5]},
    {"file": "wide.mp4", "in": 24, "frames": 72, "beat": "Release", "gain_db": -2}
  ],
  "layers": [
    {"file": "detail.png", "at": 54, "frames": 30, "box": [0.52, 0.15, 0.83, 0.38]},
    {"file": "rosette/insert.mov", "at": 88, "frames": 24, "box": [0.22, 0.18, 0.52, 0.46]}
  ],
  "bed": {"file": "room.wav", "in": 0, "gain_db": -22},
  "captions": [
    {"at": 10, "frames": 33, "text": "[Latch clicks]"},
    {"at": 52, "frames": 50, "text": "Now try it."}
  ],
  "caption_style": {"font": "fonts/Approved.ttf", "px": 54, "stroke": 2, "center": [0.48, 0.69], "lines": 2, "fill": "#FFFFFF"}
}
```

- **Shots** run in order. Each needs `file`, `in` and `frames`. Use MP4, M4V, MOV, MKV, WebM or a still PNG/JPEG at `in` zero. `fit` defaults to `cover` with a proportional crop. `anchor` sets the fraction of excess width and height removed from the left and top, from 0 to 1. It defaults to the center. `contain` uses black padding and takes no anchor. Check borders at export. A `beat` is a private note. Optional `crop` is `[left, top, width, height]` in even pixels in the upright source, applied before fitting. Check the entire action, especially after rotation.
- **Markers** are private reminders on the output clock. Give each `at`, `frames`, `label` and optionally `kind` of `picture`, `sound` or `note`. [Look up a marker](review.md#find-a-line-or-an-action) without rendering.
- **Sound** follows the source. Use `mute: true` or `gain_db` between −90 and +12. A silent shot gets stereo silence. One optional bed starts with the timeline and must last the full cut. Use a pre-mixed bed for timed changes. The engine mixes at 48 kHz stereo without automatic ducking or loudness normalization. Listen for clipping and inspect the actual decoded mix. Use separate stems or a DAW when needed.
- **Boxes** use normalized `[left, top, right, bottom]` corners in the final canvas. Protected subjects and interface obstructions use `protect` with time spans. `guide.source` names the guide and its status. [Guide procedure](placements.md)
- **Layers** have `file`, `at`, `frames`, `box` and optional source `in`. They fit proportionally inside the box, are silent and use hard entries and exits. Use PNG, supported video or straight-alpha MOV. Inspect actual transparency. The default `overlay` requires the box to fit the guide and avoid protected areas and other overlays during the same time. A `role` of `cutaway` permits full-frame B-roll over continuing original sound. It still respects declared protected subjects. It fits inside its box, so preframe it to fill when necessary. Layers paint in list order, then captions. Review overlaps with cutaways manually.
- **Captions** use ordered, non-overlapping `at`, `frames` and `text` on the final timeline. They write `cut.srt` for automatic discovery in compatible players. A burned-in version writes `captions.srt` to avoid displaying the words twice. Only add `caption_style` to burn them in. Install Pillow separately, supply a font and set `px` and `center`. Optional `stroke` is black, `fill` is hex, and `lines` limits explicit line breaks (default 2). Use JSON `\n` for a line break. No automatic wrapping. Check that the font really supports the language. A measured replacement glyph can still fit.
- **Guide copy** adds green inside margins, red protected boxes and cyan overlay or painted caption bounds. It is separate from `cut.mp4`. Sidecar captions are positioned by the player. The boxes cannot tell whether a subject moved out of frame. Check live placement previews.

`check` validates and prints a timeline including source intervals and output positions. It does not render. `render` writes into a **new** folder and verifies the decoded master against size, frame count, cadence and mix. `timeline.json` contains local source names and notes. Keep it private. On failure read the diagnostic. Use a fresh output path after repair. The renderer never publishes. Do not guess that missing checks passed.

## Bring captions across a cut

Use approved timecoded words when available. Otherwise a local speech reader such as [Whisper](https://github.com/openai/whisper) can create a draft SRT. Installation and model acquisition may require a download. Use a trusted installation and approved local model. For example, `whisper take.mp4 --model /models/base.pt --output_format srt --output_dir draft` in a new work folder. Keep material local unless the maker has authorized the specific transfer. Review names, negations, units, speaker changes and meaningful sounds against the actual mix. Speech recognition can miss a qualification or invent words in quiet passages.

For a clean plan without captions, choose **one** timing source. Write to a new plan beside it.

```sh
python3 scripts/cut.py captions cut.json timed.json --source take.mp4 draft/take.srt
python3 scripts/cut.py captions cut.json timed-from-mix.json --final approved-mix.srt
```

Use plain UTF-8 SRT with comma milliseconds. The source file name must match a shot exactly. Repeat `--source FILE SRT` for additional sources. Supply cues on the same clock as the source picture. Contiguous splits can keep one cue, removed passages disappear, and repeated selections repeat their cues. A partial cue stops the import so you can listen and regroup the words. A muted clip does not supply speech. A separate spoken bed, changed sync or existing final mix calls for `--final`. Check the new plan, render and review in context.

## Campaign checks

Put the manifest beside the named plan files. Run first without `--out` to preflight only. Specify `--out` to build the requested set after all versions pass. Use `--guides` when each plan supplies a guide.

```json
{
  "must_keep": [
    {"file":"demo.mov","in":100,"frames":30,"fps":24,"sound":true,"reason":"Condition and reply"}
  ],
  "versions": [
    {"name":"hero","cut":"hero.json","size":[1920,1080],"frames":720},
    {"name":"vertical","cut":"vertical.json","size":[1080,1920],"frames":360}
  ]
}
```

```sh
python3 scripts/cut.py campaign /project/campaign.json
python3 scripts/cut.py campaign /project/campaign.json --out /project/review-01 --guides
```

A lock requires one continuous shot containing the specified interval from the named file. `sound: true` also requires reported source audio timing across that interval with no declared mute or gain change on that shot. It cannot detect silence or a gap within the recorded track. Use version-level `must_keep` for different rates or requirements. This checks plan structure. It cannot prove a source identity from its filename, confirm the interval carries the right words, or detect masking and occlusion. Check the actual cut and revision.

## Narrow revisions

```sh
python3 scripts/cut.py compare approved.mp4 revised.mp4 --keep sound
python3 scripts/cut.py replace approved.mp4 new-mix.m4a review.mp4 --keep picture
python3 scripts/cut.py replace approved.mp4 new-picture.mp4 review-02.mp4 --keep sound
```

`replace` is for aligned, MP4-compatible tracks. It copies only one video and one audio track without re-encoding, checks the result and compares the protected track. It does not carry chapters, subtitles, attachments or other streams. Keep the baseline intact. Check duration, sync and the change itself.

`compare` accepts `picture`, `sound` or `both`. It hashes packet payloads, timing, flags and selected stream properties for the protected kind. Exit 0 means those checks match, 1 means a difference, 2 means invalid input or incomplete checking. A mismatch after re-encoding can be perceptually negligible. A match says nothing about the intended change or audience response.

For the [offline comparison](taste.md#compare-your-own-cuts), use `audition`. For an editable rough assembly see [the optional handoff](editors.md#editorial-interchange).
