#!/usr/bin/env python3
"""Build a versioned, reproducible MATRIC skill ZIP and its SHA-256 checksum."""
import argparse
import hashlib
import re
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/matric-decks"
MANIFEST = ROOT / "tools/skill-payload.txt"


def payload_files():
    """Select explicitly maintained portable files without collecting unrelated local work."""
    names = [line.strip() for line in MANIFEST.read_text(encoding="utf-8").splitlines()
             if line.strip() and not line.lstrip().startswith("#")]
    if len(set(name.casefold() for name in names)) != len(names):
        raise ValueError("Duplicate skill payload manifest entry")
    if not {"SKILL.md", "LICENSE.txt"}.issubset(names):
        raise ValueError("Skill payload manifest must include SKILL.md and LICENSE.txt")
    paths = []
    for name in names:
        relative = PurePosixPath(name)
        if "\\" in name or ":" in name or relative.is_absolute() or any(part in ("", ".", "..") for part in name.split("/")):
            raise ValueError("Skill payload manifest paths must stay inside the skill")
        path = SKILL.joinpath(*relative.parts)
        if path.is_symlink() or any((SKILL / parent).is_symlink() for parent in relative.parents):
            raise ValueError("Linked skill resources cannot be distributed")
        if not path.is_file() or SKILL.resolve() not in path.resolve().parents:
            raise ValueError("Missing or invalid skill payload file: " + name)
        paths.append(path)
    return sorted(paths)


def package(output_directory):
    """Package only the portable skill payload; refuse to overwrite release artifacts."""
    version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+(?:-[a-zA-Z0-9.-]+)?", version):
        raise ValueError("VERSION must contain a semantic version")
    if (ROOT / "LICENSE").read_bytes() != (SKILL / "LICENSE.txt").read_bytes():
        raise ValueError("Repository and installable skill licenses differ")
    paths = payload_files()
    output_directory = Path(output_directory).resolve()
    if output_directory == SKILL.resolve() or SKILL.resolve() in output_directory.parents:
        raise ValueError("Release output must be outside the installable skill folder")
    output_directory.mkdir(parents=True, exist_ok=True)
    archive = output_directory / ("matric-decks-" + version + ".zip")
    checksum = archive.with_suffix(".zip.sha256")
    if archive.exists() or checksum.exists():
        raise FileExistsError("Release artifacts already exist; choose a new version or output directory")
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED) as zipped:
        for path in paths:
            entry = zipfile.ZipInfo((Path(SKILL.name) / path.relative_to(SKILL)).as_posix(), date_time=(1980, 1, 1, 0, 0, 0))
            entry.compress_type = zipfile.ZIP_DEFLATED
            entry.external_attr = 0o100644 << 16
            zipped.writestr(entry, path.read_bytes())
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    with checksum.open("x", encoding="ascii", newline="\n") as output:
        output.write(digest + "  " + archive.name + "\n")
    return archive, checksum


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    for artifact in package(args.output_dir):
        print(artifact)
