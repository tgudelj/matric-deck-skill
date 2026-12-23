"""Acceptance checks for distribution of the standalone skill."""
import hashlib
import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("package_skill", ROOT / "tools/package_skill.py")
packager = importlib.util.module_from_spec(spec)
spec.loader.exec_module(packager)


class PackagingTests(unittest.TestCase):
    def test_manifest_excludes_unlisted_local_files_and_rejects_invalid_entries(self):
        with tempfile.TemporaryDirectory(prefix="matric-manifest-test-") as temp:
            root = Path(temp)
            skill = root / "skills/matric-decks"
            skill.mkdir(parents=True)
            (root / "VERSION").write_text("0.0.0", encoding="utf-8")
            (root / "LICENSE").write_text("synthetic license", encoding="utf-8")
            (skill / "LICENSE.txt").write_bytes((root / "LICENSE").read_bytes())
            (skill / "SKILL.md").write_text("synthetic skill", encoding="utf-8")
            (skill / "local-settings.json").write_text('{"synthetic_private_setting": true}', encoding="utf-8")
            manifest = root / "payload.txt"
            required = "SKILL.md\nLICENSE.txt\n"
            manifest.write_text(required, encoding="utf-8")
            with mock.patch.multiple(packager, ROOT=root, SKILL=skill, MANIFEST=manifest):
                archive, _ = packager.package(root / "release")
                with zipfile.ZipFile(archive) as zipped:
                    self.assertEqual(set(zipped.namelist()), {"matric-decks/SKILL.md", "matric-decks/LICENSE.txt"})
                for entry in ("../outside.txt", "/absolute.txt", "scripts//helper.py", "C:/outside.txt", "SKILL.md", "skill.md", "missing.py"):
                    with self.subTest(entry=entry):
                        manifest.write_text(required + entry + "\n", encoding="utf-8")
                        with self.assertRaises(ValueError):
                            packager.package(root / "invalid-release")
                        self.assertFalse((root / "invalid-release").exists())

    def test_packaged_version_check_uses_only_bundled_metadata_offline(self):
        with tempfile.TemporaryDirectory(prefix="matric-version-package-") as temp:
            root = Path(temp)
            archive, _ = packager.package(root / "release")
            with zipfile.ZipFile(archive) as zipped:
                zipped.extractall(root / "installed")
            skill = root / "installed/matric-decks"
            catalog = json.loads((skill / "references/catalog.json").read_text(encoding="utf-8-sig"))
            build = catalog["matric_version"]
            command = [sys.executable, "-IB", str(skill / "scripts/matric_version.py"), "--offline"]
            result = subprocess.run([*command, "--installed", build], cwd=root, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report["catalog_version"], build)
            self.assertIsNone(report["target_version"])
            self.assertFalse(report["latest_checked"])
            self.assertFalse(report["update_required"])
            result = subprocess.run([*command, "--installed", "invalid"], cwd=root, capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertNotIn("Traceback", result.stderr)

    def test_packaged_mcp_example_runs_without_repository_or_native_application(self):
        with tempfile.TemporaryDirectory(prefix="matric-mcp-package-") as temp:
            root = Path(temp)
            archive, _ = packager.package(root / "release")
            with zipfile.ZipFile(archive) as zipped:
                zipped.extractall(root / "installed")
            skill = root / "installed/matric-decks"
            generated = subprocess.run([sys.executable, "-B", str(skill / "scripts/mcp_tool.py"), "example", "--output", str(root / "teaching")],
                                       cwd=root, capture_output=True, text=True)
            self.assertEqual(generated.returncode, 0, generated.stderr)
            package = root / "Teaching.deck"
            for arguments in (("pack", str(root / "teaching/deck"), "--output", str(package)), ("validate", str(package))):
                result = subprocess.run([sys.executable, "-B", str(skill / "scripts/deck_tool.py"), *arguments],
                                        cwd=root, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            result = subprocess.run([sys.executable, "-B", str(skill / "scripts/workflow_tool.py"), "handover", str(package), "--format", "json"],
                                    cwd=root, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            report = json.loads(result.stdout)
            self.assertTrue(any(item["id"] == "mcp" for item in report["dependencies"]))
            self.assertEqual(report["checks"]["live_application"]["status"], "not_recorded")

    def test_workflow_commands_run_from_the_installed_payload_without_repository(self):
        with tempfile.TemporaryDirectory(prefix="matric-workflow-package-") as temp:
            root = Path(temp)
            archive, _ = packager.package(root / "release")
            with zipfile.ZipFile(archive) as zipped:
                zipped.extractall(root / "installed")
            skill = root / "installed/matric-decks"
            tool = skill / "scripts/workflow_tool.py"
            starter = skill / "assets/starter"
            for arguments, kind in ((("setup",), "setup"), (("handover", str(starter)), "handover"),
                                    (("compare", str(starter), str(starter)), "comparison")):
                result = subprocess.run([sys.executable, "-B", str(tool), *arguments, "--format", "json"],
                                        cwd=root, capture_output=True, text=True)
                expected = 1 if kind == "setup" and sys.version_info < (3, 11) else 0
                self.assertEqual(result.returncode, expected, result.stderr)
                report = json.loads(result.stdout)
                self.assertEqual(report["kind"], kind)
                if kind == "handover":
                    self.assertEqual(report["checks"]["live_application"]["status"], "not_recorded")
                if kind == "comparison":
                    self.assertFalse(report["changes"])

    def test_packaged_xplane_inventory_runs_without_repository(self):
        with tempfile.TemporaryDirectory(prefix="matric-xplane-package-") as temp:
            root = Path(temp)
            archive, _ = packager.package(root / "release")
            with zipfile.ZipFile(archive) as zipped:
                zipped.extractall(root / "installed")
            profile = root / "X-Plane Keys.prf"
            profile.write_text("I\n1005 version\nG CTRL sim/synthetic/gear\n", encoding="utf-8")
            script = root / "installed/matric-decks/scripts/game_bindings.py"
            result = subprocess.run([sys.executable, "-B", str(script), "inventory", "--game", "xplane",
                                     "--profile", str(profile)], cwd=root, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            report = json.loads(result.stdout)
            self.assertEqual(report["bindings"][0]["candidate"]["KeyCode"], 71)
            self.assertEqual(report["bindings"][0]["candidate"]["Modifiers"], ["LCONTROL"])

    def test_portable_reproducible_payload_and_checksum(self):
        with tempfile.TemporaryDirectory(prefix="matric-package-test-") as temp:
            archive, checksum = packager.package(Path(temp) / "first")
            other, _ = packager.package(Path(temp) / "second")
            self.assertEqual(archive.read_bytes(), other.read_bytes())
            self.assertEqual(checksum.read_text().split()[0], hashlib.sha256(archive.read_bytes()).hexdigest())
            with zipfile.ZipFile(archive) as zipped:
                names = zipped.namelist()
                self.assertIn("matric-decks/SKILL.md", names)
                self.assertIn("matric-decks/assets/additional-resources/deck2.json", names)
                self.assertIn("matric-decks/scripts/obs_inventory.py", names)
                self.assertIn("matric-decks/scripts/obs_live.py", names)
                self.assertIn("matric-decks/scripts/applet_tool.py", names)
                self.assertIn("matric-decks/assets/applet-starter/applet.html", names)
                self.assertIn("matric-decks/assets/applet-starter/bridge.js", names)
                self.assertIn("matric-decks/scripts/dcs_bios.py", names)
                self.assertIn("matric-decks/assets/dcs-demo/SKILL_DEMO.json", names)
                self.assertEqual(zipped.read("matric-decks/LICENSE.txt"), (ROOT / "LICENSE").read_bytes())
                self.assertTrue(all(n.startswith("matric-decks/") for n in names))
                self.assertFalse(any(n.endswith((".dll", ".exe", ".cs", ".pyc")) or "/__pycache__/" in n for n in names))
            with self.assertRaises(FileExistsError):
                packager.package(archive.parent)


if __name__ == "__main__":
    unittest.main()
