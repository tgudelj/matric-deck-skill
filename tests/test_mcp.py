"""Synthetic MCP authoring checks; no server connections or tool calls."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import uuid

SKILL = Path(__file__).resolve().parents[1] / "skills/matric-decks"
sys.path.insert(0, str(SKILL / "scripts"))
import deck_tool as deck
import mcp_tool as mcp


class McpTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="matric-mcp-synthetic-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.staged = mcp.example(self.root / "example")
        self.deck, self.files = deck.load_deck(self.staged)
        self.entries = list(mcp.configurations(self.deck))
        self.call = self.entries[0][1]
        self.slider, self.setter = self.entries[1]

    def report(self):
        return deck.validate(self.deck, self.files)

    def test_local_inventory_discovers_synthetic_overlay_without_exposing_secrets(self):
        settings = self.root / "redirected-documents" / "MATRIC" / "config" / "mcp.json"
        settings.parent.mkdir(parents=True)
        raw = {"Version": 1, "Profiles": [{"Id": uuid.uuid4().hex, "Name": "NVIDIA App Overlay (synthetic)",
                "Transport": "StreamableHttp", "Enabled": True, "Authentication": "Auto", "Endpoint": "http://127.0.0.1:13508/mcp",
                "ProtectedToken": "TOKEN_MARKER", "ProtectedEnvironment": "ENV_MARKER", "Arguments": ["ARGUMENT_SECRET"],
                "Executable": "EXECUTABLE_MARKER", "WorkingDirectory": "PRIVATE_PATH"}],
               "Bindings": [{"DeckId": "PRIVATE_DECK_MAPPING"}], "OAuth": [{"ProtectedTokens": "OAUTH_MARKER"}]}
        settings.write_text(json.dumps(raw), encoding="utf-8")
        before = settings.read_bytes()
        with mock.patch.object(mcp, "default_config", return_value=settings):
            report = mcp.inventory()
        self.assertEqual(settings.read_bytes(), before)
        profile = report["profiles"][0]
        self.assertEqual(profile["Name"], "NVIDIA App Overlay (synthetic)")
        self.assertTrue(profile["Enabled"])
        self.assertEqual(profile["Endpoint"], "http://127.0.0.1:13508/mcp")
        self.assertFalse(report["live"])
        self.assertEqual(set(profile), {"Id", "Name", "Transport", "Enabled", "Authentication", "Endpoint"})
        for marker in ("TOKEN_MARKER", "ENV_MARKER", "ARGUMENT_SECRET", "EXECUTABLE_MARKER", "PRIVATE_PATH", "PRIVATE_DECK_MAPPING", "OAUTH_MARKER"):
            self.assertNotIn(marker, json.dumps(report))
        result = subprocess.run([sys.executable, "-B", str(SKILL / "scripts/mcp_tool.py"), "inventory", "--config", str(settings)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), report)

    def test_inventory_handles_missing_settings_and_withholds_sensitive_endpoints(self):
        settings = self.root / "mcp.json"
        self.assertFalse(mcp.inventory(settings)["found"])
        raw = {"Version": 1, "Profiles": [{"Id": uuid.uuid4().hex, "Name": "Synthetic service", "Transport": "StreamableHttp", "Enabled": False,
                "Endpoint": "https://user:SECRET@example.invalid/mcp?token=SECRET"}]}
        settings.write_text(json.dumps(raw), encoding="utf-8")
        report = mcp.inventory(settings)
        self.assertNotIn("Endpoint", report["profiles"][0])
        self.assertNotIn("SECRET", json.dumps(report))
        self.assertFalse(report["profiles"][0]["Enabled"])
        raw["Version"] = 2
        settings.write_text(json.dumps(raw), encoding="utf-8")
        with self.assertRaises(ValueError):
            mcp.inventory(settings)

    def test_synthetic_example_pack_unpack_and_no_overwrite(self):
        self.assertEqual(self.report()["errors"], [])
        self.assertTrue(self.report()["warnings"])
        package = self.root / "Teaching.deck"
        for verb, source, extra in (("pack", self.staged, ["--output", package]), ("validate", package, []),
                                    ("unpack", package, ["--output", self.root / "copy"])):
            result = subprocess.run([sys.executable, "-B", str(SKILL / "scripts/deck_tool.py"), verb, str(source), *map(str, extra)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(deck.load_deck(self.root / "copy"), (self.deck, self.files))
        with self.assertRaises(FileExistsError):
            mcp.example(self.staged.parent)

    def test_mcp_defaults_and_independent_identity(self):
        first, second = deck.action("ActionMcp"), deck.action("ActionMcp")
        self.assertNotEqual(first["McpInstanceId"], second["McpInstanceId"])
        uuid.UUID(first["McpInstanceId"])
        first["Arguments"]["nested"] = {"value": 1}
        self.assertEqual(second["Arguments"], {})
        self.setter["McpInstanceId"] = self.call["McpInstanceId"].upper()
        self.assertTrue(any("duplicate McpInstanceId" in item for item in self.report()["errors"]))

    def test_catalog_accepts_nested_json_tool_metadata_and_arguments(self):
        metadata = deck.action_metadata("ActionMcp")
        for field in ("ToolSchemaSnapshot", "Arguments"):
            schema = metadata["properties"][field]
            self.assertEqual(schema["type"], "object")
            self.assertEqual(schema["additionalProperties"], {"nullable": True, "type": "any"})
        self.call["ToolSchemaSnapshot"].update(annotations={"readOnlyHint": True},
            inputSchema={"type": "object", "additionalProperties": True})
        self.call["Arguments"] = {"nested": {"values": [False, 0, None, {"label": "synthetic"}]}}
        self.assertEqual(self.report()["errors"], [])
        self.call["Arguments"] = ["not an object"]
        self.assertTrue(self.report()["errors"])

    def test_matching_shared_outputs_and_conflicts(self):
        self.assertEqual(self.report()["errors"], [])
        self.setter.update(PublishStructuredData=False, PublishText=True, TextVariableName="skill_mcp_status")
        self.assertTrue(any("conflicts" in item for item in self.report()["errors"]))
        self.setter.update(PublishStructuredData=True, PublishText=False)
        self.deck["ReferencedUserVariables"] = [{"Name": "skill_mcp_status", "VariableType": "JSONOBJECT", "Value": "{}"}]
        self.assertTrue(any("conflicts" in item for item in self.report()["errors"]))

    def test_output_opt_in_names_and_generated_defaults(self):
        for _, action in self.entries:
            action.update(PublishStructuredData=False, StructuredDataVariableName="unused invalid name")
        self.assertEqual(self.report()["errors"], [])
        self.call.update(PublishStructuredData=True, StructuredDataVariableName=None)
        self.assertEqual(self.report()["errors"], [])
        for name in ("", "bad-name", "1starts_with_digit", "x" * 201):
            self.call["StructuredDataVariableName"] = name
            with self.subTest(name=name):
                self.assertTrue(self.report()["errors"])

    def test_tool_and_requirements_must_match(self):
        self.deck["McpConnectionRequirements"][0]["Endpoint"] = "https://example.invalid/mcp"
        self.assertTrue(any("McpConnectionRequirements" in item for item in self.report()["errors"]))
        self.deck["McpConnectionRequirements"] = mcp.requirements([action for _, action in self.entries])
        self.call["ToolName"] = "invented"
        self.assertTrue(any("ToolSchemaSnapshot" in item for item in self.report()["errors"]))

    def test_pointer_escaping_invalid_and_overlapping_targets(self):
        self.assertEqual(mcp.pointer("/a~1b/~0x/0"), ("a/b", "~x", "0"))
        for bad in (None, "name", "/bad~2escape", "/__proto__/x", "/constructor", "/" * 33):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                mcp.pointer(bad)
        self.setter["ArgumentBindings"].append(dict(self.setter["ArgumentBindings"][0], TargetPointer="/level/nested"))
        self.assertTrue(any("nonoverlapping" in item for item in self.report()["errors"]))

    def test_argument_contracts_and_static_typed_values(self):
        self.setter["ArgumentBindings"] = []
        self.assertTrue(any("missing required" in item for item in self.report()["errors"]))
        for invalid in (True, "0.5", -0.1, 1.1):
            self.setter["Arguments"] = {"level": invalid}
            with self.subTest(invalid=invalid):
                self.assertTrue(self.report()["errors"])
        self.setter["Arguments"] = {"level": 0.5}
        self.assertEqual(self.report()["errors"], [])
        self.setter["Arguments"]["extra"] = 3
        self.assertTrue(any("unexpected argument" in item for item in self.report()["errors"]))

    def test_calculated_binding_size_and_numeric_transforms(self):
        binding = self.setter["ArgumentBindings"][0]
        for key, bad in (("Calculation", " "), ("Calculation", "x" * 16385), ("OnMissing", "Guess"),
                         ("ExpectedType", "bool"), ("ExpectedType", []), ("RoundDigits", 11), ("Scale", {"InputMin": 100, "InputMax": 100})):
            original = copy.deepcopy(binding)
            binding[key] = bad
            with self.subTest(key=key):
                self.assertTrue(self.report()["errors"])
            binding.clear()
            binding.update(original)
        binding.update(Source="Variable", VariableName="known_level", SourcePointer="", Scale={"InputMin": 0, "InputMax": 100, "OutputMin": 0, "OutputMax": 1}, Clamp=True, RoundDigits=2)
        self.assertEqual(self.report()["errors"], [])

    def test_dispatch_policy_and_autoreset(self):
        self.setter["DispatchPolicy"] = "LatestValue"
        self.assertEqual(self.report()["errors"], [])
        self.slider["Config"]["AutoReset"] = True
        self.assertTrue(any("auto-reset" in item for item in self.report()["errors"]))
        self.setter["DispatchPolicy"] = "Ordered"
        self.assertEqual(self.report()["errors"], [])
        for key, bad in (("DispatchPolicy", "Parallel"), ("MinIntervalMs", 99), ("CallTimeoutMs", 999), ("QueueMaxAgeMs", 60001)):
            original = self.setter[key]
            self.setter[key] = bad
            with self.subTest(key=key):
                self.assertTrue(self.report()["errors"])
            self.setter[key] = original

    def test_feedback_resources_and_automatic_bindings(self):
        display = self.deck["Pages"][0]["Controls"][1]
        self.assertIsNone(display["Config"]["ControlBindings"][0]["VariableName"])
        self.assertEqual(self.report()["errors"], [])
        display["Config"]["AdditionalResources"]["on"] = "missing.svg"
        self.assertTrue(any("missing resource" in error for error in self.report()["errors"]))

    def test_json_literals_keep_boolean_numeric_and_null_distinct(self):
        self.assertTrue(mcp.json_equal(1, 1.0))
        self.assertFalse(mcp.json_equal(True, 1))
        self.assertFalse(mcp.json_equal({"a": False}, {"a": 0}))
        self.assertTrue(mcp.matches(None, "null"))
        self.assertFalse(mcp.matches("true", "boolean"))
        self.setter["Arguments"] = {"level": float("nan")}
        self.assertTrue(any("finite JSON" in item for item in self.report()["errors"]))


if __name__ == "__main__":
    unittest.main()
