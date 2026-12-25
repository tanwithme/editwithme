"""Verify the comparison on real H.264 and AAC, including two source cadences."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "skills" / "editwithme" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import captions
import media
import moments
import openings
from plan import Plan
from render import render


def ff(*args):
    return subprocess.run([*media.FF, *args], check=True, capture_output=True).stdout


def pixel(path, frame):
    image = ff(
        "-i",
        path,
        "-vf",
        f"select=eq(n\\,{frame}),scale=1:1:flags=area",
        "-vframes",
        "1",
        "-pix_fmt",
        "rgb24",
        "-f",
        "rawvideo",
        "-",
    )
    return tuple(image)


class Openings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory(prefix="editwithme comparison ")
        cls.addClassCleanup(temp.cleanup)
        cls.takes = Path(temp.name)
        for name, video, tone in [
            ("base.mp4", "testsrc2=size=160x128:rate=30000/1001:duration=2", 240),
            ("insert.mov", "color=lime:size=160x128:rate=25:duration=2", 890),
        ]:
            ff(
                "-f",
                "lavfi",
                "-i",
                video,
                "-f",
                "lavfi",
                "-i",
                f"sine=frequency={tone}:duration=2:sample_rate=48000",
                "-c:v",
                "libx264",
                "-threads",
                "2",
                "-c:a",
                "aac",
                "-pix_fmt",
                "yuv420p",
                cls.takes / name,
            )

    def setUp(self):
        temp = tempfile.TemporaryDirectory(
            prefix="Which one? " if os.name == "posix" else "Which one "
        )
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for path in self.takes.iterdir():
            shutil.copyfile(path, self.root / path.name)
        self.data = {
            "size": [160, 128],
            "fps": "30000/1001",
            "shots": [{"file": "base.mp4", "in": 0, "frames": 48}],
            "captions": [{"at": 5, "frames": 23, "text": "Wait."}],
        }
        self.alt = {"file": "insert.mov", "in": 0, "frames": 13}
        self.recipe = {
            "cut": "edit.json",
            "join": 13,
            "openings": [
                {"name": "Wide", "why": "Start in the room."},
                {"name": "Detail", "why": "Hear the room first.", "picture": [self.alt]},
            ],
        }
        self.base = self.root / "edit.json"
        self.spec = self.root / "starts.json"
        self.dest = self.root / "output"

    def write(self):
        self.base.write_text(json.dumps(self.data), encoding="utf-8")
        self.spec.write_text(json.dumps(self.recipe), encoding="utf-8")
        return self.spec

    def test_preflight_has_no_side_effects_and_never_uses_labels_as_paths(self):
        self.recipe["openings"][0]["name"] = "../Outside"
        result = openings.openings(self.write())
        self.assertEqual(result["status"], "plan only")
        self.assertEqual(result["openings"][0]["folder"], "cut-1")
        self.assertFalse(self.dest.exists())

    def test_reject_bad_length_source_sound_and_crop_before_output(self):
        for bad in [
            {"frames": 12},
            {"frames": True},
            {"in": 90},
            {"file": "../base.mp4"},
            {"gain_db": 1},
            {"mute": False},
            {"crop": [0, 0, 162, 100]},
            {"crop": [1, 0, 80, 80]},
            {"crop": [0, 0, 0, 0]},
        ]:
            with self.subTest(bad=bad):
                self.recipe["openings"][1]["picture"] = [{**self.alt, **bad}]
                with self.assertRaises(ValueError):
                    openings.openings(self.write(), self.dest)
                self.assertFalse(self.dest.exists())

    def test_interior_join_and_unique_names(self):
        for join in (0, 48, True, 49):
            self.recipe["join"] = join
            with self.assertRaises(ValueError):
                openings.openings(self.write(), self.dest)
        self.recipe["join"] = 13
        self.recipe["openings"][1]["name"] = "Wide"
        with self.assertRaisesRegex(media.Error, "different name"):
            openings.openings(self.write(), self.dest)

    def test_mixed_rate_pair_and_rejoin_proof_on_files(self):
        self.write()
        log = subprocess.run(
            [
                sys.executable,
                "-B",
                SCRIPTS / "cut.py",
                "openings",
                self.spec,
                "--out",
                self.dest,
                "--side-by-side",
            ],
            text=True,
            capture_output=True,
            check=True,
        )
        result = json.loads(log.stdout)
        self.assertEqual(result["join"], 13)
        self.assertEqual(result["frames"], 48)
        a, b = [self.dest / v["folder"] / "cut.mp4" for v in result["openings"]]
        self.assertGreater(pixel(b, 12)[1], 230)
        self.assertEqual(pixel(a, 13), pixel(b, 13))
        self.assertEqual(pixel(a, 47), pixel(b, 47))
        self.assertTrue(media.compare(a, b, "sound")["match"])
        self.assertFalse(media.compare(a, b, "picture")["match"])
        # The second source has an intentionally different tone. Neither movie may acquire it.
        render(Plan(self.base), self.root / "single")
        self.assertTrue(media.compare(a, self.root / "single/cut.mp4", "sound")["match"])
        self.assertEqual(openings.sound(a), openings.sound(self.dest / "together.mp4"))
        self.assertEqual((a.parent / "cut.srt").read_bytes(), (b.parent / "cut.srt").read_bytes())
        parts = moments.find(b.parent / "timeline.json", "Wait")["matches"][0]["parts"]
        self.assertEqual(
            [(x["file"], x["cut"]["frames"]) for x in parts if x["track"] == "picture"],
            [("insert.mov", [5, 13]), ("base.mp4", [13, 28])],
        )
        self.assertEqual([x["file"] for x in parts if x["track"] == "sync"], ["base.mp4"])
        self.assertEqual(result["openings"][1]["movie_sha256"], media.file_digest(b))
        with self.assertRaises(FileExistsError):
            openings.openings(self.spec, self.dest)

    def test_refuse_identical_opening_under_a_new_name(self):
        self.alt["file"] = "base.mp4"
        with self.assertRaisesRegex(media.Error, "identical pictures"):
            openings.openings(self.write(), self.dest)
        self.assertFalse(list(self.dest.rglob("cut.mp4")))

    def test_a_single_frame_of_drift_after_join_is_detected(self):
        openings.openings(self.write(), self.dest)
        a, b = [self.dest / f"cut-{n}/cut.mp4" for n in (1, 2)]
        changed = self.root / "late.mp4"
        # Hold just the first shared frame on the prior image, keeping length, rate and AAC.
        ff(
            "-i",
            b,
            "-filter_complex",
            "[0:v]split=2[x][y];[x]trim=end_frame=13,tpad=stop_mode=clone:stop=1[p];"
            "[y]trim=start_frame=14,setpts=PTS-STARTPTS[q];[p][q]concat=n=2:v=1:a=0[v]",
            "-map",
            "[v]",
            "-map",
            "0:a:0",
            "-c:a",
            "copy",
            "-c:v",
            "libx264",
            "-qp",
            "0",
            "-threads",
            "2",
            "-r",
            "30000/1001",
            "-pix_fmt",
            "yuv420p",
            changed,
        )
        base = Plan(self.base)
        self.assertEqual(media.verify(changed, base.handoff())["frames"], 48)
        self.assertTrue(media.compare(a, changed, "sound")["match"])
        with self.assertRaisesRegex(media.Error, "join at frame 13"):
            openings.compare_openings([a, changed], base, 13)

    def test_reject_different_audio_under_an_unchanged_picture(self):
        openings.openings(self.write(), self.dest)
        a, b = [self.dest / f"cut-{n}/cut.mp4" for n in (1, 2)]
        changed = self.root / "wrong-audio.mp4"
        ff(
            "-i",
            b,
            "-map",
            "0:v",
            "-map",
            "0:a",
            "-c:v",
            "copy",
            "-af",
            "volume=0.1",
            "-c:a",
            "aac",
            changed,
        )
        with self.assertRaisesRegex(media.Error, "different sound"):
            openings.compare_openings([a, changed], Plan(self.base), 13)

    def test_a_one_frame_opening_and_a_second_alternative(self):
        self.recipe["join"] = self.alt["frames"] = 1
        self.recipe["openings"].append(
            {
                "name": "Crop",
                "why": "Stay close.",
                "picture": [{"file": "base.mp4", "in": 8, "frames": 1, "crop": [20, 0, 100, 80]}],
            }
        )
        with self.assertRaisesRegex(media.Error, "exactly two"):
            openings.openings(self.write(), self.dest, True)
        result = openings.openings(self.spec, self.dest)
        self.assertEqual(len(result["openings"]), 3)
        self.assertEqual(len({x["opening_sha256"] for x in result["openings"]}), 3)
        self.assertFalse((self.dest / "together.mp4").exists())

    def test_burned_cue_straddles_join_and_blocks_sidecar_patch(self):
        fonts = [
            os.getenv("CUT_TEST_FONT"),
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "C:/Windows/Fonts/arial.ttf",
        ]
        font = next((p for p in fonts if p and Path(p).is_file()), None)
        if not font or not media.doctor()["pillow_freetype"]:
            self.skipTest("Pillow with FreeType and a test font are optional")
        shutil.copyfile(font, self.root / "font.ttf")
        self.data["guide"] = {"box": [0.05, 0.05, 0.95, 0.95], "source": "test crop"}
        self.data["caption_style"] = {
            "font": "font.ttf",
            "px": 18,
            "center": [0.5, 0.75],
            "lines": 1,
        }
        openings.openings(self.write(), self.dest)
        b = self.dest / "cut-2/cut.mp4"
        self.assertTrue((b.parent / "captions.srt").is_file())
        self.assertFalse((b.parent / "cut.srt").exists())
        self.assertGreater(pixel(b, 10)[0], pixel(b, 1)[0])
        with self.assertRaisesRegex(media.Error, "Burned"):
            captions.subtitles(Plan(self.base), b, self.root / "new.srt")

    def test_count_alternative_footage_without_its_scratch_track(self):
        path = self.write()
        picture = moments.unused([path], "insert.mov", "picture")["unused_seconds"]
        self.assertAlmostEqual(picture[0][0], 13 * 1001 / 30000)
        self.assertEqual(moments.unused([path], "insert.mov", "sound")["unused_seconds"], [[0, 2]])

    def test_color_tags_and_24fps_remux_survive_actual_handoff(self):
        # A low MP4 timescale used to change on a routine sound replacement.
        src = REPO / "examples/second-call/openings.json"
        openings.openings(src, self.dest, True)
        a = self.dest / "cut-1/cut.mp4"
        b = self.dest / "cut-2/cut.mp4"
        check = self.dest / "together.mp4"
        tags = ("color_range", "color_space", "color_primaries", "color_transfer")
        for path in (a, b, check):
            v = media.streams(media.probe(path), "video")[0]
            self.assertEqual([v.get(field) for field in tags], ["tv", "bt709", "bt709", "bt709"])
        fixed = self.root / "revision.mp4"
        result = media.replace(a, b, "picture", fixed)
        self.assertTrue(result["protected"]["match"])
        self.assertTrue(media.compare(a, fixed, "both")["match"])

    def test_actual_example_inputs_are_self_contained(self):
        recipe = REPO / "examples/second-call/openings.json"
        self.assertEqual(openings.openings(recipe)["frames"], 120)


if __name__ == "__main__":
    unittest.main()
