#!/usr/bin/env python3
"""Check portable MCP action metadata and create a synthetic example; never connect or call tools."""
import argparse
import copy
import json
import math
import os
from pathlib import Path
import re
import sys
import uuid
from urllib.parse import urlsplit

ACTION = "EXM.MatricPro.Actions.ActionMcp"
TYPES = {"boolean", "number", "integer", "string", "object", "array", "null", "any"}


def default_config():
    """Resolve MATRIC's Documents configuration, honoring Windows Documents redirection."""
    if os.name == "nt":
        import ctypes
        buffer = ctypes.create_unicode_buffer(32768)
        shell = ctypes.WinDLL("shell32", use_last_error=True)
        if shell.SHGetFolderPathW(None, 5, None, 0, buffer) != 0:
            raise OSError("Could not resolve Documents; supply --config explicitly")
        documents = Path(buffer.value)
    else:
        documents = Path.home() / "Documents"
    return documents / "MATRIC" / "config" / "mcp.json"


def inventory(source=None):
    """Read whitelisted connection metadata without decrypting secrets, connecting or changing files."""
    path = Path(source) if source is not None else default_config()
    result = {"source": str(path), "found": path.is_file(), "live": False, "read_only": True,
              "profiles": [], "warnings": []}
    if not result["found"]:
        result["warnings"].append("No MCP settings found at this path; local availability is unverified. Supply the actual redirected/configuration path if needed.")
        return result
    if path.stat().st_size > 1048576:
        raise ValueError("MCP settings exceed the supported inventory size")
    data = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict) or data.get("Version") != 1 or not isinstance(data.get("Profiles"), list) or len(data["Profiles"]) > 32:
        raise ValueError("Unsupported MCP settings version or profile list")
    for profile in data["Profiles"]:
        if not isinstance(profile, dict) or not all(isinstance(profile.get(key), str) for key in ("Id", "Name", "Transport")) or type(profile.get("Enabled")) is not bool:
            raise ValueError("Invalid MCP profile metadata; inspect it through MATRIC settings")
        # Never echo arbitrary settings, arguments, OAuth records, tokens, environment or executable paths.
        entry = {key: profile[key] for key in ("Id", "Name", "Transport", "Enabled")}
        entry["Authentication"] = profile.get("Authentication") if profile.get("Authentication") in ("Auto", "Bearer", "None") else "Unspecified"
        endpoint = profile.get("Endpoint")
        if profile["Transport"] == "StreamableHttp" and isinstance(endpoint, str):
            try:
                parts = urlsplit(endpoint)
                if parts.scheme not in ("http", "https") or not parts.hostname or parts.username is not None or parts.password is not None or parts.query or parts.fragment:
                    raise ValueError("Endpoint has nonpublic components")
                entry["Endpoint"] = endpoint
            except ValueError:
                result["warnings"].append("An endpoint was withheld because it was malformed or contained credential/query/fragment data.")
        result["profiles"].append(entry)
    result["profiles"].sort(key=lambda item: (item["Name"].casefold(), item["Id"]))
    result["warnings"].append("Saved profiles do not establish server readiness, discovered tools, authentication success or live application state.")
    return result


def pointer(text):
    """Parse MATRIC's bounded RFC 6901 pointers, including forbidden frontend keys."""
    if text == "":
        return ()
    if not isinstance(text, str) or not text.startswith("/") or len(text) > 2048:
        raise ValueError("Use a JSON Pointer beginning with /, or an empty source pointer")
    parts = text[1:].split("/")
    if len(parts) > 32:
        raise ValueError("JSON Pointer exceeds 32 components")
    if any(re.search(r"~(?![01])", part) for part in parts):
        raise ValueError("Invalid JSON Pointer escape")
    result = tuple(part.replace("~1", "/").replace("~0", "~") for part in parts)
    if any(part in ("__proto__", "constructor", "prototype") for part in result):
        raise ValueError("Unsupported JSON property name")
    return result


