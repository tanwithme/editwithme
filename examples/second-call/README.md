# The second call

[Play both cuts with sound](https://github.com/tanwithme/editwithme/releases/latest/download/second-call.html) before you read on. We made the clock, the bird and every sound you hear for this example.

[Source movie](clock.mp4) · [A](a.json) · [B](b.json) · [Vertical](vertical.json) · [Two-placement manifest](campaign.json)

## What changed?

I took one swing of the pendulum out of A. The doors were shut, so you might hear the difference before you see it.

If A sounds like a tune, keep those notes together. If B makes you think the bird is done and then he comes back, that extra second is doing something. [Tell your agent which one you wanted.](../../skills/editwithme/references/taste.md)

At 24 fps, A uses frames 0–47 and 72–119. B plays all 120 frames. Both keep the original whistles and the second look.

### Change the first picture instead

[Watch both views together](https://github.com/tanwithme/editwithme/releases/latest/download/two-openings.mp4). This pair keeps the full five seconds of B. The [opening recipe](openings.json) uses the whole clock on the left and a crop of the doors on the right. Both return to the same picture at frame 24. The first whistle lasts across that cut.

From the repository root, try the [opening comparison](../../skills/editwithme/references/openings.md) and [trace the sound](../../skills/editwithme/references/review.md).

```sh
python3 skills/editwithme/scripts/cut.py openings examples/second-call/openings.json --out ../starts --side-by-side
python3 skills/editwithme/scripts/cut.py find ../starts/cut-2/timeline.json "high whistle"
python3 skills/editwithme/scripts/cut.py unused examples/second-call/a.json clock.mp4
```

The first lookup should give you one sound interval and two picture intervals. The second should find the missing second of A, from 2 to 3 seconds. Keep the two questions separate. Which view do you want at the start? How long should the bird keep us waiting?

### Make a feed version and a vertical one

From the repository root, run

```sh
python3 skills/editwithme/scripts/cut.py campaign examples/second-call/campaign.json
python3 skills/editwithme/scripts/cut.py campaign examples/second-call/campaign.json --out ../two-placements --guides
```

You’ll get a five-second 4:5 cut and a four-second 9:16 cut. These small previews use sample margins. The vertical crop keeps the bird and clock face in view. The roof and pendulum may extend past the guide. Check the actual placement before delivery. Keep the guide copies private.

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
