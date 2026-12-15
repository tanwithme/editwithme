import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / "skills/editwithme/scripts"
sys.path.insert(0, str(SCRIPTS))

import inputs


class References(unittest.TestCase):
    def test_shared_links_leave_playback_to_the_agent(self):
        for source, platform, cue in [
            ("https://www.instagram.com/reel/example/?igsh=private", "Instagram", None),
            ("https://instagram.com/p/example/", "Instagram", None),
            ("https://www.tiktok.com/@maker/video/123", "TikTok", None),
            ("https://vm.tiktok.com/example/", "TikTok", None),
            ("https://vt.tiktok.com/example/", "TikTok", None),
            ("https://youtu.be/example?t=1m24s", "YouTube", 84),
            ("https://www.youtube.com/watch?v=example&t=72", "YouTube", 72),
            ("https://youtube.com/shorts/example", "YouTube", None),
            ("https://m.youtube.com/watch?v=example#t=1h2m4s", "YouTube", 3724),
        ]:
            with self.subTest(platform=platform), patch("media.describe") as inspect:
                data = inputs.reference(source)
                inspect.assert_not_called()
                self.assertEqual(data["platform"], platform)
                self.assertEqual(data["start_seconds"], cue)
                self.assertIn("Unwatched", data["review"])
                self.assertNotIn(source, str(data))
                self.assertNotIn("igsh", str(data))

    def test_reference_by_stdin(self):
        output = subprocess.run(
            [sys.executable, "-B", SCRIPTS / "cut.py", "reference", "-"],
            check=True,
            input="https://www.youtube.com/watch?v=example&t=30s\n",
            capture_output=True,
            text=True,
        )
        self.assertEqual(json.loads(output.stdout)["start_seconds"], 30)
        self.assertNotIn("example", output.stdout)

    def test_only_normal_share_links(self):
        for source in [
            "https://youtube.com.example.invalid/watch?v=x",
            "https://person:@instagram.com/reel/example/",
            "https://www.tiktok.com:4438/video/123",
            "file:///private/movie.mov",
            "data:video/mp4,AAA",
            "https://instagram.com/\ntext",
        ]:
            with self.assertRaises(ValueError):
                inputs.reference(source)

    def test_upload_in_private_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            video = Path(directory) / "My own cut.mp4"
            shutil.copyfile(REPO / "examples/second-call/clock.mp4", video)
            data = inputs.reference(str(video))
            self.assertEqual(data["kind"], "local video")
            self.assertEqual(data["media"]["file"], video.name)
            self.assertEqual(
                [s["codec_type"] for s in data["media"]["streams"]], ["video", "audio"]
            )
            self.assertNotIn(directory, str(data))
            self.assertIn("Metadata only", data["review"])


class Taste(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.project = Path(temp.name)
        self.rule = {
            "save": "guest-smile",
            "when": "The guest smiles.",
            "action": "Stay with her.",
            "because": "She’s already answering.",
            "unless": "We miss an interruption.",
        }

    def test_read_only_by_default(self):
        self.assertEqual(inputs.taste(self.project), {"rules": {}})
        self.assertFalse((self.project / ".editwithme").exists())
        with self.assertRaises(ValueError):
            inputs.taste(self.project, action="Faster.")
        self.assertEqual(list(self.project.iterdir()), [])

    def test_private_scoped_rule_round_trip(self):
        inputs.taste(self.project, **self.rule)
        local = self.project / ".editwithme/guest-smile.json"
        if os.name == "posix":
            self.assertEqual(local.stat().st_mode & 0o077, 0)
        self.assertEqual((local.parent / ".gitignore").read_text().strip(), "*")
        saved = inputs.taste(self.project)["rules"]["guest-smile"]
        self.assertEqual(
            saved,
            {
                "when": self.rule["when"],
                "do": self.rule["action"],
                "because": self.rule["because"],
                "unless": self.rule["unless"],
            },
        )
        other = self.project / "second-project"
        other.mkdir()
        self.assertEqual(inputs.taste(other), {"rules": {}})
        with self.assertRaises(FileExistsError):
            inputs.taste(self.project, **{**self.rule, "action": "Override it."})
        self.assertEqual(json.loads(local.read_text(encoding="utf-8")), saved)

    def test_missing_reason_and_invalid_name_create_nothing(self):
        for bad in [{"save": "../elsewhere"}, {"because": ""}, {"when": " "}, {"action": None}]:
            with self.assertRaises(ValueError):
                inputs.taste(self.project, **{**self.rule, **bad})
        self.assertEqual(list(self.project.iterdir()), [])

    def test_no_unstated_exception(self):
        inputs.taste(self.project, **{**self.rule, "unless": None})
        self.assertNotIn("unless", inputs.taste(self.project)["rules"]["guest-smile"])

    @unittest.skipUnless(os.name == "posix", "symlink fixture")
    def test_no_linked_taste_folder(self):
        (self.project / ".editwithme").symlink_to(self.project, target_is_directory=True)
        with self.assertRaises(ValueError):
            inputs.taste(self.project, **self.rule)
        with self.assertRaises(ValueError):
            inputs.taste(self.project)


if __name__ == "__main__":
    unittest.main()
