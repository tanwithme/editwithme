"""Build two cuts and a portable review page in a new private directory."""

import argparse
import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
cli = here.parent / "skills" / "cut-with-me" / "scripts" / "cut.py"
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("folder", type=Path)
folder = parser.parse_args().folder.resolve()
if folder.exists():
    sys.exit("Please choose a new output directory.")


def call(*args):
    subprocess.run([sys.executable, str(cli), *map(str, args)], check=True)


folder.mkdir(parents=True, mode=0o700)
try:
    for name in ("a", "b"):
        call("render", here / "second-call" / f"{name}.json", folder / name)
    call(
        "audition",
        folder / "a/cut.mp4",
        folder / "b/cut.mp4",
        folder / "second-call.html",
        "--a-srt",
        folder / "a/cut.srt",
        "--b-srt",
        folder / "b/cut.srt",
        "--difference",
        "A skips one swing of the pendulum. B leaves one more second between the two calls. Both keep the same notes and the same ending.",
    )
except subprocess.CalledProcessError as error:
    sys.exit(error.returncode)
print("Open", folder / "second-call.html")