def configurations(deck):
    """Enumerate saved actions without requiring a valid deck or executing calculations."""
    for page in deck.get("Pages", []) if isinstance(deck.get("Pages"), list) else []:
        for control in page.get("Controls", []) if isinstance(page, dict) and isinstance(page.get("Controls"), list) else []:
            for event in control.get("ControlEvents", []) if isinstance(control, dict) and isinstance(control.get("ControlEvents"), list) else []:
                for action in event.get("Actions", []) if isinstance(event, dict) and isinstance(event.get("Actions"), list) else []:
                    if isinstance(action, dict) and action.get("ActionTypeName") == ACTION:
                        yield control, action


def requirements(actions):
    """Derive the credential-free connection requirements persisted by native normalization."""
    groups = {}
    for action in actions:
        key = action.get("ConnectionKey")
        if isinstance(key, str) and key.strip():
            entry = groups.setdefault(key, {"Key": key, "Name": action.get("ConnectionName") if action.get("ConnectionName") is not None else "MCP connection", "Tools": set()})
            if isinstance(action.get("ToolName"), str) and action["ToolName"].strip():
                entry["Tools"].add(action["ToolName"])
    return [dict(entry, Tools=sorted(entry["Tools"])) for _, entry in sorted(groups.items())]


def matches(value, kind):
    """Keep Boolean, number, integer and null distinct as in the native typed binder."""
    if not isinstance(kind, str):
        return False
    return {"any": True, "null": value is None, "boolean": type(value) is bool,
            "number": type(value) in (int, float) and math.isfinite(value),
            "integer": type(value) is int and abs(value) <= 9007199254740991,
            "string": isinstance(value, str), "object": isinstance(value, dict), "array": isinstance(value, list)}.get(kind, False)


def json_equal(left, right):
    """Compare JSON enum values while distinguishing Booleans from numbers."""
    if type(left) in (int, float) and type(right) in (int, float):
        return left == right
    if type(left) is not type(right):
        return False
    if isinstance(left, dict):
        return left.keys() == right.keys() and all(json_equal(left[key], right[key]) for key in left)
    if isinstance(left, list):
        return len(left) == len(right) and all(json_equal(a, b) for a, b in zip(left, right))
    return left == right


def literal(value, schema, where, errors):
    """Check basic literal types/required fields; native Preview remains the complete schema validator."""
    if schema is False:
        errors.append(f"{where}: value forbidden by schema")
    if not isinstance(schema, dict):
        return
    kind = schema.get("type")
    if isinstance(kind, str) and not matches(value, kind) or isinstance(kind, list) and not any(matches(value, item) for item in kind):
        errors.append(f"{where}: literal does not match tool schema type {kind}")
        return
    if "enum" in schema and isinstance(schema["enum"], list) and not any(json_equal(value, item) for item in schema["enum"]):
        errors.append(f"{where}: literal absent from schema enum")
    if type(value) in (int, float):
        for key in ("minimum", "maximum"):
            bound = schema.get(key)
            if type(bound) in (int, float) and (value < bound if key == "minimum" else value > bound):
                errors.append(f"{where}: literal outside schema {key}")
    if isinstance(value, dict):
        for name in schema.get("required", []) if isinstance(schema.get("required"), list) else []:
            if isinstance(name, str) and name not in value:
                errors.append(f"{where}: missing required argument {name}")
        properties = schema.get("properties") if isinstance(schema.get("properties"), dict) else {}
        for name, item in value.items():
            if name in properties:
                literal(item, properties[name], where + "." + name, errors)
            elif schema.get("additionalProperties") is False and not schema.get("patternProperties"):
                errors.append(f"{where}: unexpected argument {name}")
    if isinstance(value, list) and isinstance(schema.get("items"), (dict, bool)):
        for index, item in enumerate(value):
            literal(item, schema["items"], f"{where}[{index}]", errors)


