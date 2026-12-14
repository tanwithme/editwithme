# Cut With Me

**An open-source video editing skill for AI agents, by tanwithme studio.**

Give it footage, a brief, or a cut that almost works. It helps your agent find the moment worth keeping, make the edit, and learn what you meant by “a little faster.”

**[Try the two cuts](https://github.com/tanwithme/cut-with-me/releases/latest/download/second-call.html)** · **[Download the skill](https://github.com/tanwithme/cut-with-me/releases/latest/download/cut-with-me.zip)** · [Read the instructions](skills/cut-with-me/SKILL.md)

[![The Cut With Me screening room showing a red bird in a blue cuckoo clock beside the question “Which cut would you keep?”](examples/second-call/screening-room.png)](https://github.com/tanwithme/cut-with-me/releases/latest/download/second-call.html)

## Start with a nine-second experiment

Download **[The second call](https://github.com/tanwithme/cut-with-me/releases/latest/download/second-call.html)** and open the HTML file in a browser. Turn on sound and press **Play both**. Pick A, B, both or neither before opening **What changed?** You can load your own clips, too. The page works offline and needs no account.

One editor hears two notes of a tune. Another hears a bird come back because it forgot to say something. The difference is one second.

That’s the part we want an agent to learn. If you keep a pause because the joke needs it, the next edit should give the joke room. It shouldn't add a second to every shot.

## Put it to work

If you’re using an agent that can read files, give it the [skill folder](skills/cut-with-me) and try a request like this.

> Use Cut With Me on the clips in this project. Make a vertical Reel. Start with the first failed attempt. Keep the laugh after the fix. Let me hear the room. Return a playable cut and separate captions. Keep it private.

Or start with a smaller question.

| What you need | What to ask |
|---|---|
| A hook that belongs to the film | “Give me one opening that explains the process and one that lets me discover it through sound. Play each through the reveal.” |
| A reference translated to your taste | “I like how this film waits before cutting away. Find where that would work in ours. Leave our colors and music alone.” |
| Audience research | “From these permitted comments, what are first-time buyers actually trying to see? Look for the opposite view too. Which shot would you move?” |
| A longer story | “Cut the interview around the moment she changed her mind. Keep her uncertainty and the exchange that explains it.” |
| A campaign | “Build the 30-second hero and a 15-second vertical version. Keep the qualification with the demonstration. Check each against its placement guide.” |
| A precise revision | “Change the music after the door closes. Preserve the approved picture and verify it.” |

No previous work is required. The agent can start with what you have. When a choice matters, it can show the same moment two ways and take your reason into the revision. Reusing a preference across projects is opt-in.

## Install

**Without a terminal** · [Download the ZIP](https://github.com/tanwithme/cut-with-me/releases/latest/download/cut-with-me.zip), unzip it and keep the whole `cut-with-me` folder together. For a project install, place it under [Codex’s `.agents/skills/`](https://developers.openai.com/codex/skills/) or [Claude Code’s `.claude/skills/`](https://code.claude.com/docs/en/skills). Start a fresh session and invoke `$cut-with-me` in Codex or `/cut-with-me` in Claude Code. Other agents can read `SKILL.md` directly.

**With a recent [GitHub CLI](https://cli.github.com/manual/gh_skill_install)** · Choose one command from the project folder. If your CLI lacks `gh skill`, use the ZIP above.

```sh
gh skill install tanwithme/cut-with-me cut-with-me@v1.0.0 --agent codex --scope project
gh skill install tanwithme/cut-with-me cut-with-me@v1.0.0 --agent claude-code --scope project
```

Creative direction, hook work and review need only the instructions and appropriate source access. To make local videos, the agent needs permission to run **Python 3.10+** and **[FFmpeg](https://ffmpeg.org/download.html) 7+ with ffprobe, libx264 and AAC**. The core uses the Python standard library. No API key. Use trusted local files and work outside this repository.

### Run the example from source

```sh
git clone https://github.com/tanwithme/cut-with-me.git
cd cut-with-me
python3 skills/cut-with-me/scripts/cut.py doctor
python3 examples/demo.py ../first-screening
```

Open `../first-screening/second-call.html`. You’ll also have the two MP4s, timed SRT files and source maps. Choose a new output directory on each run. [See how the clock was made](examples/second-call/README.md).

## Choose the right tool

| Workflow | What ships |
|---|---|
| [Local editing](skills/cut-with-me/references/timeline.md) | FFmpeg cuts, crops, sync sound, an audio bed, stills, transparent inserts, SRT import and export, optional burned captions, guide proofs and protected-track comparison |
| [Remotion](skills/cut-with-me/references/editors.md#remotion) | A working React component with editable inputs and transparent ProRes output. Separate installation and licensing apply. |
| [Blender](skills/cut-with-me/references/editors.md#blender) | An editable 3D scene builder, static GLB turntable and transparent plates |
| [Instagram Edits](skills/cut-with-me/references/editors.md#instagram-edits) | A native workflow for agents with the Mac app’s MCP connection. The app, sign-in and connection are separate. |
| [Editorial handoff](skills/cut-with-me/references/editors.md#editorial-interchange) | Optional OpenTimelineIO assembly for a finishing editor. Relink and check in the destination. |

Keep a working editor if it already does the job. The bundled renderer targets straightforward SDR cuts. Use a dedicated finishing workflow for HDR, complex mixes, tracking and color-critical work.

## Inside the editing practice

- [Taste and reference films](skills/cut-with-me/references/taste.md) · Learn from one real choice and remember its exceptions.
- [Story, picture and sound](skills/cut-with-me/references/story.md) · Build a journal, a conversation, a product film or a longer arc.
- [Attention and audience](skills/cut-with-me/references/attention.md) · Find an honest hook, challenge the obvious cut, and separate audience evidence from a prediction.
- [Campaigns](skills/cut-with-me/references/campaigns.md) · Keep approved claims and conditions together across versions.
- [Platform guides](skills/cut-with-me/references/placements.md) · Protect important areas, caption meaningfully and check the real placement.

## Privacy and license

The core scripts and screening room operate locally. Your agent, model provider, optional editors and research tools have their own data policies. A generated screening page contains both clips. Keep review files, transcripts, notes, project paths and credentials private. Never infer publishing permission from an editing request.

[MIT](LICENSE) covers this repository’s original work. Bring your own cleared media and licensed tools. [Contributions and tests](CONTRIBUTING.md) are welcome.
