"""Verify native ARM64 ELF headers and report 16 KiB alignment in a built APK."""
import argparse
import json
import struct
import zipfile
from pathlib import Path

REQUIRED = {"libxrCore.so", "libxrEngine.so", "libxrGame.so", "libxrRender_GL.so"}

def inspect_elf(data):
    if len(data) < 64 or data[:6] != b"\x7fELF\x02\x01":
        raise ValueError("Expected little-endian ELF64")
    if struct.unpack_from("<H", data, 18)[0] != 183:
        raise ValueError("Expected AArch64 machine type")
    phoff = struct.unpack_from("<Q", data, 32)[0]
    entsize, count = struct.unpack_from("<HH", data, 54)
    if entsize < 56 or not count or phoff + entsize * count > len(data):
        raise ValueError("Invalid program header table")
    aligns = []
    for i in range(count):
        off = phoff + i * entsize
        kind = struct.unpack_from("<I", data, off)[0]
        if kind == 1:
            file_offset, vaddr, _, file_size, mem_size, alignment = struct.unpack_from("<6Q", data, off + 8)
            if file_size > mem_size or file_offset > len(data) or file_size > len(data) - file_offset:
                raise ValueError("Invalid PT_LOAD file bounds")
            if alignment > 1 and (alignment & (alignment - 1) or file_offset % alignment != vaddr % alignment):
                raise ValueError("Invalid PT_LOAD alignment")
            aligns.append(alignment)
    if not aligns:
        raise ValueError("No PT_LOAD segment")
    return min(aligns)

def verify(apk):
    with zipfile.ZipFile(apk) as z:
        names = z.namelist()
        if len(set(names)) != len(names):
            raise ValueError("Duplicate APK entries")
        if "AndroidManifest.xml" not in names:
            raise ValueError("Missing AndroidManifest.xml")
        libs = [n for n in names if n.startswith("lib/") and n.endswith(".so")]
        if not libs or any(not n.startswith("lib/arm64-v8a/") for n in libs):
            raise ValueError("Expected ARM64-only native libraries")
        missing = REQUIRED - {Path(n).name for n in libs}
        if missing:
            raise ValueError("Missing engine libraries: " + ", ".join(sorted(missing)))
        align = {Path(n).name: inspect_elf(z.read(n)) for n in libs}
    return {"abi": "arm64-v8a", "native_libraries": len(align),
            "min_pt_load_alignment": align,
            "below_16k": sorted(n for n, a in align.items() if a < 16384)}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("apk", type=Path)
    parser.add_argument("--strict-16k", action="store_true")
    args = parser.parse_args()
    result = verify(args.apk)
    print(json.dumps(result, indent=2))
    if args.strict_16k and result["below_16k"]:
        raise SystemExit("Native libraries below 16 KiB alignment")

if __name__ == "__main__":
    main()
