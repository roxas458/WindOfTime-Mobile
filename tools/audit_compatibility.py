"""Read-only inventory of mobile overlay candidates and mod resources."""
import argparse
import hashlib
import json
from pathlib import Path
import re
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = re.compile(r"\.(?:db[0-9a-z]*|xdb[0-9a-z]*)$", re.I)
SHADERS = {".vs", ".ps", ".gs", ".cs", ".hs", ".ds", ".s", ".h", ".glsl", ".vert", ".frag"}
DX_MARKERS = re.compile(rb"\b(?:Texture2D|SamplerState|SV_Position|SV_Target[0-9]*|cbuffer|tex2D)\b")
MAX_SCAN = 2 * 1024 * 1024

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def inventory(mod, overlay):
    if not mod.is_dir() or not overlay.is_dir():
        raise ValueError("Both mod installation and upstream overlay directories must exist")
    loose = {}
    collisions = []
    archives = []
    shader_flags = []
    script_counts = Counter()
    for path in sorted(mod.rglob("*")):
        if path.is_symlink() or not path.is_file():
            continue
        rel = path.relative_to(mod).as_posix()
        if ARCHIVE.search(path.name):
            with path.open("rb") as stream:
                prefix = stream.read(16)
            archives.append({"path": rel, "size": path.stat().st_size,
                             "prefix_hex": prefix.hex(), "format_verified": False})
        key = rel.casefold()
        if key in loose:
            collisions.append([loose[key].relative_to(mod).as_posix(), rel])
        loose[key] = path
        if key.startswith("gamedata/shaders/") and path.suffix.lower() in SHADERS:
            if path.stat().st_size <= MAX_SCAN and DX_MARKERS.search(path.read_bytes()):
                shader_flags.append(rel)
        if key.startswith("gamedata/scripts/") and path.suffix.lower() == ".script":
            script_counts["loose"] += 1
            if path.stat().st_size == 0:
                script_counts["empty"] += 1
    candidates = []
    for path in sorted(overlay.rglob("*")):
        if path.is_symlink() or not path.is_file():
            continue
        rel = "gamedata/" + path.relative_to(overlay).as_posix()
        existing = loose.get(rel.casefold())
        new_hash = digest(path)
        old_hash = digest(existing) if existing else None
        state = ("identical-loose" if new_hash == old_hash else
                 "conflicting-loose" if existing else "unknown-archived-content")
        candidates.append({"path": rel, "state": state,
                           "upstream_sha256": new_hash, "mod_loose_sha256": old_hash})
    return {"archives": archives, "loose_script_counts": dict(script_counts),
            "case_collisions": collisions, "possible_directx_shaders": shader_flags,
            "overlay_counts": dict(Counter(x["state"] for x in candidates)),
            "overlay_candidates": candidates,
            "archive_contents_inspected": False,
            "notes": ["No automatic overlay changes. Absent loose files may exist in archives.",
                      "Shader tokens are heuristics, not compilation results. Lua events require runtime tests."]}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mod", type=Path)
    parser.add_argument("--overlay", type=Path, default=ROOT / "upstream/openxray-android/res/cop/gamedata")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    report = json.dumps(inventory(args.mod, args.overlay), indent=2, ensure_ascii=False)
    if args.output:
        # Refuse overwrites, including existing game files.
        with args.output.open("x", encoding="utf-8") as out:
            out.write(report + "\n")
    else:
        print(report)

if __name__ == "__main__":
    main()
