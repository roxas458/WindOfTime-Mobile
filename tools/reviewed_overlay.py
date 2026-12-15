"""Apply individually reviewed resource replacements to a disposable copied profile.

Only existing loose files can be replaced. Both old and new SHA-256 values
must match the explicit review manifest. No automatic archive shadowing.
"""
import argparse
import hashlib
import json
from pathlib import Path, PurePosixPath
import os
import re
import tempfile

ALLOWED = {".script", ".lua", ".ltx", ".xml", ".glsl", ".vert", ".frag", ".vs", ".ps", ".h", ".s"}
SHA = re.compile(r"[a-f0-9]{64}")

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def safe_file(root, name):
    if not isinstance(name, str) or "\\" in name or ":" in name:
        raise ValueError("Expected relative POSIX resource path")
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise ValueError("Unsafe resource path")
    target = root
    for part in path.parts:
        target = target / part
        if target.is_symlink():
            raise ValueError(f"Symbolic link: {name}")
    if not target.is_file() or not target.resolve().is_relative_to(root.resolve()):
        raise ValueError(f"Missing loose resource: {name}")
    return target

def plan(profile, overlay, manifest):
    profile, overlay = profile.resolve(), overlay.resolve()
    if not (profile / ".windof-time-profile").is_file() or profile == overlay:
        raise ValueError("Use a prepared disposable profile and a separate overlay")
    if profile in overlay.parents or overlay in profile.parents:
        raise ValueError("Profile and overlay must not overlap")
    items, seen = [], set()
    for entry in manifest["replacements"]:
        name = entry["path"]
        if not name.startswith("gamedata/") or PurePosixPath(name).suffix.lower() not in ALLOWED:
            raise ValueError(f"Unsupported resource: {name}")
        key = name.casefold()
        if key in seen:
            raise ValueError(f"Duplicate resource: {name}")
        seen.add(key)
        target = safe_file(profile, name)
        replacement = safe_file(overlay, name.removeprefix("gamedata/"))
        if not all(SHA.fullmatch(entry[k]) for k in ("before_sha256", "after_sha256")):
            raise ValueError(f"Invalid digest: {name}")
        if digest(target) != entry["before_sha256"] or digest(replacement) != entry["after_sha256"]:
            raise ValueError(f"Hash mismatch: {name}")
        if not entry.get("review_note", "").strip():
            raise ValueError(f"Missing explicit review note: {name}")
        items.append((target, replacement, entry))
    return items

def apply(profile, overlay, manifest, write=False):
    items = plan(profile, overlay, manifest)
    if write:
        # Stage each replacement and recheck both inputs before atomic rename.
        # This is per-file atomic, not a transaction across the entire manifest.
        for target, replacement, entry in items:
            with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as out:
                temp = Path(out.name)
                try:
                    with replacement.open("rb") as src:
                        for chunk in iter(lambda: src.read(1024 * 1024), b""):
                            out.write(chunk)
                except BaseException:
                    out.close()
                    temp.unlink(missing_ok=True)
                    raise
            try:
                if digest(temp) != entry["after_sha256"] or digest(target) != entry["before_sha256"]:
                    raise ValueError(f"Resource changed during staging: {entry['path']}")
                os.replace(temp, target)
            finally:
                temp.unlink(missing_ok=True)
    return {"reviewed_files": len(items), "applied": write,
            "campaign_verified": False, "paths": [entry["path"] for _, _, entry in items]}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("profile", type=Path)
    parser.add_argument("overlay", type=Path)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--apply", action="store_true", help="Modify disposable profile only")
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    print(json.dumps(apply(args.profile, args.overlay, manifest, args.apply), indent=2))

if __name__ == "__main__":
    main()
