"""Read-only preflight of user-supplied X-Ray game data. No archive extraction."""
import argparse
from collections import Counter
import json
from pathlib import Path, PurePosixPath
import re
import struct

ARCHIVE = re.compile(r"\.(?:db[0-9a-z]*|xdb[0-9a-z]*)$", re.I)
INCLUDE = re.compile(r'^\s*#\s*include\s+"([^"]+)"', re.M)
LUA_IMPORT = re.compile(r'\b(?:require|dofile|loadfile)\s*\(?\s*["\']([^"\']+)["\']')
LUA_EVENTS = re.compile(r'\bfunction\s+((?:[A-Za-z_][\w.:]*)?(?:callback|on_game_start|on_game_load|on_game_save|on_register|on_unregister)[\w.:]*)\s*\(', re.I)
MAX_TEXT = 2 * 1024 * 1024
MAX_CHUNKS = 100000

def inspect_archive(path):
    size = path.stat().st_size
    chunks = []
    error = None
    with path.open("rb") as stream:
        offset = 0
        while offset < size:
            if len(chunks) >= MAX_CHUNKS:
                error = "chunk scan limit reached"
                break
            header = stream.read(8)
            if len(header) != 8:
                error = "truncated chunk header"
                break
            kind, length = struct.unpack("<II", header)
            if length > size - offset - 8:
                error = "chunk exceeds archive bounds"
                break
            chunks.append(kind & 0x7fffffff)
            offset += 8 + length
            stream.seek(offset)
    return {"size": size, "chunks": len(chunks), "directory_chunk": 1 in chunks,
            "structural_issue": error or ("no directory chunk" if 1 not in chunks else None),
            "contents_verified": False}

def resolve_reference(index, base, ref):
    ref = ref.replace("\\", "/")
    if ref.startswith("/") or re.match(r"^[A-Za-z]:", ref):
        return "nonportable"
    parts = list(PurePosixPath(base).parts)
    for part in ref.split("/"):
        if part in ("", "."):
            continue
        if part == "..":
            if not parts:
                return "nonportable"
            parts.pop()
        else:
            parts.append(part)
    candidate = "/".join(parts)
    found = index.get(candidate.casefold())
    if found is None:
        return "unknown-possibly-archived"
    return "exact" if found == candidate else "case-mismatch"

def inspect(root):
    if not root.is_dir():
        raise ValueError("Provide the original mod directory")
    index = {}
    files = []
    collisions = []
    for path in sorted(root.rglob("*")):
        if path.is_symlink() or not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        key = rel.casefold()
        if key in index:
            collisions.append([index[key], rel])
        index[key] = rel
        files.append((path, rel))
    archives, includes, imports, models, textures, events, shaders = [], [], [], [], [], [], []
    counts = Counter()
    for path, rel in files:
        ext = path.suffix.lower()
        counts[ext] += 1
        if ARCHIVE.search(path.name) and path.name.casefold() != "thumbs.db":
            archives.append({"path": rel, **inspect_archive(path)})
        if ext == ".dds":
            with path.open("rb") as stream:
                header = stream.read(128)
            valid = len(header) >= 128 and header[:4] == b"DDS " and struct.unpack_from("<I", header, 4)[0] == 124
            textures.append({"path": rel, "header_ok": valid})
        if ext in {".ogf", ".omf"}:
            models.append({"path": rel, "nonempty": path.stat().st_size > 0})
        if ext not in {".ltx", ".xml", ".script", ".lua", ".glsl", ".vert", ".frag", ".vs", ".ps", ".h", ".s"} or path.stat().st_size > MAX_TEXT:
            continue
        content = path.read_bytes().decode("latin-1")
        parent = str(PurePosixPath(rel).parent)
        if ext in {".ltx", ".glsl", ".vert", ".frag", ".vs", ".ps", ".h", ".s"}:
            for ref in INCLUDE.findall(content):
                includes.append({"file": rel, "ref": ref, "status": resolve_reference(index, parent, ref)})
        if ext in {".script", ".lua"}:
            for ref in LUA_IMPORT.findall(content):
                # require may name a Lua module rather than a literal filename.
                imports.append({"file": rel, "reference": ref, "status": "manual-review"})
            for name in LUA_EVENTS.findall(content):
                events.append({"file": rel, "candidate": name})
        if "gamedata/shaders/" in rel.casefold() and re.search(r"\b(?:SV_Position|SV_Target\d*|Texture2D|SamplerState|cbuffer)\b", content):
            shaders.append(rel)
    return {"file_counts": dict(counts), "case_collisions": collisions, "archives": archives,
            "include_references": includes, "lua_import_candidates": imports,
            "lua_event_candidates": events, "dds_headers": textures, "model_candidates": models,
            "shader_review": shaders, "ui_xml_count": sum(1 for _, r in files if r.lower().endswith(".xml") and "/ui/" in r.lower()),
            "campaign_verified": False,
            "note": "Loose-file heuristics only; no Lua execution, shader compilation, model decoding or archive directory extraction."}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mod", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = inspect(args.mod)
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(report, out, indent=2, ensure_ascii=False)
        out.write("\n")

if __name__ == "__main__":
    main()
