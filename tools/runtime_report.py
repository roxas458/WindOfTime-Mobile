"""Classify candidate runtime log errors without declaring a successful campaign."""
import argparse
import json
import re
from pathlib import Path

RULES = {
    "native_crash": r"fatal signal|SIGSEGV|SIGABRT|FATAL EXCEPTION",
    "loader": r"UnsatisfiedLinkError|dlopen failed|cannot locate symbol",
    "filesystem": r"cannot find file|can't find file|file not found|0 archives\b|no archives",
    "lua": r"lua error|lua runtime error|attempt to (?:call|index|perform)|script error",
    "graphics": r"EGL_BAD_[A-Z_]+|shader compilation failed|shader compile error|GL_OUT_OF_MEMORY|failed to compile shader",
    "memory": r"OutOfMemoryError|out of memory|low memory|trim-memory level=",
}

def analyze(text):
    hits = {key: [] for key in RULES}
    for number, line in enumerate(text.splitlines(), 1):
        for key, pattern in RULES.items():
            if re.search(pattern, line, re.I):
                hits[key].append({"line": number, "message": line[:500]})
    return {"counts": {key: len(rows) for key, rows in hits.items()},
            "examples": {key: rows[:10] for key, rows in hits.items()},
            "campaign_boot_verified": False,
            "note": "Pattern matches are diagnostic clues. Absence of errors does not establish a successful boot."}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    args = parser.parse_args()
    print(json.dumps(analyze(args.log.read_text(encoding="utf-8", errors="replace")), indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
