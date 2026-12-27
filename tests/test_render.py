import json
import tempfile
import unittest
from pathlib import Path

from studio.render import parse, complete, digest


class Jobs(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.manifest = self.root / "project" / "project.json"
        self.manifest.parent.mkdir()
        self.source = self.manifest.parent / "scenes" / "intro.blend"
        self.source.parent.mkdir()
        self.source.write_bytes(b"test fixture")
        self.data = json.loads((Path(__file__).resolve().parents[1] / "examples/project.json").read_text())
        self.args = ["--project", str(self.manifest), "--shot", "intro"]

    def job(self, *args):
        self.manifest.write_text(json.dumps(self.data))
        return parse([*self.args, *args])

    def test_manifest(self):
        self.assertEqual(self.job()[1], self.source.resolve())
        self.assertEqual(self.job()[3:], (1, 72))

    def test_subset(self):
        self.assertEqual(self.job("--range", "9", "22")[3:], (9, 22))

    def test_outside(self):
        (self.root / "external.blend").touch()
        self.data["shots"]["intro"]["scene"] = "../external.blend"
        with self.assertRaises(ValueError):
            self.job()

    def test_reversed(self):
        with self.assertRaises(ValueError):
            self.job("--range", "9", "1")

    def test_range(self):
        with self.assertRaises(ValueError):
            self.job("--range", "1", "73")

    def test_zero_samples(self):
        with self.assertRaises(ValueError):
            self.job("--samples", "0")

    def test_bad_size(self):
        self.data["shots"]["intro"]["width"] = True
        with self.assertRaises(ValueError):
            self.job()

    def test_resume(self):
        file = self.root / "frame.png"
        file.write_bytes(b"sample")
        self.assertFalse(complete(file, 7, "demo"))
        receipt = file.with_suffix(".png.json")
        receipt.write_text("broken")
        self.assertFalse(complete(file, 7, "demo"))
        receipt.write_text(json.dumps({"frame": 7, "recipe": "demo", "sha256": digest(file)}))
        self.assertTrue(complete(file, 7, "demo"))
        self.assertFalse(complete(file, 8, "demo"))
        self.assertFalse(complete(file, 7, "new"))
        file.write_bytes(b"changed")
        self.assertFalse(complete(file, 7, "demo"))

    def test_windows_device(self):
        self.args[-1] = "com1"
        with self.assertRaises(ValueError):
            self.job()

    def test_shot_name(self):
        self.args[-1] = "../../x"
        with self.assertRaises(ValueError):
            self.job()
