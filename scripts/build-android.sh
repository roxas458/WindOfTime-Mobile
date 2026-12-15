#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$root"
mapfile -t pin < <(python3 -c 'import json; d=json.load(open("engine.lock.json")); print(d["repository"]); print(d["revision"])')
engine="$root/upstream/openxray-android"
if [[ ! -d "$engine/.git" ]]; then
  mkdir -p "$root/upstream"
  git clone --no-checkout "${pin[0]}" "$engine"
  git -C "$engine" checkout --detach "${pin[1]}"
fi
[[ "$(git -C "$engine" remote get-url origin)" == "${pin[0]}" ]]
[[ "$(git -C "$engine" rev-parse HEAD)" == "${pin[1]}" ]]
git -C "$engine" submodule update --init --recursive
python3 tools/apply_android_profile.py --check
python3 tools/apply_android_profile.py
cd "$engine/android"
bash ./gradlew :app:assembleDebug -POXR_GITHUB_TOKEN= -POXR_GITHUB_REPO=roxas458/WindOfTime-Mobile --no-daemon
apk="$engine/android/app/build/outputs/apk/debug/app-debug.apk"
python3 "$root/tools/verify_apk.py" "$apk" --strict-16k
sdk="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-}}"
test -n "$sdk"
"$sdk/build-tools/34.0.0/apksigner" verify --verbose "$apk"
named_apk="$(python3 "$root/tools/stage_apk.py" "$(dirname "$apk")" "$root/build/apk" --aapt "$sdk/build-tools/34.0.0/aapt")"
sha256sum "$named_apk"
