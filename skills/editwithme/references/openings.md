# Two pictures, one answer

> Can we start on her face while we hear the lid rattle? I still want the version where you see the bowl. Keep everything else.

Find the whole exchange first. Listen past the apparent ending. Mark the first frame both versions should share. If the maker has a selected timeline, work there. Duplicate the sequence, lock sound and the common ending, change only the earlier picture and verify the actual exports. Use two different edits if the opening words change too.

## Give both starts a chance

Choose pictures that invite different questions. Seeing the gap makes us wonder if the bowl can be fixed. Seeing the potter listening makes us wonder what she heard. Both need to reach a real answer. Never move a reaction across takes to manufacture one.

Watch through the first reward and the return to the common shot. Check which detail survives the crop, whether you can tell who is speaking and whether the picture gives away the ending. If two files feel like the same idea, say so. If both work, keep both. A different crop for another platform can be a useful delivery without being another story.

## Make the local versions

For a fresh local cut, start with one [plan](timeline.md#minimal-plan) for the full program. Put `openings.json` beside it. In this example `edit.json` runs longer than 48 frames at 24 fps.

```json
{
  "cut": "edit.json",
  "join": 48,
  "openings": [
    {"name": "Bowl", "why": "Which part is loose?"},
    {
      "name": "Listener",
      "why": "Can you tell what she heard?",
      "picture": [
        {"file": "listener.mov", "in": 72, "frames": 48}
      ]
    }
  ]
}
```

- `join` is the first shared frame, counted from zero. The first entry always uses the base plan. Give each entry a unique name and a reason.
- Each later `picture` is an ordered list of ordinary shots totaling exactly `join` frames. Use `file`, `in` and `frames` with optional `fit`, `anchor`, `beat` or `crop`. Omit sound settings. Only the base plan supplies sound. A portrait crop can use `"crop": [160, 80, 540, 960]` in even upright pixels, left, top, width, height. Verify the source is large enough.
- The base layers, captions, guide and protected boxes stay at the same times. A full-screen cutaway can hide an opening. A new picture can put a face under a caption. Review both. For different text, timing, graphics or sound, use separate [plans](timeline.md#campaign-checks).

From the installed skill folder, preflight first. Choose a new output directory.

```sh
python3 scripts/cut.py openings /project/openings.json
python3 scripts/cut.py openings /project/openings.json --out /project/starts --side-by-side
```

Open `cut-1/cut.mp4` and `cut-2/cut.mp4`. Each has its own `timeline.json` and any requested subtitles. For two versions, `--side-by-side` also makes `together.mp4` with the first on the left and the second on the right, playing one soundtrack. The review copy omits optional subtitle tracks. Use the individual cuts for reading checks. For more than two starts, omit that flag.

Match the color treatment of the sources before building the pair. Conflicting known primaries or transfer functions need a managed conversion. A missing tag leaves the color uncertain.

The renderer encodes the shared picture once from the join onward and uses one complete mix. It checks frame timing, different decoded opening pictures, identical decoded pictures from the join, and matching sound packets and decoded samples in the finished files. It stops on identical starts or a changed ending. These checks are between the **new** cuts. For a previously approved master, [compare it separately](timeline.md#narrow-revisions). The common AAC mix can differ from a camera original. An encoding difference alone can change a pixel. Only watching can tell you if the change matters.

## Come back to a choice

Keep `openings.json` from the output with its numbered cuts. The input of the same name is the editable recipe. The output lists what was rendered and the hash of each movie. Record which version and moment the maker reviewed. A side-by-side preference can settle an opening while the full film still needs a viewing. Keep the prior export on revisions. For a [subtitle-only correction](review.md#fix-the-subtitles), reuse the movie.

For other placements, revisit what the viewer sees, hears and gets from each cut. Keep full films distinct from short comparison windows. Only add post copy, cover choices or a release plan when requested. A review decision never posts a video.
