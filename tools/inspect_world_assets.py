"""Read-only checks for loose level files, DDS headers, and model chunk bounds."""
import argparse
import json
from pathlib import Path
import struct

MAX_CHUNKS = 100000

def inspect_dds(path):
    with path.open("rb") as stream:
        header = stream.read(148)
    size = path.stat().st_size
    if len(header) < 128 or header[:4] != b"DDS ":
        return {"issue": "missing or truncated DDS header"}
    header_size, _, height, width, _, depth, mipmaps = struct.unpack_from("<7I", header, 4)
    if header_size != 124 or struct.unpack_from("<I", header, 76)[0] != 32:
        return {"issue": "invalid header size"}
    if not width or not height:
        return {"issue": "invalid dimensions"}
    fourcc = header[84:88]
    data_offset = 148 if fourcc == b"DX10" else 128
    issue = None if size > data_offset else "missing or truncated texture payload"
    levels = max(1, mipmaps)
    if levels > max(width, height, depth).bit_length():
        issue = "mip count exceeds dimension-derived limit"
    return {"width": width, "height": height, "mipmaps": levels,
            "fourcc": fourcc.decode("ascii", errors="replace"),
            "file_bytes": size, "issue": issue, "payload_decoded": False}

def inspect_model(path):
    size = path.stat().st_size
    offset = count = 0
    issue = None
    with path.open("rb") as stream:
        while offset < size:
            if count >= MAX_CHUNKS:
                issue = "chunk scan limit reached"
                break
            raw = stream.read(8)
            if len(raw) != 8:
                issue = "truncated chunk header"
                break
            _, length = struct.unpack("<II", raw)
            if length > size - offset - 8:
                issue = "chunk exceeds file bounds"
                break
            offset += 8 + length
            count += 1
            stream.seek(offset)
    return {"file_bytes": size, "chunks": count,
            "issue": issue or ("empty model file" if not count else None),
            "contents_decoded": False}

def inspect(root):
    root = root.resolve()
    if not root.is_dir():
        raise ValueError("Expected a mod directory")
    result = {"levels": [], "textures": [], "models": [],
              "campaign_verified": False, "archive_contents_inspected": False}
    for path in sorted(root.rglob("*")):
        if path.is_symlink() or not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        ext = path.suffix.lower()
        if ext == ".dds":
            result["textures"].append({"path": rel, **inspect_dds(path)})
        elif ext in {".ogf", ".omf"}:
            result["models"].append({"path": rel, **inspect_model(path)})
        elif path.name == "level.ltx" and "levels" in path.relative_to(root).parts:
            result["levels"].append({"path": rel,
                 "geometry_loose": (path.parent / "level").is_file(),
                 "collision_loose": (path.parent / "level.cform").is_file(),
                 "note": "Missing loose geometry or collision data may be in an archive."})
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mod", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(inspect(args.mod), out, indent=2, ensure_ascii=False)
        out.write("\n")

if __name__ == "__main__":
    main()
