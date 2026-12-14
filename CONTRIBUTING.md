# Contributing

Bring one editorial problem and a way to reproduce it. A small example that shows how a bad cut changes the meaning is particularly useful.

## Keep the example safe to share

Use original, synthetic or explicitly redistributable material. Public issues, logs, patches and pull requests can reveal filenames, comments, transcripts, faces and credentials. Never attach private projects, native archives, tokens, client feedback or unreviewed generated HTML. Use a minimal fictional case. For a security concern, use a private GitHub security report if available and keep sensitive details out of public issues.

## Run the checks

From the repository root, with Python 3.10+, FFmpeg 7+ and ffprobe on the path, run

```sh
python3 skills/cut-with-me/scripts/cut.py doctor
python3 -B -m unittest discover -s tests -v
python3 examples/demo.py ../test-screening
```

The tests make temporary fixtures. The optional painted-caption test needs Pillow with FreeType and a local TrueType font. Set `CUT_TEST_FONT` if the standard candidates aren’t available. Optional integrations have their own [setup and limits](skills/cut-with-me/references/editors.md).

If you change an adapter, test an actual output. If you change editorial guidance, try it on a contrasting brief. A useful pair is a fast Reel and a quiet gallery loop made from the same shot. A change that helps one should leave the other possible. For a narrow repair, verify the protected track and inspect the change itself.

Keep the skill folder self-contained. Document dependencies, evidence and anything the tool cannot prove. Use the repository’s MIT license for original contributions. Do not add analytics, global taste profiles or hidden uploads.
