# The second call

[Watch both versions](https://github.com/tanwithme/cut-with-me/releases/latest/download/second-call.html) before reading further. This is an original animated timing study. The cuckoo is a fictional mechanical toy. Every model, sound and cut in this example was made for the project.

[Source movie](clock.mp4) · [A](a.json) · [B](b.json) · [Vertical](vertical.json) · [Two-placement manifest](campaign.json)

## What changed?

A uses source frames 0–47 and 72–119. B uses all 120 frames. With a 24 fps clock, the missing 24 frames remove one full pendulum cycle between the whistles. The doors are shut on both sides of the join. Both calls, their pitches and the second look are intact.

The question is what that interval does for you. If the shorter cut makes a tune, try protecting the rhythm in your own scene. If the longer cut makes the second call feel like a reply, look for another moment where a viewer could think the action is over. A different scene might call for the opposite edit.

### Run a two-placement rehearsal

From the repository root, run

```sh
python3 skills/cut-with-me/scripts/cut.py campaign examples/second-call/campaign.json
python3 skills/cut-with-me/scripts/cut.py campaign examples/second-call/campaign.json --out ../two-placements --guides
```

The example makes a five-second 4:5 feed study and a four-second 9:16 cut. These are small review rasters with illustrative margins. The vertical crop favors the bird and the clock face. The outer roof and pendulum can sit outside the inner guide. For a different brief, protect different details. Keep the guide copies out of publication.

### Rebuild the source

Use Blender with Cycles, Python 3 and FFmpeg. Run from this folder with a fresh private `BUILD` path. Substitute your own paths on Windows. The source was built using Blender 5.2. Use `--metal` only on a compatible Mac, or omit it for CPU rendering.

```sh
BUILD="$HOME/second-call-build"
mkdir "$BUILD"
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python make/clock.py -- "$BUILD" --save --size 960 --samples 14
python3 make/foley.py "$BUILD/sound.wav"
ffmpeg -nostdin -n -framerate 24 -start_number 1 -i "$BUILD/clock-%04d.png" -i "$BUILD/sound.wav" -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv444p,colorspace=ispace=bt709:iprimaries=bt709:itrc=iec61966-2-1:irange=tv:all=bt709:range=tv:format=yuv420p" -map_metadata -1 -c:v libx264 -crf 15 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -c:a aac -b:a 192k -movflags +faststart "$BUILD/clock.mp4"
```

[The Blender file generator](make/clock.py) builds the case, hinges, clock face, moving carriage, bird and pendulum, then lights and renders 120 frames. [The sound generator](make/foley.py) synthesizes the ticks, latches and whistles as 48 kHz stereo. The color conversion above assumes these display-referred PNGs. Do not apply it blindly to other sources. Renderer and encoder versions can change individual pixels.
