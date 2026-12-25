# Where was that moment?

> Where does she say “I thought it fit”? I remember seeing the bowl but I need the take with her face.

Start with the exact cut they remember. Use the editor’s timeline, or a saved `timeline.json` from a local render. Check the original around the match. The source of a voice can be different from the source of the picture.

## Find a line or an action

Run these examples from the installed skill folder. Substitute your project paths.

```sh
python3 scripts/cut.py find /project/v1/timeline.json "I thought it fit"
python3 scripts/cut.py find /project/edit.json --frame 72
python3 scripts/cut.py find /project/edit.json "lid rattles" --marker
```

- A phrase returns **whole caption cues** in edit order. Text matching ignores case and punctuation and can cross cue boundaries. The default allows up to one second between cues. Use `--max-gap 0` for touching cues only. Exit 1 means no match, 2 means the check failed. A miss can be an uncaptioned word, a spelling difference or a different cut. Check the source transcript separately.
- `--frame` looks up one output frame. `--marker` searches private shot notes and individual saved markers. A plan may include `"markers": [{"at": 72, "frames": 6, "kind": "sound", "label": "lid rattles"}]`. Use `sound`, `picture` or `note`. Markers stay off screen.
- The result lists cut and source intervals at the **output** rate, start inclusive and end exclusive, plus seconds. A line crossing a join can point to multiple recordings. `sync` names the mapped shot audio, `bed` a separate mix. `picture`, `cutaway` and `overlay` describe the contributing pictures. An opaque insert can cover another layer. A still has no source duration.
- The saved map works offline and never opens its listed media. A live plan checks its files. Old maps with incomplete sound information say `possible sync`. Check availability, audible words, source offsets, muted passages and actual visibility before quoting. Return all plausible hits if the question is ambiguous. A lookup needs no export.

## Did the line survive the edit?

```sh
python3 scripts/cut.py find /project/v1/timeline.json "I thought it fit" --source take.mov /project/take.srt
```

This goes the other way. Search a supplied source transcript, including words that never made the cut. Use the exact source name as written in the plan. Match the SRT to that recording and its original clock. The report lists each overlap with the edit. A partial overlap applies to that shot only. Check both sides when adjacent shots split a phrase. An empty `uses` list means there’s no mapped overlap under that name. If `listed` is false, check your filename before drawing a conclusion. A picture match alone cannot tell you whether we heard the line.

## What did we leave out?

```sh
python3 scripts/cut.py unused /project/a.json take.mov --track picture
python3 scripts/cut.py unused /project/a.json take.mov --also /project/b.json --track either
```

Compare one source against the named plans in the same project folder. Include the input `openings.json` to count all the alternate pictures too. Use `picture` for unused frames, `sound` for unselected audio or `either` for gaps on both. The result gives source seconds. It counts layers as picture, excludes muted shot sound, includes the bed and merges byte-identical copies under different names. Reading the source files can take time.

The boundary is the plans you named. A covered shot counts as selected. When checking both tracks, the tool uses the duration they have in common. Native edits, trimmed copies, different encodes and posts need their own checks. Verify stream lengths and offsets. These are leads for another look. “We didn’t use it in these two plans” is a smaller claim than “nobody’s seen it.”

Look at quiet stretches as well as action. Search for the thing someone was responding to. A laugh with no visible cause can send you back to the few seconds before the shot you thought you wanted.

## Can I read it?

```sh
python3 scripts/cut.py pace /project/edit.json
python3 scripts/cut.py pace /project/v1/timeline.json --cps 22 --seconds 0.6
```

Start with the flagged phrases and their neighbors. Defaults flag over 30 characters per second or under 0.4 seconds. Spaces and punctuation count. Line breaks count as spaces. The tool counts Unicode code points. Adapt the prompts to the language, reader and screen. A short “No” can be perfect. A long number can need more time than its length suggests.

Listen before borrowing time from a pause. Regroup words while keeping their order, speaker and meaning. Don’t move the answer ahead of the joke. Check [the actual lettering](finish.md#let-a-line-stay-still) at the intended size.

## Fix the subtitles

For a clean local movie rendered with version 2.1 or later, keep its original `timeline.json` beside `cut.mp4`. Correct a copy of the base plan beside the source files. Use the base plan even for a different opening picture over the same soundtrack.

```sh
python3 scripts/cut.py subtitles /project/corrected.json /project/v1/cut.mp4 /project/revised.srt
```

This creates one new SRT. It checks the movie hash against the saved timeline and compares the underlying shot, layer and mix instructions. It leaves the movie, old subtitles and historical map alone. Select the new SRT explicitly in your player and listen through the changed phrase. Keep the corrected plan with this revision for future searches.

If the words are burned into the picture, change the text in the selected edit, render new pictures, and [protect the original audio](timeline.md#narrow-revisions). For older exports, verify the timing against the chosen movie in its editor. Never invent a fingerprint for an older file.