def validate_mcp(deck, errors, warnings):
    """Audit authoring invariants only; connection, JavaScript and full schema acceptance need MATRIC."""
    entries = list(configurations(deck))
    if not entries and "McpConnectionRequirements" not in deck:
        return
    identities, publications = set(), {}
    user_names = {v.get("Name") for v in deck.get("ReferencedUserVariables", []) if isinstance(v, dict) and isinstance(v.get("Name"), str)} if isinstance(deck.get("ReferencedUserVariables", []), list) else set()
    for index, (control, action) in enumerate(entries):
        loc = f"MCP action[{index}]"
        def error(message):
            errors.append(f"{loc}: {message}")
        try:
            deck_id = uuid.UUID(deck.get("Id", "")).hex
            instance = uuid.UUID(action.get("McpInstanceId", "")).hex
            if instance in identities:
                error("duplicate McpInstanceId; each action occurrence needs a fresh identity")
            identities.add(instance)
            prefix = f"mcp_d{deck_id}_a{instance}"
        except (ValueError, TypeError, AttributeError):
            error("deck Id and McpInstanceId must be GUIDs")
            prefix = f"invalid_{index}"
        if action.get("ConfigVersion", 1) != 1:
            error("unsupported ConfigVersion")
        if not isinstance(action.get("ConnectionKey"), str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,80}", action["ConnectionKey"]):
            error("ConnectionKey must use 1..80 letters, digits, underscores, dots or hyphens")
        tool = action.get("ToolSchemaSnapshot")
        if not isinstance(action.get("ToolName"), str) or not action["ToolName"].strip() or not isinstance(tool, dict) or tool.get("name") != action.get("ToolName") or not isinstance(tool.get("inputSchema"), dict):
            error("select an actual tool and retain its matching ToolSchemaSnapshot/inputSchema")
            tool = {}
        arguments = action.get("Arguments", {})
        if not isinstance(arguments, dict):
            error("Arguments must be a JSON object")
        else:
            try:
                if len(json.dumps(arguments, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")) > 65536:
                    error("Arguments exceed 64 KiB")
                for schema_key in ("inputSchema", "outputSchema"):
                    if len(json.dumps(tool.get(schema_key), ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")) > 524288:
                        error(f"{schema_key} exceeds 512 KiB")
            except (ValueError, TypeError):
                error("arguments and tool schemas must contain finite JSON values")
        bindings = action.get("ArgumentBindings", [])
        targets = []
        if not isinstance(bindings, list) or len(bindings) > 128:
            error("ArgumentBindings must be an array of at most 128 items")
            bindings = []
        for binding in bindings:
            if not isinstance(binding, dict):
                continue  # Catalog checks report the field shape.
            try:
                target = pointer(binding.get("TargetPointer"))
                if not target or any(target[:len(other)] == other or other[:len(target)] == target for other in targets):
                    error("argument targets must be nonempty, distinct and nonoverlapping")
                targets.append(target)
                pointer(binding.get("SourcePointer") or "")
                if binding.get("OnMissing", "Fail") == "Omit" and target and target[-1].isdigit():
                    warnings.append(f"{loc}: Omit cannot remove array elements; verify the target parent in Preview arguments")
            except ValueError as problem:
                error(str(problem))
            source = binding.get("Source", "EventData")
            if source not in ("EventData", "Variable", "Context", "Calculated"):
                error("unsupported argument Source")
            if source == "Variable" and (not isinstance(binding.get("VariableName"), str) or not binding["VariableName"].strip()):
                error("Variable bindings require VariableName")
            if source == "Calculated":
                body = binding.get("Calculation")
                if not isinstance(body, str) or not body.strip() or len(body.encode("utf-8")) > 16384:
                    error("Calculation must be a function body up to 16 KiB")
            if binding.get("OnMissing", "Fail") not in ("Fail", "Omit") or not isinstance(binding.get("ExpectedType", "number"), str) or binding.get("ExpectedType", "number") not in TYPES:
                error("unsupported OnMissing or ExpectedType")
            scale = binding.get("Scale")
            if isinstance(scale, dict):
                bounds = [scale.get(key, default) for key, default in (("InputMin", 0), ("InputMax", 100), ("OutputMin", 0), ("OutputMax", 1))]
                if not all(type(v) in (int, float) and math.isfinite(v) for v in bounds) or bounds[0] >= bounds[1]:
                    error("Scale needs finite ranges and InputMin < InputMax")
            digits = binding.get("RoundDigits")
            if digits is not None and (type(digits) is not int or not 0 <= digits <= 10):
                error("RoundDigits must be 0..10")
        schema = tool.get("inputSchema", {})
        if isinstance(arguments, dict) and isinstance(schema, dict):
            # Dynamic target roots are unknown until the event calculation runs.
            roots = {target[0] for target in targets if target}
            fixed = {key: value for key, value in arguments.items() if key not in roots}
            partial = copy.deepcopy(schema)
            if isinstance(partial.get("required"), list):
                partial["required"] = [name for name in partial["required"] if name not in roots]
            literal(fixed, partial, loc + ".Arguments", errors)
        if action.get("DispatchPolicy", "IgnoreWhileBusy") not in ("IgnoreWhileBusy", "Ordered", "LatestValue"):
            error("unsupported DispatchPolicy")
        for key, default, minimum, maximum in (("MinIntervalMs", 200, 100, 60000), ("CallTimeoutMs", 30000, 1000, 600000), ("QueueMaxAgeMs", 5000, 100, 60000)):
            value = action.get(key, default)
            if type(value) is not int or not minimum <= value <= maximum:
                error(f"{key} must be {minimum}..{maximum} milliseconds")
        if action.get("DispatchPolicy") == "LatestValue" and isinstance(control.get("Config"), dict) and control["Config"].get("AutoReset") and control.get("ControlTypeName") in ("EXM.MatricPro.Controls.MCSlider", "EXM.MatricPro.Controls.MCRotary"):
            error("LatestValue cannot preserve auto-reset transitions; use Ordered and send-after-interaction")
        mappings = action.get("ResultMappings", [])
        keys = set()
        if not isinstance(mappings, list) or len(mappings) > 64:
            error("ResultMappings must be an array of at most 64 items")
            mappings = []
        outputs = []
        for mapping in mappings:
            if not isinstance(mapping, dict):
                continue
            key = mapping.get("Key")
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,47}", key) or key in keys:
                error("legacy result mapping keys must be distinct alphanumeric names")
            if isinstance(key, str):
                keys.add(key)
            kind = mapping.get("ExpectedType", "boolean")
            if not isinstance(kind, str) or kind not in TYPES:
                error("unsupported result ExpectedType")
            try:
                pointer(mapping.get("SourcePointer") or "")
            except ValueError as problem:
                error(str(problem))
            outputs.append((prefix + "_field_" + str(key), {"boolean": "BOOL", "number": "NUMBER", "integer": "NUMBER", "object": "JSONOBJECT", "array": "JSONOBJECT", "any": "UNKNOWN"}.get(kind, "STRING") if isinstance(kind, str) else "UNKNOWN"))
        for enabled, field, suffix, kind in (("PublishText", "TextVariableName", "_text", "STRING"), ("PublishStructuredData", "StructuredDataVariableName", "_data", "JSONOBJECT")):
            if action.get(enabled):
                name = action.get(field)
                if name is None:
                    name = prefix + suffix
                if not isinstance(name, str) or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,199}", name):
                    error(f"{field} must be 1..200 letters/digits/underscores, starting with a letter or underscore")
                    continue
                outputs.append((name, kind))
        own = set()
        for name, kind in outputs:
            if name in own or name in user_names or name in publications and publications[name] != kind and "UNKNOWN" not in (publications[name], kind):
                error(f"output variable {name!r} conflicts with another output type or user variable")
            own.add(name)
            publications[name] = kind
    expected = requirements([action for _, action in entries])
    actual = deck.get("McpConnectionRequirements", [])
    if actual != expected:
        errors.append("McpConnectionRequirements must match configured action keys, names and sorted tools; regenerate with mcp_tool.requirements")
    if entries:
        warnings.append("MCP requires local connection mapping and separately configured servers; offline checks do not execute JavaScript or fully validate JSON Schema. Use MATRIC Test/Preview arguments before live acceptance.")


def example(output):
    """Write a self-contained synthetic status/slider deck and explicit mock tool snapshots."""
    if __package__:
        from . import deck_tool as deck
    else:
        import deck_tool as deck
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    staged = output / "deck"
    staged.mkdir()
    status = {"name": "synthetic_get_status", "description": "Synthetic teaching tool; not a real installed server.",
              "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
              "outputSchema": {"type": "object", "properties": {"enabled": {"type": "boolean"}, "level": {"type": "number"}}, "required": ["enabled", "level"]}}
    setter = copy.deepcopy(status)
    setter.update(name="synthetic_set_level", inputSchema={"type": "object", "properties": {"level": {"type": "number", "minimum": 0, "maximum": 1}}, "required": ["level"], "additionalProperties": False})
    def call(tool, **values):
        return deck.action("ActionMcp", ConnectionKey="synthetic-device", ConnectionName="Synthetic teaching server", ToolName=tool["name"], ToolSchemaSnapshot=tool,
                           PublishStructuredData=True, StructuredDataVariableName="skill_mcp_status", **values)
    refresh = deck.new_control("MCButton", "Refresh", 0, 0, 2, 1)
    refresh["ControlEvents"] = [{"Name": "release", "Actions": [call(status)]}]
    display = deck.new_control("MCButton", "No result yet", 2, 0, 2, 1)
    display["Config"]["AdditionalResources"] = {"on": "on.svg", "off": "off.svg"}
    display["Config"]["ControlBindings"] = [
        {"PropertyPath": "Text", "VariableName": None, "Transform": "const s = variables['skill_mcp_status']; return s == null ? 'No result yet' : s.enabled ? 'Enabled' : 'Disabled';"},
        {"PropertyPath": "Config.BackgroundImage", "VariableName": None, "Transform": "const s = variables['skill_mcp_status']; return resources[s && s.enabled ? 'on' : 'off'];"}]
    slider = deck.new_control("MCSlider", "Level", 0, 1, 4, 1)
    slider["Config"].update(AutoReset=False, SendValueAfterInteractionEnd=True)
    slider["ControlEvents"] = [{"Name": "valuechange", "Actions": [call(setter, DispatchPolicy="Ordered", ArgumentBindings=[{
        "TargetPointer": "/level", "Source": "Calculated", "ExpectedType": "number", "OnMissing": "Fail",
        "Calculation": "return Math.max(0, Math.min(100, Number(value))) / 100;"}])]}]
    page_id = str(uuid.uuid4())
    result = {"Id": str(uuid.uuid4()), "Title": "Synthetic MCP teaching panel", "Author": "", "Description": "Synthetic MCP example for a small landscape screen. Requires a separately configured teaching server; replace mock tool contracts with discovered real contracts before adapting.",
              "DeckFileVersion": deck.CATALOG["deck_file_version"], "DefaultPageId": page_id, "ReferencedUserVariables": [],
              "McpConnectionRequirements": requirements([a for c in (refresh, slider) for e in c["ControlEvents"] for a in e["Actions"]]),
              "Pages": [{"Id": page_id, "Title": "Main", "Cols": 4, "Rows": 2, "BackgroundColor": "#111827", "Controls": [refresh, display, slider]}]}
    (staged / "deck2.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    for name, color in (("on", "#166534"), ("off", "#374151")):
        (staged / (name + ".svg")).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" width="200" height="100"><rect width="200" height="100" rx="12" fill="{color}"/></svg>', encoding="utf-8")
    (output / "tool-snapshots.json").write_text(json.dumps({"synthetic": True, "tools": [status, setter]}, indent=2), encoding="utf-8")
    return staged


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("example")
    command.add_argument("--output", type=Path, required=True)
    command = commands.add_parser("inventory")
    command.add_argument("--config", type=Path, help="Explicit MCP settings path; otherwise use the user's Documents/MATRIC/config/mcp.json")
    args = parser.parse_args()
    if args.command == "inventory":
        print(json.dumps(inventory(args.config), indent=2))
    else:
        print(example(args.output))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(1)
