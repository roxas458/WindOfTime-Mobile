"""Read-only audit of loose UI XML files; no layout rewriting."""
import argparse
import json
import math
from pathlib import Path
import re
import xml.etree.ElementTree as ET

MAX_XML = 2 * 1024 * 1024
BASE_WIDTH, BASE_HEIGHT = 1024, 768

def inspect_xml(path):
    if path.stat().st_size > MAX_XML:
        return {"status": "size-limit", "issues": []}
    raw = path.read_bytes()
    # X-Ray XML may be preprocessed, have multiple roots or use legacy encodings.
    if re.search(rb"#\s*include\b|<!DOCTYPE|<!ENTITY", raw, re.I):
        return {"status": "requires-engine-preprocessing", "issues": []}
    try:
        root = ET.fromstring(raw)
    except (ET.ParseError, LookupError, ValueError):
        return {"status": "requires-engine-parser-review", "issues": []}
    issues = []
    for node in root.iter():
        values = {}
        for key in ("x", "y", "width", "height"):
            if key not in node.attrib:
                continue
            try:
                value = float(node.attrib[key])
                if not math.isfinite(value):
                    raise ValueError()
                values[key] = value
            except ValueError:
                issues.append({"node": node.tag, "attribute": key, "reason": "non-finite or nonnumeric geometry"})
        for key in ("width", "height"):
            if values.get(key, 0) < 0:
                issues.append({"node": node.tag, "attribute": key, "reason": "negative dimension; review engine semantics"})
        # Local child coordinates are not global; oversized windows are hints only.
        if values.get("width", 0) > BASE_WIDTH or values.get("height", 0) > BASE_HEIGHT:
            issues.append({"node": node.tag, "reason": "dimension exceeds reference canvas; may be intentional"})
    return {"status": "parsed", "issues": issues}

def inspect(root):
    root = root.resolve()
    if not root.is_dir():
        raise ValueError("Provide the original mod directory")
    entries = []
    for path in sorted(root.rglob("*")):
        if path.is_symlink() or not path.is_file() or path.suffix.lower() != ".xml":
            continue
        rel = path.relative_to(root)
        if "ui" not in [part.lower() for part in rel.parts[:-1]]:
            continue
        entries.append({"path": rel.as_posix(), **inspect_xml(path)})
    names = {entry["path"].casefold() for entry in entries}
    for entry in entries:
        name = entry["path"]
        if not name.lower().endswith("_16.xml"):
            entry["widescreen_loose_variant"] = (name[:-4] + "_16.xml").casefold() in names
    return {"layouts": entries, "campaign_verified": False, "archive_contents_inspected": False,
            "note": "Geometry warnings use local XML attributes, not rendered bounds. Includes and archived layouts need engine validation."}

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
