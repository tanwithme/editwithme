"""Run with python3 -B -m unittest discover -s tests -v. No private inputs."""

import copy
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[1]
SKILL = REPO / "skills" / "editwithme"
SCRIPTS = SKILL / "scripts"
sys.path.insert(0, str(SCRIPTS))

import captions
import cut
import media
import plan
import render
import study

SOURCE = REPO / "examples" / "second-call"
BASE = {"size": [160, 120], "fps": 24, "shots": [{"file": "colors.mp4", "in": 6, "frames": 24}]}
GUIDE = {"box": [0.1, 0.1, 0.9, 0.9], "source": "unit test"}


def run(*args):
    return subprocess.run([str(x) for x in args], check=True, capture_output=True).stdout


def ff(*args):
    return run(*media.FF, *args)


def frame_rgb(path, index):
    frame = ff(
        "-i",
        path,
        "-vf",
        f"select=eq(n\\,{index}),scale=1:1:flags=area",
        "-vframes",
        "1",
        "-pix_fmt",
        "rgb24",
        "-f",
        "rawvideo",
        "-",
    )
    return tuple(frame)


def dominant(rgb, channel):
    return rgb[channel] > 150 and all(v < 100 for i, v in enumerate(rgb) if i != channel)


class Files(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(prefix="editwithme ")
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)

    def write(self, data, name="edit.json"):
        p = self.root / name
        p.write_text(json.dumps(data), encoding="utf-8")
        return p


