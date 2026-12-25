# Choose the editor by the handoff

Keep a working native timeline when the person has one. Confirm that the actual tool, version, project and export function are available. A product page or a configured connection cannot establish that an operation succeeded.

| Need | First path | Limit to check |
|---|---|---|
| Local cuts, reframing, synchronized dialogue, sound bed, image or video layers, captions, MP4s | [Bundled FFmpeg renderer](timeline.md) | SDR, basic mix, no tracking, no automatic speech recognition |
| A Reel the creator wants to keep editing in Instagram Edits | Native desktop Edits via the maker’s authorized local MCP connection | Tool availability changes by screen and version |
| Reusable frame-driven graphics or data variations | [Remotion](#remotion) as a layer or the existing composition | Separate license, dependencies, browser and render environment |
| A real 3D angle, turntable, product study or transparent object | [Blender](#blender) | Exact model revision, space, lighting, render cost and alpha |
| Grading, multicam, tracked masks, long dialogue, complex audio or a team finish | Original NLE, conform from a [rough timeline](#editorial-interchange) when useful | Confirm import and relink in the receiving version |

The shortest path to a good cut is often one editor. Avoid round trips that flatten an approved timeline. Choose optional software only for an actual need. Review external processing, licenses and costs before enabling it.

## Instagram Edits

This is an agent procedure for the app’s own MCP tools. No token, unofficial server or publishing client ships here. See this [independent Mac walkthrough](https://publora.com/blog/instagram-edits-desktop-mcp) for setup context. Confirm all controls in the installed app.

1. If already connected, use that connection. Otherwise, with permission, have the owner use Edits for Mac’s Automation settings and the app-generated setup for their agent. Leave sign-in and secrets in the owner’s local client. Never paste access tokens in chat or a project, guess endpoints or forward the server to the internet.
2. Discover the exposed tools. Look for the equivalents of `appState` and `getCapabilities`. Confirm the active project and that the shared editor window is free. Preserve the original with a duplicate or a new project when appropriate. Never navigate away from another person’s unsaved edit.
3. Open the intended project. **Refresh tool discovery inside the editor.** Read the timeline before mutating it. Import only authorized local media through the app’s supported picker or import tools. If a bookmark is missing, request native file access to that source. Do not tamper with the app’s private database.
4. If a local plan was supplied, `python3 scripts/cut.py check cut.json` gives ordered clips, source in, output at, end, length, guide and mix. Convert frames to seconds with the stated rate. For example, 48 frames at 24 fps is two seconds. Confirm whether a native trim expects a delta, duration or absolute point. Test one operation and read it back. Make the native timeline authoritative as soon as editing begins.
5. Refresh clip IDs after splits or trims. Reframe a punch-in with a split and a fixed proportional transform when the desired entry is a hard cut. Preserve continuous production sound across picture-only edits. Check extracted audio for duplicate playback or gaps. If a link breaks during a picture edit, use one aligned independent copy of the original sound and mute its embedded duplicates. Play across each split before saving.
6. Use native captions and transforms where they support the brief. Check actual boundaries, speech and layer order. Pin aspect, raster, frame rate and SDR/HDR explicitly on export. A vertical canvas can still produce a letterboxed file. Follow the native export status to completion and inspect the downloaded movie.
7. For a requested editable archive, save, verify the project ID, then rediscover home-screen tools. If the installed version offers `exportMcomp`, export the identified project and verify media and reopenability on an authorized copy. No editable handoff claim from a movie alone.

Without a live connection, deliver a timecoded handoff, or a local preview if within scope. Do not present JSON as an importable Edits archive. Export permission never implies permission to post or run a trial.

## Remotion

Use this when a graphic needs to change with time, data or a campaign variable. [Remotion’s agent guidance](https://www.remotion.dev/docs/agents/skills) and [CLI](https://www.remotion.dev/docs/cli/render) describe the production route. Remotion has its own [terms](https://www.remotion.dev/docs/license), [pricing](https://www.remotion.dev/pricing) and [render reporting](https://www.remotion.dev/docs/telemetry). Confirm eligibility before use. Do not enable paid rendering by assumption.

The [optional component](../scripts/motion/index.jsx) draws rays or a ring on transparency. Nothing is added by default. Copy the standalone `scripts/motion` folder into a private work directory without `!` in its absolute path. Webpack reserves that character. Use a supported Node LTS and npm. Installation and the first browser download require network access. The example takes simple graphics props and never needs your footage.

```sh
cd motion
npm ci --ignore-scripts --no-audit --no-fund
npm run preview
```

Preview the component when designing. Stop the server afterward. For a **development test**, choose a fresh output filename and run the locked [transparent ProRes](https://www.remotion.dev/docs/transparent-videos) setup.

```sh
npm run plate -- ../accent.mov --props=./rays.json --is-production=false
```

For production, apply the current license and reporting rules. Keep credentials outside the project. Edit [the input props](../scripts/motion/rays.json) for color, stroke, shape (`rays` or `ring`), even square size, frame count and integer rate. Match the timeline. The generated SVG elements are data-driven. Adjust the component or its props to change them. Use `accent.mov` as a timed `layers` item. Inspect edge frames against a dark and a light background.

A preexisting Remotion production can stay in React. Map frames from one source, use local cleared assets and frame-driven motion, wait for actual fonts, inspect at final size and export only what was requested.

## Blender

Use the exact authored scene when animation, lighting, constraints or product details matter. For a new object, start from the function, real dimensions if known and the two views that reveal the shape. Name editable controls. Use curves for profiles, bevels for edges and editable instances for repeated parts. Check the silhouette before adding reflections. An inferred back view or material is a design proposal. Rendering cannot prove physical fit, performance or a manufactured finish.

The [starter](../scripts/insert.py) uses [background Blender](https://docs.blender.org/manual/en/latest/advanced/command_line/render.html) and FFmpeg. Run from this skill with Blender on PATH, the standard macOS app, or `--blender PATH`. Use a new output directory in the project.

```sh
python3 scripts/insert.py /project/rosette --frames 24 --fps 24 --size 512
python3 scripts/insert.py /project/model-turn --model /project/part.glb --frames 48 --fps 24 --size 768
```

The first command authors an editable brass rosette. The second builds a studio around a trusted, static, self-contained GLB. It centers and scales the **rig** for framing. It rejects links, extensions, rigs, morphs, cameras and animation. It does not certify asset safety. Never open untrusted models, run embedded code or treat `--disable-autoexec` as a security sandbox. The starter writes `insert.blend`, straight-alpha PNGs and a silent QuickTime Animation `insert.mov`. The turn is sampled over the requested frames without a repeated end frame. `--turn 0` holds still.

For an authored scene, preserve the original. Inspect with [automatic scripts disabled](https://docs.blender.org/manual/en/5.0/advanced/command_line/arguments.html). Confirm camera markers, linked resources, simulation caches, frame start/end, rational fps, film transparency, display transform and alpha interpretation. Render a few representative views and a continuous motion test before an expensive run. Keep lossless plates, handles and a scene revision. Map each shot back to its scene revision, camera, inclusive source frame range and frame rate. A moving highlight can be the cut point. Match it across the join and inspect the first whole view of the object. Replace only the affected plate when the model changes. For a moving camera match perspective, track, contact shadow, occlusion, grain and light in a proper compositor. The local renderer is for screen-space placements.

## Editorial interchange

For an editor who needs the cuts, use the optional [OpenTimelineIO](https://opentimelineio.readthedocs.io/en/latest/) helper with a compatible Python installation. It writes a rough video and sync-sound assembly from same-rate clips with relative references.

```sh
python3 -m pip install opentimelineio
python3 scripts/handoff.py /project/cut.json /project/rough.otio
```

Use a private virtual environment. Keep the OTIO beside the plan and the media in place. It references source files. It does not package footage or reproduce reframing, mixing, graphics, captions, grading or a music bed. Use the reference MP4 and timeline report to finish those layers. Timecode offsets, mismatched rates and stills require native conform. Test a short import in the actual receiving editor before promising compatibility. Check source in/out, track assignment, first and last frames, sync and relinks. Never share the project by default.
