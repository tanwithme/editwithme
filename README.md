# editwithme

An open-source video editing skill for Codex and Claude Code, by **tanwithme studio**.

Give it your footage. Paste an Instagram, TikTok or YouTube link and tell it which part you like. Or skip the reference and say what you want to make. It can cut a Reel, a vlog, an interview, a film or a whole campaign.

**[Download editwithme](https://github.com/tanwithme/editwithme/releases/latest/download/editwithme.zip)** · [Install with a terminal](INSTALL.md#with-a-terminal) · [Read the skill](skills/editwithme/SKILL.md)

## Make your first edit

Unzip the download. Move the `editwithme` folder into your project, then start a new session.

| Agent | Where it goes | Type |
|---|---|---|
| [Codex](https://developers.openai.com/codex/skills/) | `.agents/skills/editwithme/` | `$editwithme` |
| [Claude Code](https://code.claude.com/docs/en/skills) | `.claude/skills/editwithme/` | `/editwithme` |

Attach your videos if your agent accepts them, or point it to a folder on your computer. Try this.

> Make a 30-second Reel from my dinner clips. I want my friends to feel like they were there. I love how you hear the laugh before you see what happened in this TikTok [paste link]. Try that here. Keep the sound of the room. Send me the MP4.

Your agent picks the shots, cuts the footage, mixes sound and checks the export. You get a video you can watch and a plan you can revise. Local rendering needs Python 3.10+ and FFmpeg 7+ with ffprobe, libx264 and AAC. [Setup and other editors](INSTALL.md)

Links depend on what your agent can play. If a post won’t open, an excerpt or a description works too. [How references work](skills/editwithme/references/footage.md)

## What I mean by taste

I screen record myself editing so I can show AI where I cut. The harder part to explain is *why*.

Say I ask you to make a video shorter. You take out the second where my friend looks at me before she answers.

“Wait, can you put that back? That was the whole joke.”

I still want it shorter. Take the second out of my question. Keep the look.

**My taste rules**

1. **Start with a person.** Who’s watching? What do you want them to feel?
2. **Borrow one thing.** You can love the opening and hate the music.
3. **Try the opposite.** If everyone shows the finished product first, what happens if we hear the first attempt fall apart?
4. **Keep it honest.** Leave the “I think” in if taking it out makes someone sound sure.
5. **Learn the reason.** Keep the look when it carries the joke. If the interruption is funnier, cut to that.

[Teach it yours.](skills/editwithme/references/taste.md) Give feedback in your own words. It applies to this edit. Ask it to remember a rule for the project if you want it to come up again.

## One second makes a difference

[Hear both cuts in nine seconds](https://github.com/tanwithme/editwithme/releases/latest/download/second-call.html). Open the downloaded HTML in a browser with sound. Mark the moment that made you pick one.

[![The optional offline player compares two edits of a cuckoo clock.](examples/second-call/screening-room.png)](https://github.com/tanwithme/editwithme/releases/latest/download/second-call.html)

[Openings and audience research](skills/editwithme/references/attention.md) · [Longer films](skills/editwithme/references/story.md) · [Campaigns](skills/editwithme/references/campaigns.md) · [Platform guides](skills/editwithme/references/placements.md)

Keep your footage, notes and review files private. The renderer runs locally. Your agent and any outside tools have their own data policies.

[MIT license](LICENSE) · [Type in the player](CONTRIBUTING.md#player-fonts) · [Contribute](CONTRIBUTING.md)
