#!/usr/bin/env python3
"""Compare a confirmed MATRIC Desktop version with production and a known feature minimum."""
import argparse
from http.client import HTTPException
import json
from pathlib import Path
import re
import sys
from urllib.request import Request, urlopen

UPDATE_URL = "https://matricapp.com/update2.json"
DOWNLOAD_URL = "https://matricapp.com/download.html"
CATALOG = Path(__file__).resolve().parents[1] / "references/catalog.json"
MAX_BYTES = 256 * 1024


class VersionParser(argparse.ArgumentParser):
    """Reserve exit 2 for an older Desktop installation."""

    def error(self, message):
        self.exit(1, f"ERROR: {message}\n")


def version(text):
    """Compare product versions numerically, excluding prerelease and file versions."""
    if not isinstance(text, str) or not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", text):
        raise ValueError("Use a three-part MATRIC Desktop version such as 2.9.40")
    return tuple(map(int, text.split(".")))


def catalog_version():
    """Identify the build used to export definitions, regardless of release channel."""
    data = json.loads(CATALOG.read_text(encoding="utf-8-sig"))
    build = data.get("matric_version") if isinstance(data, dict) else None
    try:
        version(build)
    except ValueError as error:
        raise ValueError("Missing or invalid matric_version in catalog.json. Refresh the skill catalog.") from error
    return build


def production_version(info):
    """Decode Desktop's current major/minor plus two-digit build encoding."""
    update = info.get("update") if isinstance(info, dict) else None
    if not isinstance(update, dict):
        raise ValueError("Production update information is missing update")
    major, minor, code = (update.get(key) for key in ("majorVersion", "minorVersion", "codeVersion"))
    if any(type(item) is not int or item < 0 for item in (major, minor, code)):
        raise ValueError("Production version fields must be nonnegative integers")
    prefix = str(major) + str(minor)
    encoded = str(code)
    if not encoded.startswith(prefix) or len(encoded) != len(prefix) + 2:
        raise ValueError("Production codeVersion does not match major/minor and two-digit build")
    return f"{major}.{minor}.{int(encoded[len(prefix):])}"


def read_update(stream):
    """Apply the same size, encoding and format checks to saved and live data."""
    def unique_fields(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("Duplicate field in production update information")
        return result

    def invalid_number(_):
        raise ValueError("Invalid JSON number in production update information")

    data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("Production update information is too large")
    try:
        info = json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique_fields, parse_constant=invalid_number)
        return production_version(info)
    except RecursionError as error:
        raise ValueError("Production update information is nested too deeply") from error


def fetch():
    """Only the fixed public URL is queried. No installed version or deck data is sent."""
    with urlopen(Request(UPDATE_URL, headers={"User-Agent": "matric-deck-skill"}), timeout=10) as response:
        return read_update(response)


def check(installed=None, *, minimum=None, offline=False, update_info=None):
    """Keep the live release, saved snapshot, catalog build and feature requirements distinct."""
    if offline and update_info is not None:
        raise ValueError("Choose either --offline or --update-info")
    current = version(installed) if installed is not None else None
    required = version(minimum) if minimum is not None else None
    catalog = catalog_version()
    build = version(catalog)
    production = None
    warnings = []
    if update_info is not None:
        with update_info.open("rb") as stream:
            production = read_update(stream)
        source = "saved"
        warnings.append("Saved production information may be out of date. Check the current release before updating.")
    elif offline:
        source = "offline"
    else:
        try:
            production = fetch()
            source = "live"
        except (OSError, HTTPException, ValueError) as error:
            source = "unavailable"
            warnings.append(f"The production release could not be verified ({type(error).__name__}).")

    target = version(production) if production else None
    older = current is not None and target is not None and current < target
    stale_catalog = target is not None and build < target
    minimum_met = current >= required if current is not None and required is not None else None

    if target is None:
        message = "Production version unknown. Continue authoring offline and check MATRIC Desktop before use."
    else:
        label = "The production feed" if source == "live" else "The saved snapshot"
        message = f"{label} lists MATRIC Desktop {production}."
        if current is None:
            message += " Check your installed Desktop version."
        elif older:
            message += f" Update MATRIC from {installed} using the official download page."
        else:
            message += f" MATRIC {installed} meets or exceeds this version."
        if stale_catalog:
            warnings.append(f"Refresh the skill catalog ({catalog}) before relying on newer definitions.")
        elif build > target:
            warnings.append(f"The catalog build ({catalog}) is newer. Verify any newer features on the target build.")

    if required is not None:
        message += f" The requested feature requires MATRIC Desktop {minimum} or later."
        if minimum_met is False:
            warnings.append(f"Installed Desktop {installed} is too old for this feature.")
        if target is not None and target < required:
            warnings.append(f"The listed production version {production} does not meet this requirement.")
        if build < required and not stale_catalog:
            warnings.append(f"Verify this feature against a newer catalog than {catalog}.")

    return {"catalog_version": catalog, "production_feed_version": production, "target_version": production,
            "installed_version": installed, "minimum_version": minimum, "minimum_met": minimum_met,
            "source": source, "latest_checked": source == "live", "update_required": older,
            "catalog_update_required": stale_catalog, "warning": " ".join(warnings) or None,
            "user_message": message, "download_url": DOWNLOAD_URL}


def main(argv=None):
    parser = VersionParser(description=__doc__)
    parser.add_argument("--installed", help="Confirmed MATRIC Desktop product version")
    parser.add_argument("--minimum", help="Independently verified Desktop requirement of the requested feature")
    parser.add_argument("--offline", action="store_true", help="Skip the feed and leave production unknown")
    parser.add_argument("--update-info", type=Path, help="Read a saved production update JSON file without networking")
    args = parser.parse_args(argv)
    try:
        report = check(**vars(args))
    except (OSError, ValueError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2))
    if report["catalog_update_required"]:
        return 3
    if report["update_required"]:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
