"""Apply a small, revision-locked source delta to the local upstream checkout."""
import argparse
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine", type=Path, default=ROOT / "upstream/openxray-android")
    parser.add_argument("--check", action="store_true", help="Validate without writing")
    args = parser.parse_args()
    lock = json.loads((ROOT / "engine.lock.json").read_text())
    actual = subprocess.check_output(["git", "-C", str(args.engine), "rev-parse", "HEAD"], text=True).strip()
    if actual != lock["revision"]:
        raise SystemExit("Engine HEAD does not match lock file")
    changes = json.loads((ROOT / "compatibility/android-patches.json").read_text())
    previous = json.loads((ROOT / "compatibility/android-patches-0.2.json").read_text())
    previous3 = json.loads((ROOT / "compatibility/android-patches-0.3.json").read_text())
    previous4 = json.loads((ROOT / "compatibility/android-patches-0.4.json").read_text())
    previous41 = json.loads((ROOT / "compatibility/android-patches-0.4.1.json").read_text())
    previous42 = json.loads((ROOT / "compatibility/android-patches-0.4.2.json").read_text())
    previous43 = json.loads((ROOT / "compatibility/android-patches-0.4.3.json").read_text())
    previous44 = json.loads((ROOT / "compatibility/android-patches-0.4.4.json").read_text())
    dependency = json.loads((ROOT / "compatibility/gamespy-android.json").read_text())
    sub = args.engine / dependency["path"]
    subhead = subprocess.check_output(["git", "-C", str(sub), "rev-parse", "HEAD"], text=True).strip()
    if subhead != dependency["revision"]:
        raise SystemExit("GameSpy HEAD does not match pinned revision")
    entries = [(args.engine, actual, relative, pairs, [previous.get(relative, []), previous3.get(relative, []), previous4.get(relative, []), previous41.get(relative, []), previous42.get(relative, []), previous43.get(relative, []), previous44.get(relative, [])])
               for relative, pairs in changes.items()]
    entries.extend((sub, subhead, relative, pairs, [])
                   for relative, pairs in dependency["patches"].items())
    pending = []
    for checkout, revision, relative, pairs, prior_pairs in entries:
        path = checkout / relative
        original = subprocess.check_output(["git", "-C", str(checkout), "show", f"{revision}:{relative}"]).decode("utf-8").replace("\r\n", "\n")
        current = path.read_text(encoding="utf-8")
        patched = original
        for old, new in pairs:
            if patched.count(old) != 1:
                raise SystemExit(f"Ambiguous source anchor: {relative}")
            patched = patched.replace(old, new, 1)
        if current == patched:
            continue
        known = [original]
        for prior_delta in prior_pairs:
            prior = original
            for old, new in prior_delta:
                if prior.count(old) != 1:
                    raise SystemExit(f"Ambiguous previous source anchor: {relative}")
                prior = prior.replace(old, new, 1)
            known.append(prior)
        if current not in known:
            raise SystemExit(f"Unrecognized local modifications: {relative}")
        pending.append((path, patched))
    if not args.check:
        for path, content in pending:
            path.write_bytes(content.encode("utf-8"))
    print(f"{len(pending)} files {'validated' if args.check else 'updated'}; {len(entries)-len(pending)} already patched")

if __name__ == "__main__":
    main()
