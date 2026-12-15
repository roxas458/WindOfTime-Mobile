"""Prepare a separate, local Android test profile without modifying the source."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import tempfile

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = re.compile(r"\.(?:db[0-9a-z]*|xdb[0-9a-z]*)$", re.I)
DATA_DIRS = {"gamedata", "levels", "resources", "localization", "patches", "mp"}
ALIAS = re.compile(r"^\s*(\$[^$]+\$)\s*=", re.M)

def merge_config(original, template):
    # Latin-1 is a byte-preserving mapping; retain existing Cyrillic encodings.
    text = original.decode("latin-1")
    baseline = template.decode("latin-1")
    present = {key.lower() for key in ALIAS.findall(text)}
    if len(present) != len(ALIAS.findall(text)):
        raise ValueError("Duplicate filesystem aliases; review fsgame.ltx manually")
    required = {"$app_data_root$", "$game_data$"}
    if not required <= present:
        raise ValueError("Custom fsgame.ltx lacks required root aliases")
    # Reject drive-letter, UNC and parent-relative paths in active lines.
    for line in text.splitlines():
        active = line.split(";", 1)[0]
        if re.search(r"(?:[A-Za-z]:[\\/]|\\\\|\.\.[\\/])", active):
            raise ValueError("Nonportable filesystem path; review fsgame.ltx manually")
    # Keep saves and logs within the copied profile, not an external appdata folder.
    for line in text.splitlines():
        if re.match(r"^\s*\$app_data_root\$\s*=", line, re.I):
            parts = line.split("=", 1)[1].split(";")[0].split("|")
            if len(parts) < 3 or parts[2].strip().lower() != "$fs_root$":
                raise ValueError("Appdata root must be relative to $fs_root$")
            if len(parts) > 3 and parts[3].strip().startswith(("/", "\\")):
                raise ValueError("Absolute appdata path is not portable")
    additions = [line for line in baseline.splitlines()
                 if (match := ALIAS.match(line)) and match.group(1).lower() not in present]
    return (text.rstrip("\r\n") + "\n" + "\n".join(additions) + "\n").encode("latin-1")

def prepare(source, destination, template):
    source, destination = source.resolve(), destination.resolve()
    if not source.is_dir() or destination.exists() or destination == source or source in destination.parents:
        raise ValueError("Use an existing mod installation and a new destination outside it")
    candidates = []
    for entry in source.iterdir():
        if entry.is_symlink():
            raise ValueError(f"Symbolic link in source root: {entry.name}")
        if entry.is_dir() and entry.name.lower() in DATA_DIRS:
            candidates.extend(p for p in entry.rglob("*") if p.is_file() or p.is_symlink())
        elif entry.is_file() and ARCHIVE.search(entry.name) and entry.name.casefold() != "thumbs.db":
            candidates.append(entry)
    seen, archives, scripts, configs = {}, 0, 0, 0
    for p in candidates:
        relative = p.relative_to(source)
        if p.is_symlink() or any(parent.is_symlink() for parent in p.parents if parent != source and source in parent.parents):
            raise ValueError(f"Symbolic link in mod data: {relative}")
        key = relative.as_posix().casefold()
        for i in range(1, len(relative.parts)+1):
            prefix = Path(*relative.parts[:i]).as_posix()
            previous = seen.setdefault(prefix.casefold(), prefix)
            if previous != prefix:
                raise ValueError(f"Case collision: {previous} / {prefix}")
        if relative.parts[0].lower() in DATA_DIRS and relative.parts[0] != relative.parts[0].lower():
            raise ValueError(f"Noncanonical resource directory: {relative.parts[0]}")
        archives += bool(ARCHIVE.search(p.name))
        scripts += p.suffix.lower() == ".script"
        configs += p.suffix.lower() == ".ltx"
    if not archives:
        raise ValueError("No candidate game archives found; verify your full installation")
    if any(p.stat().st_size == 0 for p in candidates if ARCHIVE.search(p.name)):
        raise ValueError("Empty archive detected")
    fs = source / "fsgame.ltx"
    if fs.is_symlink():
        raise ValueError("Symbolic link in filesystem configuration")
    baseline = template.read_bytes()
    config = merge_config(fs.read_bytes(), baseline) if fs.is_file() else baseline
    destination.parent.mkdir(parents=True, exist_ok=True)
    required_bytes = sum(p.stat().st_size for p in candidates) + len(config)
    if shutil.disk_usage(destination.parent).free < required_bytes:
        raise ValueError("Insufficient free space for the copied profile")
    with tempfile.TemporaryDirectory(prefix=".wot-stage-", dir=destination.parent) as tmp:
        staged = Path(tmp) / "profile"
        staged.mkdir()
        for p in candidates:
            target = staged / p.relative_to(source)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, target)
        (staged / "fsgame.ltx").write_bytes(config)
        info = {"profile": "wind-of-time", "archives": archives, "loose_scripts": scripts,
                "loose_ltx": configs, "files": len(candidates), "archive_format_validated": False}
        (staged / ".windof-time-profile").write_text(json.dumps(info, indent=2), encoding="utf-8")
        if destination.exists():
            raise ValueError("Destination appeared during staging")
        os.rename(staged, destination)
    return info

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--template", type=Path, default=ROOT / "upstream/openxray-android/res/cop/fsgame.ltx")
    args = parser.parse_args()
    print(json.dumps(prepare(args.source, args.destination, args.template), indent=2))

if __name__ == "__main__":
    main()
