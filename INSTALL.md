# Install editwithme

Use an agent that can read your clips and run local commands. Install the skill in the project where you’ll edit. Your footage stays outside the skill folder.

## With a folder

[Download the ZIP](https://github.com/tanwithme/editwithme/releases/latest/download/editwithme.zip). Move the extracted `editwithme` folder to your project’s `.agents/skills/` for Codex or `.claude/skills/` for Claude Code. Check that `SKILL.md` is directly inside `editwithme`. Start a fresh session and type `$editwithme` or `/editwithme`, respectively.

**Updating to 2.1.0?** Save a copy of your current skill outside the agent’s skills folder first, including any local changes. Put the new `editwithme` folder in the same position. Avoid nesting one copy inside another. Your existing 2.0 plans still work. Leave footage, project notes, taste rules and exports in their original project. For version 1, keep the earlier skill alongside this one and call `editwithme` by name.

## With a terminal

Run one of these commands from your project's Git repository using a [recent GitHub CLI](https://cli.github.com/manual/gh_skill_install). If `gh skill` isn't available, use the ZIP.

**Codex**

```sh
gh skill install tanwithme/editwithme editwithme@v2.1.0 --agent codex --scope project
```

**Claude Code**

```sh
gh skill install tanwithme/editwithme editwithme@v2.1.0 --agent claude-code --scope project
```

Confirm the installed `SKILL.md` says `2.1.0`. Restart your session after updating. If a previous install is already in place, keep your changes before replacing it. The folder method works without GitHub CLI.

## Make a video

Attach your video in a supported chat or give your agent the path to a local folder. If you have a reference, paste the Instagram, TikTok or YouTube link alongside it. [Tell the agent which part to try.](skills/editwithme/references/footage.md) For a critique, start with [the instructions](skills/editwithme/SKILL.md).

> Use editwithme. Take the interview in my footage folder and make a one-minute cut. Keep the question and the laugh. Give me the MP4 and the editable plan.

For a revision, name what should stay the same.

> At 0:12, show me her hands instead. Leave the audio exactly as it is.

To export a video with the included tools, use Python 3.10+, [FFmpeg](https://ffmpeg.org/download.html) and ffprobe 7+ with libx264 and AAC. The basic edit uses the Python standard library and needs no API key.

Ask your agent to run `python3 scripts/cut.py doctor` from the installed skill folder. Keep the project and original clips outside that folder. See [commands and examples](skills/editwithme/references/timeline.md) for the plan, captions and export checks.

| I need to… | Use |
|---|---|
| Cut footage, reframe, mix sound or add captions | [Local FFmpeg tools](skills/editwithme/references/timeline.md) |
| Try different opening pictures over one answer | [Opening comparison](skills/editwithme/references/openings.md) |
| Trace a line or fix a subtitle on a clean export | [Review and revisions](skills/editwithme/references/review.md) |
| Animate a graphic across several versions | [Remotion](skills/editwithme/references/editors.md#remotion) |
| Make a 3D object or turntable | [Blender](skills/editwithme/references/editors.md#blender) |
| Keep a Reel editable in Instagram Edits | [The Mac app’s own MCP connection](skills/editwithme/references/editors.md#instagram-edits), if available |
| Send a rough timeline to a finishing editor | [OpenTimelineIO](skills/editwithme/references/editors.md#editorial-interchange) |

Optional tools have their own setup and terms. For HDR, grading, tracking or complex audio, keep the original editing project.

## Rebuild the demo

The optional [demo](https://github.com/tanwithme/editwithme/releases/latest/download/second-call.html) needs only a browser. The full repository includes the example footage, source and tests. Choose a fresh output folder.

```sh
git clone https://github.com/tanwithme/editwithme.git
cd editwithme
python3 skills/editwithme/scripts/cut.py doctor
python3 examples/demo.py ../first-screening
```

Open `../first-screening/second-call.html`. Both MP4s, caption files and edit timelines are in the same folder. [Inspect the cuts](examples/second-call/README.md) or [run the tests](CONTRIBUTING.md).
