"""Copy a verified debug APK to a versioned distribution filename."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess

APP_ID = "org.windof.mobile"
VERSION = re.compile(r"([0-9]+\.[0-9]+\.[0-9]+)(?:-dev)?")

def candidate(directory):
    data = json.loads((directory / "output-metadata.json").read_text(encoding="utf-8"))
    if data.get("applicationId") != APP_ID or data.get("variantName") != "debug":
        raise ValueError("Unexpected Gradle application or variant")
    elements = data.get("elements", [])
    if len(elements) != 1:
        raise ValueError("Expected one unsplit debug APK")
    entry = elements[0]
    version = VERSION.fullmatch(entry.get("versionName", ""))
    code = entry.get("versionCode")
    if version is None or type(code) is not int or code < 1:
        raise ValueError("Invalid version metadata")
    if entry.get("outputFile") != "app-debug.apk" or entry.get("filters"):
        raise ValueError("Unexpected APK output")
    apk = directory / "app-debug.apk"
    if not apk.is_file() or apk.is_symlink():
        raise ValueError("Missing APK")
    return apk, entry, f"WindOfTime-Mobile-{version.group(1)}-arm64.apk"

def check_badging(badging, entry):
    package = re.search(r"^package: name='([^']+)' versionCode='([^']+)' versionName='([^']+)'", badging, re.M)
    if package is None or package.groups() != (APP_ID, str(entry["versionCode"]), entry["versionName"]):
        raise ValueError("APK package/version differs from Gradle metadata")

def stage(directory, destination, aapt):
    apk, entry, name = candidate(directory)
    badging = subprocess.check_output([str(aapt), "dump", "badging", str(apk)],
                                      encoding="utf-8", errors="replace")
    check_badging(badging, entry)
    destination.mkdir(parents=True, exist_ok=True)
    target = destination / name
    # Copy without altering the APK bytes or its signature.
    shutil.copyfile(apk, target)
    return target

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--aapt", type=Path, required=True)
    args = parser.parse_args()
    print(stage(args.directory, args.destination, args.aapt))

if __name__ == "__main__":
    main()
