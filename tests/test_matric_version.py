"""Synthetic Desktop build, production feed and installed-version comparisons."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

SKILL = Path(__file__).resolve().parents[1] / "skills/matric-decks"
spec = importlib.util.spec_from_file_location("matric_version", SKILL / "scripts/matric_version.py")
versions = importlib.util.module_from_spec(spec)
spec.loader.exec_module(versions)


def feed(code):
    return json.dumps({"update": {"majorVersion": 2, "minorVersion": 9, "codeVersion": code}}).encode()


class VersionTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.catalog = Path(temp.name) / "catalog.json"
        self.catalog.write_text('{"matric_version":"2.9.11","deck_file_version":3}', encoding="utf-8")
        self.saved = Path(temp.name) / "update.json"
        self.enterContext(mock.patch.object(versions, "CATALOG", self.catalog))
        self.open_url = self.enterContext(mock.patch.object(versions, "urlopen", return_value=io.BytesIO(feed(2910))))

    def cli(self, expected, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = versions.main(list(map(str, args)))
        self.assertEqual(code, expected, out.getvalue() + err.getvalue())
        if expected == 1:
            self.assertFalse(out.getvalue())
            self.assertIn("ERROR", err.getvalue())
            self.assertNotIn("Traceback", err.getvalue())
            return err.getvalue()
        self.assertFalse(err.getvalue())
        return json.loads(out.getvalue())

    def test_newer_catalog_cannot_raise_the_production_target(self):
        result = self.cli(0, "--installed", "2.9.10")
        self.assertEqual(result["catalog_version"], "2.9.11")
        self.assertEqual(result["target_version"], "2.9.10")
        self.assertEqual(result["source"], "live")
        self.assertTrue(result["latest_checked"])
        self.assertFalse(result["update_required"])
        self.assertFalse(result["catalog_update_required"])
        self.assertNotIn("2.9.11", result["user_message"])
        self.assertIn("2.9.11", result["warning"])
        request = self.open_url.call_args.args[0]
        self.assertEqual(request.full_url, versions.UPDATE_URL)
        self.assertIsNone(request.data)
        self.assertEqual(self.open_url.call_args.kwargs["timeout"], 10)

    def test_older_installation_prompts_for_production_only(self):
        result = self.cli(2, "--installed", "2.9.9")
        self.assertTrue(result["update_required"])
        self.assertIn("Update MATRIC from 2.9.9", result["user_message"])
        self.assertIn("2.9.10", result["user_message"])
        self.assertNotIn("2.9.11", result["user_message"])

    def test_newer_and_unknown_installations(self):
        for installed in ("2.9.12", "2.10.0", None):
            with self.subTest(installed=installed):
                self.open_url.return_value = io.BytesIO(feed(2911))
                result = versions.check(installed)
                self.assertEqual(result["installed_version"], installed)
                self.assertFalse(result["update_required"])
                self.assertFalse(result["catalog_update_required"])
                self.assertIsNone(result["warning"])
                self.assertNotIn("Update MATRIC", result["user_message"])

    def test_catalog_refresh_is_independent_of_installed_version(self):
        for installed, older in (("2.9.10", True), ("2.9.12", False)):
            self.open_url.return_value = io.BytesIO(feed(2912))
            result = self.cli(3, "--installed", installed)
            self.assertTrue(result["catalog_update_required"])
            self.assertIs(result["update_required"], older)
            self.assertEqual(result["target_version"], "2.9.12")

    def test_feature_may_require_more_than_production(self):
        result = self.cli(0, "--installed", "2.9.10", "--minimum", "2.9.11")
        self.assertFalse(result["minimum_met"])
        self.assertFalse(result["update_required"])
        self.assertIn("does not meet", result["warning"])
        self.assertEqual(result["target_version"], "2.9.10")

    def test_offline_minimum_is_independent_of_catalog(self):
        for installed, expected in (("2.9.8", False), ("2.9.9", True), ("2.9.10", True), (None, None)):
            with self.subTest(installed=installed):
                result = versions.check(installed, offline=True, minimum="2.9.9")
                self.assertEqual(result["source"], "offline")
                self.assertIs(result["minimum_met"], expected)
                self.assertIsNone(result["production_feed_version"])
                self.assertIsNone(result["target_version"])
                self.assertFalse(result["latest_checked"])
                self.assertFalse(result["update_required"])
        self.open_url.assert_not_called()

    def test_unavailable_or_invalid_live_feed_never_falls_back_to_catalog(self):
        for item in (OSError("offline"), io.BytesIO(b"null"), io.BytesIO(b"bad"), io.BytesIO(feed(2820)),
                     io.BytesIO(b" " * (versions.MAX_BYTES + 1))):
            self.open_url.side_effect = [item]
            result = self.cli(0, "--installed", "2.9.1")
            self.assertEqual(result["source"], "unavailable")
            self.assertFalse(result["latest_checked"])
            self.assertIsNone(result["target_version"])
            self.assertFalse(result["update_required"])
            self.assertIn("could not be verified", result["warning"])

    def test_saved_snapshot_is_identified_and_never_reported_as_live(self):
        self.saved.write_bytes(b"\xef\xbb\xbf" + feed(2909))
        result = self.cli(2, "--update-info", self.saved, "--installed", "2.9.8")
        self.assertEqual(result["source"], "saved")
        self.assertFalse(result["latest_checked"])
        self.assertEqual(result["production_feed_version"], "2.9.9")
        self.assertIn("saved", result["user_message"].lower())
        self.assertIn("out of date", result["warning"])
        self.open_url.assert_not_called()

    def test_invalid_explicit_inputs_fail_without_accessing_the_network(self):
        self.cli(1, "--update-info", self.saved)
        self.cli(1, "--offline", "--update-info", self.saved)
        self.cli(1, "--installed", "2.9")
        self.cli(1, "--minimum", "2.9.11-beta")
        for raw in (b"null", b"{", b"\xff", b"{}", feed(2800), feed(True), feed(2911.0),
                    b'{"update":null,' + feed(2910)[1:], b'{"extra":NaN,' + feed(2910)[1:],
                    b" " * versions.MAX_BYTES + feed(2910)):
            self.saved.write_bytes(raw)
            self.cli(1, "--update-info", self.saved)
        self.open_url.assert_not_called()

    def test_legacy_or_invalid_catalog_has_clear_error(self):
        for data in ({}, [], {"matric_version": None}, {"matric_version": "3"}):
            self.catalog.write_text(json.dumps(data), encoding="utf-8")
            self.assertIn("matric_version", self.cli(1))
        self.open_url.assert_not_called()

    def test_update_contract_and_version_validation(self):
        self.assertEqual(versions.read_update(io.BytesIO(feed(2903))), "2.9.3")
        self.assertEqual(versions.production_version({"update": {
            "majorVersion": 2, "minorVersion": 10, "codeVersion": 21001}}), "2.10.1")
        for code in (-1, 293, 29000, True, 2921.0, "2921", None):
            with self.subTest(code=code), self.assertRaises(ValueError):
                versions.read_update(io.BytesIO(feed(code)))
        for text in ("2.9", "2.9.21-beta", "2.9.21.123", "garbage", None):
            with self.subTest(text=text), self.assertRaises(ValueError):
                versions.version(text)


if __name__ == "__main__":
    unittest.main()
