"""Independent synthetic checks for image-only cutouts and current grid limits."""
import copy
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills/matric-decks"
spec = importlib.util.spec_from_file_location("transparency_deck_tool", SKILL / "scripts/deck_tool.py")
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)


class TransparencyTests(unittest.TestCase):
    def setUp(self):
        self.deck, self.files = tool.load_deck(SKILL / "assets/transparency")

    def test_transparency_resource_and_scaling_round_trip(self):
        for scaling in ("fill", "contain"):
            with self.subTest(scaling=scaling), tempfile.TemporaryDirectory(prefix="matric-transparency-") as temp:
                deck = copy.deepcopy(self.deck)
                cutout = deck["Pages"][0]["Controls"][0]
                cutout["Config"]["ImageScaling"] = scaling
                self.assertEqual(tool.validate(deck, self.files), {"errors": [], "warnings": []})
                staged = Path(temp) / "staged"
                staged.mkdir()
                for name, content in self.files.items():
                    (staged / name).write_bytes(content)
                (staged / "deck2.json").write_text(json.dumps(deck), encoding="utf-8")
                archive = Path(temp) / "example.deck"
                result = subprocess.run([sys.executable, "-B", str(SKILL / "scripts/deck_tool.py"), "pack",
                                         str(staged), "--output", str(archive)], capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                restored, resources = tool.load_deck(archive)
                self.assertEqual(restored, deck)
                self.assertEqual(resources["frame.svg"], self.files["frame.svg"])

    def test_noninteractive_defaults_and_missing_artwork(self):
        cutout = tool.new_control("MCTransparency", "", 0, 0, 2, 2)
        self.assertEqual(cutout["ControlEvents"], [])
        self.assertEqual(cutout["Config"]["BackgroundColor"], "transparent")
        self.assertEqual(cutout["Config"]["ImageScaling"], "fill")
        control = self.deck["Pages"][0]["Controls"][0]
        control["ControlEvents"] = [{"Name": "press", "Actions": []}]
        self.assertTrue(any("event 'press' absent" in error for error in tool.validate(self.deck, self.files)["errors"]))
        control["ControlEvents"] = []
        control["Config"]["BackgroundImage"] = "missing.png"
        self.assertTrue(any("missing.png" in error for error in tool.validate(self.deck, self.files)["errors"]))

    def test_high_resolution_grid_and_boundary_control(self):
        page = self.deck["Pages"][0]
        for cols, rows in ((192, 108), (200, 200)):
            with self.subTest(cols=cols, rows=rows):
                page.update(Cols=cols, Rows=rows)
                page["Controls"][1] = tool.new_control("MCButton", "Edge", cols - 2, rows - 2, 2, 2)
                self.assertEqual(tool.validate(self.deck, self.files), {"errors": [], "warnings": []})
                page["Controls"][1]["X"] += 1
                self.assertTrue(any("beyond page bounds" in error for error in tool.validate(self.deck, self.files)["errors"]))


if __name__ == "__main__":
    unittest.main()