class Distribution(Files):
    def test_installed_skill(self):
        package = self.root / ".agents" / "skills" / "editwithme"
        shutil.copytree(SKILL, package)
        content = (package / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("\nname: editwithme\n", content)
        agent = (package / "agents" / "openai.yaml").read_text(encoding="utf-8")
        self.assertIn("$editwithme", agent)
        for reference in re.findall(r"\]\((references/[^)]+)\)", content):
            name, _, anchor = reference.partition("#")
            path = package / name
            self.assertTrue(path.is_file(), reference)
            if anchor:
                headings = re.findall(r"^#+ (.+)$", path.read_text(encoding="utf-8"), re.MULTILINE)
                self.assertIn(anchor, [h.lower().replace(" ", "-") for h in headings])
        for name in ("clock.mp4", "a.json"):
            shutil.copyfile(SOURCE / name, self.root / name)
        plan_data = run(
            sys.executable, "-B", package / "scripts/cut.py", "check", self.root / "a.json"
        )
        self.assertEqual(json.loads(plan_data)["frames"], 96)

    @unittest.skipUnless(shutil.which("node"), "Node is optional for the player note test")
    def test_taste_rule_is_opt_in(self):
        page = (SKILL / "assets/audition.html").read_text(encoding="utf-8")
        # Exercise the player’s own note formatter with text fields in place of a browser.
        start = page.index("function note()")
        stamps = page[page.index("function timecode(") : page.index("function playable(")]
        end = page.index('\n$("save").onclick', start)
        before = """
        const state={why:{value:"It felt like a reply."},again:{value:""},exception:{value:""},
          taste:{open:false},difference:{open:false},change:{textContent:"Unopened reveal"}};
        const marks={a:0.84,b:61.09}, ids=["a","b"];
        const $=id=>state[id];
        let choice="B";
        """
        after = """
        const first=note();
        state.again.value="Wait for the second call.";
        state.exception.value="Unless both notes are one tune.";
        if (note().includes("second call")) throw Error("closed rule leaked");
        state.taste.open=true;
        const next=note();
        choice="Neither";
        state.why.value="Change the framing.";
        state.again.value=state.exception.value="";
        console.log(JSON.stringify([first,next,note()]));
        """
        first, next_note, neither = json.loads(
            run("node", "-e", before + stamps + page[start:end] + after)
        )
        self.assertIn("this edit only", first)
        self.assertNotIn("Unopened reveal", first)
        self.assertIn("Cut A · 0:00.84", first)
        self.assertIn("Cut B · 1:01.09", first)
        self.assertNotIn("Taste rule", first)
        self.assertIn("this project only", next_note)
        self.assertIn("It felt like a reply.", next_note)
        self.assertIn("Wait for the second call.", next_note)
        self.assertIn("Unless both notes are one tune.", next_note)
        self.assertIn("Neither", neither)
        self.assertIn("Change the framing.", neither)
        self.assertNotIn("Taste rule", neither)


class Dependencies(unittest.TestCase):
    def test_versions(self):
        for banner, status in [
            ("ffmpeg version 7.0.2-static", "supported"),
            ("ffprobe version n8.1", "supported"),
            ("ffmpeg version 6.1.3-ubuntu", "too old"),
            ("ffprobe version N-115998-gabcdef", "unknown"),
            ("ffmpeg version 2025-05-14-git", "unknown"),
            ("", "unknown"),
        ]:
            self.assertEqual(media.version_status(banner), status)

    def test_doctor_requires_both_releases(self):
        for ff, fp, expected in [
            ("7.0", "7.0", True),
            ("6.1", "8.0", False),
            ("8.1", "git-nightly", False),
        ]:

            def command(args, ff=ff, fp=fp):
                if args[-1] == "-version":
                    return f"{args[0]} version {ff if args[0] == 'ffmpeg' else fp}"
                return (
                    " libx264 aac scale crop pad fps concat overlay aresample amix drawbox "
                    "setpts settb setsar format trim aformat atrim asetpts apad anullsrc volume "
                    "metadata silencedetect select "
                )

            with (
                patch.object(media.shutil, "which", return_value="available"),
                patch.object(media, "command", side_effect=command),
            ):
                self.assertIs(media.doctor()["core"], expected)
        with patch.object(media.shutil, "which", return_value=None):
            self.assertEqual(media.doctor()["ffprobe_status"], "missing")
            self.assertFalse(media.doctor()["core"])


class Rules(Files):
    def setUp(self):
        super().setUp()
        self.data = copy.deepcopy(BASE)
        self.data["shots"][0]["file"] = "clock.mp4"
        shutil.copyfile(SOURCE / "clock.mp4", self.root / "clock.mp4")

    def failplan(self, data, needle):
        with self.assertRaisesRegex(media.Error, needle):
            plan.Plan(self.write(data))

    def test_no_implicit_global_profile(self):
        a = plan.Plan(self.write(self.data))
        self.write({"font": "unused.ttf", "fps": 30}, "preferences.json")
        b = plan.Plan(self.write(self.data))
        self.assertEqual(a.handoff(), b.handoff())
        self.assertNotIn(str(self.root), json.dumps(b.handoff()))

    def test_typo_and_numeric_contracts(self):
        for value in [-3, True, 0, 1.1, "12"]:
            self.data["shots"][0]["frames"] = value
            self.failplan(self.data, "frames")
        self.failplan({**BASE, "title": "extra"}, "unknown field")
        self.failplan({**BASE, "fps": 29.97}, "fps")
        self.failplan({**BASE, "size": [121, 120]}, "even")
        self.failplan({**BASE, "fps": float("nan")}, "finite")
        self.failplan({**BASE, "shots": []}, "shot")

    def test_duplicate_keys(self):
        file = self.root / "bad.json"
        file.write_text('{"fps":24,"fps":25}', encoding="utf-8")
        with self.assertRaisesRegex(media.Error, "Repeated"):
            plan.Plan(file)

    def test_no_remote_or_outside_media(self):
        for file in [
            "https://example.invalid/video.mp4",
            "../clip.mp4",
            "/tmp/untrusted.mp4",
            "broken\nname.mp4",
            "file:example.mp4",
            "concat:clip.mp4",
            "manifest.m3u8",
        ]:
            self.data["shots"][0]["file"] = file
            self.failplan(self.data, "inside|relative|unsupported")

    def test_symlink_escape(self):
        sub = self.root / "project"
        sub.mkdir()
        try:
            (sub / "clock.mp4").symlink_to(self.root / "clock.mp4")
        except OSError:
            self.skipTest("No symlink permission")
        with self.assertRaisesRegex(media.Error, "outside"):
            plan.Plan(self.write(self.data, "project/p.json"))

    def test_guide_and_time(self):
        layer = {"file": "clock.mp4", "at": 0, "frames": 12, "box": [0.1, 0.2, 0.4, 0.6]}
        data = {**self.data, "layers": [layer]}
        self.failplan(data, "guide")
        data["guide"] = GUIDE
        data["protect"] = [{"at": 11, "frames": 2, "label": "hand", "box": [0.3, 0.5, 0.5, 0.7]}]
        self.failplan(data, "hand")
        data["protect"][0]["at"] = 12
        self.assertEqual(len(plan.Plan(self.write(data)).art), 1)
        layer["box"] = [0.02, 0.1, 0.4, 0.6]
        self.failplan(data, "guide")
        layer["at"] = 19
        self.failplan(data, "end of the cut")

    def test_invalid_source_and_caption_overlaps(self):
        data = copy.deepcopy(self.data)
        data["shots"][0]["in"] = 110
        self.failplan(data, "exceeds")
        cue = {"at": 2, "frames": 11, "text": "Two."}
        self.failplan({**self.data, "captions": [cue, cue]}, "overlaps")
        self.failplan({**self.data, "captions": [{**cue, "text": "\n\n"}]}, "subtitle")

    def test_sidecar_uses_output_time(self):
        self.data["captions"] = [{"at": 3, "frames": 15, "text": "It's here.\n[Click]"}]
        p = plan.Plan(self.write(self.data))
        self.assertEqual(p.srt(), "1\n00:00:00,125 --> 00:00:00,750\nIt's here.\n[Click]\n\n")

    def test_import_retains_contiguous_split_and_repetition(self):
        self.data["shots"] = [
            {"file": "clock.mp4", "in": 12, "frames": 12},
            {"file": "clock.mp4", "in": 24, "frames": 12},
            {"file": "clock.mp4", "in": 12, "frames": 24},
        ]
        p = plan.Plan(self.write(self.data))
        srt = self.root / "source.srt"
        srt.write_text(
            "1\n00:00:00,750 --> 00:00:01,250\nOnly with the base removed.\n\n2\n00:00:02,000 --> 00:00:02,500\nUnused.\n",
            encoding="utf-8",
        )
        output = self.root / "timed.json"
        captions.import_srt(p, output, None, [("clock.mp4", srt)])
        revised = plan.Plan(output)
        self.assertEqual([item["at"] for item in revised.captions], [6, 30])
        self.assertTrue(
            all(item["text"] == "Only with the base removed." for item in revised.captions)
        )
        self.assertEqual(p.captions, [])

    def test_partial_caption_stops_before_write(self):
        p = plan.Plan(self.write(self.data))
        srt = self.root / "source.srt"
        srt.write_text("1\n00:00:00,000 --> 00:00:00,750\nDo not remove 'not'.\n", encoding="utf-8")
        output = self.root / "timed.json"
        with self.assertRaisesRegex(media.Error, "crosses a cut"):
            captions.import_srt(p, output, None, [("clock.mp4", srt)])
        self.assertFalse(output.exists())
        captions.import_srt(p, output, srt, None)
        self.assertEqual(plan.Plan(output).captions[0]["at"], 0)

    def test_protected_subject_outside_guide_warns(self):
        self.data["guide"] = GUIDE
        self.data["protect"] = [
            {"at": 0, "frames": 15, "box": [0.2, 0.4, 0.5, 0.95], "label": "dial"}
        ]
        p = plan.Plan(self.write(self.data))
        self.assertTrue(any("dial" in w for w in p.warnings))

    def test_required_condition_and_audible_source(self):
        self.write(self.data)
        lock = {
            "file": "clock.mp4",
            "in": 8,
            "frames": 22,
            "fps": 24,
            "reason": "full quote",
            "sound": True,
        }
        manifest = {
            "versions": [{"name": "one", "cut": "edit.json", "size": [160, 120], "frames": 24}],
            "must_keep": [lock],
        }
        target = self.root / "output"
        self.assertIn("one", cut.campaign(self.write(manifest, "versions.json")))
        for field, value in [("mute", True), ("gain_db", -50), ("in", 0)]:
            data = copy.deepcopy(self.data)
            data["shots"][0][field] = value
            self.write(data)
            with self.assertRaisesRegex(media.Error, "full quote"):
                cut.campaign(self.root / "versions.json", target)
            self.assertFalse(target.exists())

    def test_whole_campaign_validates_before_render(self):
        self.write(self.data)
        item = {"name": "first", "cut": "edit.json", "size": [160, 120], "frames": 24}
        data = {"versions": [item, {**item, "name": "second", "frames": 13}]}
        with self.assertRaisesRegex(media.Error, "second"):
            cut.campaign(self.write(data, "versions.json"), self.root / "delivery")
        self.assertFalse((self.root / "delivery").exists())

    def test_no_overwrite(self):
        p = plan.Plan(self.write(self.data))
        before = (self.root / "clock.mp4").read_bytes()
        with self.assertRaises(media.Error):
            render.render(p, self.root)
        self.assertEqual(before, (self.root / "clock.mp4").read_bytes())

    def test_demo_plans(self):
        plans = cut.campaign(SOURCE / "campaign.json")
        self.assertEqual(plans["vertical"]["frames"], 96)
        self.assertEqual(plans["feed"]["frames"], 120)
        self.assertEqual(plans["vertical"]["shots"][1]["at"], 48)

    def test_real_burn_and_rejected_overflow(self):
        try:
            from PIL import ImageFont
        except ImportError:
            self.skipTest("Pillow is optional")
        options = [
            os.getenv("CUT_TEST_FONT"),
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "C:/Windows/Fonts/arial.ttf",
        ]
        available = next((p for p in options if p and Path(p).is_file()), None)
        if not available or not hasattr(ImageFont.core, "getfont"):
            self.skipTest("Set CUT_TEST_FONT to a local TrueType font")
        shutil.copyfile(available, self.root / "face.ttf")
        d = {
            **self.data,
            "guide": GUIDE,
            "captions": [{"at": 0, "frames": 12, "text": "Click"}],
            "caption_style": {"font": "face.ttf", "px": 17, "center": [0.5, 0.5], "stroke": 2},
        }
        p = plan.Plan(self.write(d))
        self.assertTrue(plan.contains(p.guide, p.art[0]["box"]))
        render.render(p, self.root / "type", True)
        self.assertTrue((self.root / "type" / "captions.srt").is_file())
        self.assertFalse((self.root / "type" / "cut.srt").exists())
        d["caption_style"]["center"] = [0.1, 0.5]
        self.failplan(d, "guide")
        d["captions"][0]["text"] = "Far too long for this space"
        self.failplan(d, "canvas|guide")


class Movie(Files):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="cut-fixtures-")
        cls.fixtures = Path(cls.tmp.name)
        ff(
            "-f",
            "lavfi",
            "-i",
            "color=red:s=160x120:r=24:d=1",
            "-f",
            "lavfi",
            "-i",
            "color=blue:s=160x120:r=24:d=1",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=440:duration=2:sample_rate=48000",
            "-filter_complex",
            "[0:v][1:v]concat=n=2:v=1:a=0[out]",
            "-map",
            "[out]",
            "-map",
            "2:a",
            "-c:v",
            "libx264",
            "-threads",
            "2",
            "-c:a",
            "aac",
            "-pix_fmt",
            "yuv420p",
            cls.fixtures / "colors.mp4",
        )
        ff("-f", "lavfi", "-i", "color=lime:s=160x120", "-frames:v", "1", cls.fixtures / "leaf.png")

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def setUp(self):
        super().setUp()
        for file in self.fixtures.iterdir():
            shutil.copyfile(file, self.root / file.name)

    def build(self, d, name="out", guides=False):
        p = plan.Plan(self.write(d, name + ".json"))
        report = render.render(p, self.root / name, guides)
        self.assertTrue(report["decoded"])
        return self.root / name / "cut.mp4"

    def test_trims_order_and_join(self):
        path = self.build(
            {
                **BASE,
                "shots": [
                    dict(file="colors.mp4", **{"in": 26}, frames=8),
                    dict(file="colors.mp4", **{"in": 5}, frames=12),
                ],
            }
        )
        for n, chan in [(0, 2), (7, 2), (8, 0), (19, 0)]:
            self.assertTrue(dominant(frame_rgb(path, n), chan), n)
        self.assertEqual(media.verify(path)["frames"], 20)

    def test_single_frame_and_fractional_cadence(self):
        d = {
            **BASE,
            "fps": "30000/1001",
            "shots": [
                {"file": "colors.mp4", "in": 0, "frames": 1},
                {"file": "colors.mp4", "in": 33, "frames": 19},
                {"file": "colors.mp4", "in": 4, "frames": 12},
            ],
        }
        p = self.build(d)
        self.assertEqual(media.verify(p)["fps"], "30000/1001")
        self.assertTrue(dominant(frame_rgb(p, 0), 0))
        self.assertTrue(dominant(frame_rgb(p, 1), 2))

    def test_still_layer_and_cutaway_boundaries(self):
        d = {
            **BASE,
            "layers": [
                {"file": "leaf.png", "at": 4, "frames": 6, "box": [0, 0, 1, 1], "role": "cutaway"}
            ],
        }
        p = self.build(d)
        for n, channel in [(3, 0), (4, 1), (9, 1), (10, 0)]:
            self.assertTrue(dominant(frame_rgb(p, n), channel), n)

    def test_still_shot_silence_and_mix(self):
        d = {**BASE, "shots": [{"file": "leaf.png", "in": 0, "frames": 16}]}
        p = self.build(d)
        mix = self.build({**d, "bed": {"file": "colors.mp4", "in": 4, "gain_db": -6}}, "mix")
        for path, audible in [(p, False), (mix, True)]:
            raw = ff("-i", path, "-vn", "-f", "s16le", "-ac", "1", "-")
            self.assertEqual(any(raw), audible)

    def test_incomplete_audio_cannot_meet_a_campaign_lock(self):
        data = {
            "versions": [{"name": "case", "cut": "edit.json", "size": [160, 120], "frames": 48}],
            "must_keep": [
                {
                    "file": "short.mp4",
                    "in": 30,
                    "frames": 12,
                    "fps": 24,
                    "reason": "Second answer",
                    "sound": True,
                }
            ],
        }
        ff(
            "-i",
            self.root / "colors.mp4",
            "-f",
            "lavfi",
            "-i",
            "sine=duration=0.5",
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            self.root / "short.mp4",
        )
        p = plan.Plan(self.write({**BASE, "shots": [{"file": "short.mp4", "in": 0, "frames": 48}]}))
        self.assertTrue(any("padding" in w for w in p.warnings))
        with self.assertRaisesRegex(media.Error, "cannot verify source audio"):
            cut.campaign(self.write(data, "versions.json"), self.root / "delivery")
        self.assertFalse((self.root / "delivery").exists())

    def test_delayed_or_unknown_audio_is_not_verified(self):
        src = {
            "info": {"format": {"start_time": "0"}},
            "video": [{"start_time": "0"}],
            "audio": [{"start_time": "0.25", "duration": "2"}],
        }
        from fractions import Fraction

        rate = Fraction(24)
        self.assertFalse(media.covers_audio(src, 0, 10, rate))
        self.assertTrue(media.covers_audio(src, 7, 10, rate))
        del src["audio"][0]["duration"]
        self.assertFalse(media.covers_audio(src, 7, 10, rate))

    def test_no_audio_input(self):
        silent = self.root / "no-sound.mp4"
        ff("-i", self.root / "colors.mp4", "-an", "-c:v", "copy", silent)
        result = self.build({**BASE, "shots": [{"file": "no-sound.mp4", "in": 0, "frames": 12}]})
        self.assertEqual(media.verify(result)["audio_tracks"], 1)
        self.assertIsNone(study.study(silent)["quiet_intervals_s"])

    def test_protected_tracks_and_replacement(self):
        old = self.build({**BASE, "guide": GUIDE}, "old", True)
        guide = old.with_name("guides-review-only.mp4")
        self.assertTrue(media.compare(old, guide, "sound")["match"])
        self.assertFalse(media.compare(old, guide, "picture")["match"])
        self.assertTrue(media.compare(old, old, "both")["match"])
        muted = self.build({**BASE, "shots": [{**BASE["shots"][0], "mute": True}]}, "muted")
        audio_change = self.root / "new-audio.mp4"
        pic_change = self.root / "new-picture.mp4"
        for replacement, keep, out in [
            (muted, "picture", audio_change),
            (guide, "sound", pic_change),
        ]:
            result = media.replace(old, replacement, keep, out)
            self.assertTrue(result["protected"]["match"])
        self.assertFalse(media.compare(old, audio_change, "sound")["match"])
        self.assertFalse(media.compare(old, pic_change, "picture")["match"])
        with self.assertRaises(media.Error):
            media.replace(old, self.root / "colors.mp4", "picture", self.root / "wrong.mp4")

    def test_study_finds_transition(self):
        result = study.study(self.root / "colors.mp4", 0.15)
        self.assertTrue(any(abs(t - 1) < 0.05 for t in result["change_candidates_s"]))
        self.assertEqual(result["quiet_intervals_s"], [])

    def test_caption_and_offline_player(self):
        path = self.build({**BASE, "captions": [{"at": 2, "frames": 13, "text": "[Click]"}]})
        output = self.root / "review.html"
        cut.audition(path, path, output, "<strong>One beat</strong>", path.with_name("cut.srt"))
        page = output.read_text(encoding="utf-8")
        self.assertEqual(page.count("data:video/mp4;base64,"), 2)
        self.assertIn("data:text/vtt;base64,", page)
        self.assertNotIn("<strong>One beat", page)
        self.assertNotIn(str(self.root), page)
        self.assertFalse(re.search(r"(?:src|href)=[\"']https?://", page))
        with self.assertRaises(FileExistsError):
            cut.audition(path, path, output)

    def test_hdr_guard(self):
        ff(
            "-i",
            self.root / "colors.mp4",
            "-c",
            "copy",
            "-bsf:v",
            "h264_metadata=colour_primaries=9:transfer_characteristics=16:matrix_coefficients=9",
            self.root / "hdr.mp4",
        )
        self.assertEqual(
            media.describe(self.root / "hdr.mp4")["streams"][0]["color_transfer"], "smpte2084"
        )
        with self.assertRaisesRegex(media.Error, "color-managed"):
            plan.Plan(self.write({**BASE, "shots": [{"file": "hdr.mp4", "in": 0, "frames": 10}]}))


if __name__ == "__main__":
    unittest.main()
