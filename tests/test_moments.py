"""Exercise the lookup and revision commands with synthetic private projects."""

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "skills" / "editwithme" / "scripts"
EXAMPLE = REPO / "examples" / "second-call"
sys.path.insert(0, str(SCRIPT))

import captions
import media
import moments
from plan import Plan
from render import render


class Project(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="A small edit ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.source = self.root / "clock.mp4"
        shutil.copyfile(EXAMPLE / self.source.name, self.source)
        self.data = {
            "size": [160, 200],
            "fps": 24,
            "shots": [
                {"file": "clock.mp4", "in": 12, "frames": 24, "beat": "First call"},
                {"file": "clock.mp4", "in": 72, "frames": 24},
            ],
            "captions": [
                {"at": 12, "frames": 12, "text": "No, I’d"},
                {"at": 24, "frames": 12, "text": "rather wait."},
            ],
        }

    def write(self, name="my plan.json", data=None):
        path = self.root / name
        path.write_text(json.dumps(self.data if data is None else data), encoding="utf-8")
        return path

    def cli(self, *args, status=0):
        proc = subprocess.run(
            [sys.executable, "-B", SCRIPT / "cut.py", *args],
            text=True,
            capture_output=True,
            check=False,
        )
        self.assertEqual(proc.returncode, status, proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)
        return json.loads(proc.stdout) if proc.stdout else proc.stderr

    def test_phrase_spans_two_source_passages_and_a_cutaway(self):
        self.data["layers"] = [
            {
                "role": "cutaway",
                "file": "clock.mp4",
                "box": [0, 0, 1, 1],
                "at": 20,
                "frames": 8,
                "in": 48,
            }
        ]
        row = self.cli("find", self.write(), "i'd RATHER")["matches"][0]
        self.assertEqual(row["matched"], ["No, I’d", "rather wait."])
        self.assertEqual(row["cut"]["seconds"], [0.5, 1.5])
        self.assertEqual(
            [x["source"]["frames"] for x in row["parts"] if x["track"] == "sync"],
            [[24, 36], [72, 84]],
        )
        self.assertEqual(
            [x["source"]["frames"] for x in row["parts"] if x["track"] == "cutaway"], [[48, 56]]
        )
        self.assertFalse(self.cli("find", self.write(), "waited", status=1)["matches"])

    def test_saved_map_works_without_the_original(self):
        report = self.write("timeline.json", Plan(self.write()).handoff())
        self.source.rename(self.root / "elsewhere.mp4")
        self.assertIn("unverified", self.cli("find", report, "wait")["basis"])
        self.assertIn("Missing", self.cli("find", self.write(), "wait", status=2))
        self.assertEqual(self.cli("pace", report)["cues"], 2)

    def test_a_long_gap_needs_an_explicit_wider_search(self):
        self.data["captions"][0].update(at=0, frames=4)
        self.data["captions"][1].update(at=36)
        path = self.write()
        self.assertFalse(moments.find(path, "I'd rather")["matches"])
        self.assertTrue(moments.find(path, "I'd rather", max_gap=2)["matches"])
        self.assertIn("maximum gap", self.cli("find", path, "I'd", "--max-gap", "nan", status=2))

    def test_markers_are_private_and_independent(self):
        self.data["markers"] = [
            {"at": 10, "frames": 4, "label": "lid", "kind": "picture"},
            {"at": 14, "frames": 3, "label": "rattles", "kind": "sound"},
        ]
        path = self.write()
        self.assertFalse(moments.find(path, "lid rattles", marker=True)["matches"])
        self.assertFalse(moments.find(path, "rattles")["matches"])
        self.assertEqual(
            self.cli("find", path, "rattles", "--marker")["matches"][0]["kind"], "sound"
        )
        self.assertEqual(
            moments.find(path, "first", marker=True)["matches"][0]["kind"], "shot note"
        )
        self.assertNotIn("lid", Plan(path).srt())
        self.data["markers"][0]["at"] = 48
        with self.assertRaisesRegex(media.Error, "past the end"):
            Plan(self.write())

    def test_no_phantom_voice_and_end_exclusive_bounds(self):
        self.data["shots"][1]["mute"] = True
        self.data["bed"] = {"file": "clock.mp4", "in": 12, "gain_db": -10}
        path = self.write()
        result = self.cli("find", path, "--frame", "24")["matches"][0]
        self.assertEqual([x["track"] for x in result["parts"]], ["picture", "bed"])
        self.assertEqual([x["source"]["frames"] for x in result["parts"]], [[72, 73], [36, 37]])
        self.assertEqual(result["matched"], ["rather wait."])
        self.cli("find", path, "--frame", "48", status=2)

    def test_reading_flags_do_not_retime_or_rewrite(self):
        self.data["captions"][0].update(text="Maybe\nlater.", frames=6)
        path = self.write()
        before = path.read_bytes()
        result = self.cli("pace", path)
        self.assertEqual(result["flagged"], [1])
        self.assertEqual(result["lines"][0]["review"], ["dense", "brief"])
        self.assertEqual(result["lines"][0]["cps"], 48)
        self.assertEqual(self.cli("pace", path, "--seconds", "0.25", "--cps", "48")["flagged"], [])
        self.assertEqual(before, path.read_bytes())
        self.cli("pace", path, "--cps", "0", status=2)

    def test_merge_unused_ranges_by_content_across_rates(self):
        src = self.root / "renamed.mov"
        shutil.copyfile(self.source, src)
        self.data["shots"][1].update(mute=True)
        a = self.write()
        b = self.write(
            "b.json",
            {
                "fps": 30,
                "size": [160, 200],
                "shots": [{"file": "renamed.mov", "in": 30, "frames": 60}],
            },
        )
        self.assertEqual(
            moments.unused([a], "clock.mp4", "sound")["unused_seconds"], [[0, 0.5], [1.5, 5]]
        )
        r = self.cli("unused", a, "clock.mp4", "--also", b, "--track", "either")
        self.assertEqual(r["names"], ["clock.mp4", "renamed.mov"])
        self.assertEqual(r["unused_seconds"], [[0, 0.5], [4, 5]])
        self.assertEqual(
            moments.unused([a, b], "clock.mp4", "sound")["unused_seconds"], [[0, 0.5], [3, 5]]
        )

    def test_overlay_counts_only_as_picture_and_bed_as_sound(self):
        self.data["shots"][0]["mute"] = True
        self.data["shots"][1]["mute"] = True
        self.data["layers"] = [
            {
                "file": "clock.mp4",
                "at": 0,
                "in": 0,
                "frames": 12,
                "role": "cutaway",
                "box": [0, 0, 1, 1],
            }
        ]
        self.data["bed"] = {"file": "clock.mp4", "in": 48, "gain_db": -9}
        path = self.write()
        self.assertEqual(
            moments.unused([path], "clock.mp4", "picture")["unused_seconds"], [[1.5, 3], [4, 5]]
        )
        self.assertEqual(
            moments.unused([path], "clock.mp4", "sound")["unused_seconds"], [[0, 2], [4, 5]]
        )
        self.assertEqual(
            moments.unused([path], "clock.mp4", "either")["unused_seconds"], [[1.5, 2], [4, 5]]
        )

    def test_no_implicit_cross_project_search(self):
        path = self.write()
        subfolder = self.root / "other"
        subfolder.mkdir()
        with self.assertRaisesRegex(media.Error, "one project"):
            moments.unused([path, subfolder / "b.json"], "clock.mp4", "either")
        with self.assertRaisesRegex(media.Error, "inside"):
            moments.unused([path], "../clock.mp4", "either")

    def test_sidecar_revision_preserves_master_and_rejects_stale_map(self):
        base = Plan(self.write())
        destination = self.root / "v1"
        render(base, destination)
        movie = destination / "cut.mp4"
        before = {p.name: media.file_digest(p) for p in destination.iterdir()}
        self.data["captions"][0]["text"] = "No. I’d"
        revised = self.write("revised.json")
        new = self.root / "revision.srt"
        self.cli("subtitles", revised, movie, new)
        self.assertIn("No. I’d", new.read_text(encoding="utf-8"))
        self.assertEqual({p.name: media.file_digest(p) for p in destination.iterdir()}, before)
        with self.assertRaises(FileExistsError):
            captions.subtitles(Plan(revised), movie, new)
        self.data["shots"][0]["in"] = 11
        with self.assertRaisesRegex(media.Error, "shots"):
            captions.subtitles(Plan(self.write()), movie, self.root / "wrong.srt")
        with movie.open("ab") as stream:
            stream.write(b"changed")
        self.assertIn(
            "fingerprint", self.cli("subtitles", revised, movie, self.root / "wrong.srt", status=2)
        )
        self.assertFalse((self.root / "wrong.srt").exists())

    def test_source_search_finds_partial_and_dropped_speech(self):
        source_srt = self.root / "take.srt"
        source_srt.write_text(
            "1\n00:00:01,000 --> 00:00:02,000\nWait, please.\n\n"
            "2\n00:00:02,200 --> 00:00:02,800\nWait.\n",
            encoding="utf-8",
        )
        self.data["shots"][0]["mute"] = True
        path = self.write()
        result = self.cli("find", path, "wait", "--source", "clock.mp4", source_srt)
        self.assertTrue(result["listed"])
        first, second = result["matches"]
        self.assertEqual(len(first["uses"]), 1)
        self.assertEqual(first["uses"][0]["track"], "picture")
        self.assertEqual(first["uses"][0]["cut"]["frames"], [12, 24])
        self.assertTrue(first["uses"][0]["partial"])
        self.assertEqual(second["uses"], [])
        self.assertFalse(
            self.cli("find", path, "wait", "--source", "other.mov", source_srt)["listed"]
        )
        self.cli("find", path, "wait", "--source", "clock.mp4", source_srt, "--marker", status=2)

    def test_incomplete_archived_report_stops_without_a_traceback(self):
        for key in ("layers_pixels", "captions"):
            data = Plan(self.write()).handoff()
            del data[key]
            self.cli("find", self.write("timeline.json", data), "rather", status=2)

    def test_bad_map_is_not_a_match(self):
        data = Plan(self.write()).handoff()
        data["shots"][1]["at"] = 21
        self.cli("find", self.write("timeline.json", data), "rather", status=2)


if __name__ == "__main__":
    unittest.main()
