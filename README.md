# WindOfTime-Mobile

Unofficial native Android adaptation of S.T.A.L.K.E.R.: Wind of Time 1.3. Maintained by roxas458.

**0.2.0-dev** — experimental CoP-based launcher profile, protected mod assets, offline preparation and locked engine patch tooling. No working APK or campaign boot verified.

## Local build candidate (Windows)
Requirements: Git, Python 3.10+, JDK 17, Android SDK 34, NDK 27.0.12077973, CMake 3.22.1. Configure JAVA_HOME and ANDROID_HOME.

```powershell
.\scripts\Fetch-Engine.ps1
python -m unittest discover -s tests -v
python tools/apply_android_profile.py --check
python tools/apply_android_profile.py
.\scripts\Build-Android.ps1
python tools/prepare_mod.py "C:\Games\Wind of Time" "local-assets\cop"
```

Copy the prepared cop folder (including the hidden profile marker) to /storage/emulated/0/WindOfTime-Mobile/ on your test device. Do not copy into an existing installation. Select that base folder in the launcher. Android storage permissions are required. The experimental build deliberately avoids retail overlay installation; missing mobile scripts or shaders may prevent boot.

See [0.2.0 status](docs/0.2.0.md), [credits](AUTHORS.md), [third-party notices](THIRD_PARTY_NOTICES.md). Original game/mod files are user-supplied. Upstream code is acquired locally with licenses intact; redistribution remains subject to license review.
