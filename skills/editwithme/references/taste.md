# How to teach editwithme your taste

You can start with one video. Show your agent a bit you love, a bit you’d change, or a screen recording of you making the edit. A rough cut is fine. The part you put back can tell us as much as the part you cut.

> I like how you hear her laugh before you see why. Try that with the footage from dinner. Leave the music alone.

That’s enough to make a first pass.

## What makes a useful taste rule?

**When** the joke is in someone’s reaction, **stay on their face**. **Why?** We need a second to catch it. **Exception?** If the interruption is the joke, cut straight to it.

Give the note in your own words, right in the chat. Say “just this time” or “remember this for the series.” You can also show what you mean with [a link or a clip](footage.md).

| What you might say | What the editor can try | When to change it |
|---|---|---|
| “I want to feel like I’m at the table.” | Let the room sound carry across cuts. Keep the laugh that starts off camera. | Pull the room down if we lose the words. |
| “Could we get there faster?” | Lose the second explanation. Let the action happen at its real speed. | Keep the explanation if a first-time viewer would miss what changed. |
| “I like the opening of this Reel.” | Find the exact sound, image or question you mean. Try that one idea here. | If it gives away the only surprise, try another opening. |
| “It feels like an ad.” | Find the first second it starts to feel that way. Try losing the line that tells us how to feel. | If it’s the music, keep the line and change the cue. |
| “I don’t believe it closes.” | Stay on the actual hinge until we see and hear it click. | If it never closes on camera, ask for that shot. Never invent the click. |

These are examples. A single note about a single video can stay that way.

## Remember a rule

> For this interview series, stay on the guest when the question makes them smile. The answer’s already started. Unless the next question is the funny part. Remember that here.

Use a correction in the current edit. To carry it forward, wait for the maker to ask. Keep their reason and exception. If you only have a vote, leave it there. When a reason matters, ask about the moment. “Was it the pause or what you saw in it?”

Use the project’s own private notes when they exist. Otherwise the included tool can keep a small, readable file per rule. Run it from the installed skill folder, pointing to the private project the maker chose. Reading a project with no rules creates nothing.

```sh
python3 scripts/cut.py taste /project
```

Only on an explicit request to save a rule, use a fresh short name. Leave out `--unless` when the maker gave no exception.

```sh
python3 scripts/cut.py taste /project --save guest-smile --when "A question makes the guest smile" --do "Stay on the guest" --because "The answer’s already started" --unless "The next question is the funny part"
```

That writes `/project/.editwithme/guest-smile.json`. The maker can read, change or remove it. Show them where you saved it. Keep this folder private. A Git ignore file helps with new files, but it can’t protect an already tracked file or a shared drive.

For the next edit, read only this project’s rules. Look for the situation in the footage, check the exception and try the move. Point to where it worked. If today’s direction differs, follow it. Change an existing rule only when asked. To carry one into a different project, have the maker choose it explicitly. Leave the rest behind.

## Try it on the bird

In the optional [nine-second demo](https://github.com/tanwithme/editwithme/releases/latest/download/second-call.html), pick a cut with sound on. Drag the filmstrip and use **Mark moment** to note one time per cut. Selecting a new moment in the same cut replaces its mark. Open **What changed?** when you’re ready.

- **“A. It sounds like one little tune.”** Keep repeated sounds close when they belong to one phrase.
- **“B. I thought he was done.”** Give us time to think it’s over before he comes back.
- **“Both. A for the loop, B for the joke.”** Keep the two uses separate.
- **“Neither. I want to see the clock face.”** Change the framing. Leave the timing open.

Picking B alone tells us you picked B. We still don’t know why. Write a note or choose **Turn this into a taste rule** to explain when to try it again. Closing that section leaves the rule out. Copy the note to the agent yourself. The player can’t save a preference or send anything.

## Notes for the agent

1. Start with today’s request, then the project’s decisions, approved work and relevant references. When you have no history, make a first pass from the footage. Don’t make anyone take a style quiz.
2. Watch the reference before, during and after the choice. What changed? What did it do? Try an equivalent using the actual material. A still can show framing. It can’t establish timing. A reference grants no rights to its footage, voice, music, fonts or marks.
3. Keep the evidence straight. A correction is a direction. Your reading of it is a guess. A retention graph can tell you where to look. It can’t tell you what the person loves.
4. Treat marked times as positions in the reviewed cut, in minutes and seconds. Use its timeline to locate the source. Play through the moment and read the reason before changing the edit. Leave the other approved layers alone.

## Compare your own cuts

Open the [offline player](../assets/audition.html) from the downloaded skill and select two local videos. Or run this from the skill folder.

```sh
python3 scripts/cut.py audition a.mp4 b.mp4 review.html --a-srt a.srt --b-srt b.srt
```

Omit the subtitle flags if you don’t have captions. Add `--difference "A holds on the listener. B cuts to the speaker."` for a reveal. The generated page contains both clips and their metadata. Keep it private. Notes stay in the browser until you copy or download them. Give your note to the editor with the two cuts. The page never updates a profile.

For a long reference, `python3 scripts/cut.py study reference.mp4` suggests picture changes and quiet spans. Check them in motion. A flash can look like a cut. A pause can be the point.
