# WindOfTime-Mobile

Unofficial native Android adaptation of S.T.A.L.K.E.R.: Wind of Time 1.3. Maintained by roxas458.

**0.3.0-dev** — GLES/ANGLE configuration, safer touch settings, resource compatibility audit and ARM64 APK checks. Experimental; no validated campaign boot.

## Local build (Windows)

Git, Python 3.10+, JDK 17, Android SDK 34, NDK 27.0.12077973, CMake 3.22.1. Configure JAVA_HOME and ANDROID_HOME.

```powershell
.\scripts\Fetch-Engine.ps1
python -m unittest discover -s tests -v
.\scripts\Build-Android.ps1
python tools/audit_compatibility.py "C:\Games\Wind of Time" --output audit.json
python tools/prepare_mod.py "C:\Games\Wind of Time" "local-assets\cop"
```

If upgrading an already patched 0.2 checkout at the locked revision, skip Fetch-Engine.ps1: the patch tool accepts the prior known delta. For Linux with the same SDK components, run bash scripts/build-android.sh.

Copy the prepared cop folder including the marker to /storage/emulated/0/WindOfTime-Mobile/ on a test device. Do not copy into an existing installation. Mobile overlay installation is disabled until archive and mod script conflicts are reviewed. Keep native GLES as the default; ANGLE needs compatible libraries and driver support.

See [0.3.0 status](docs/0.3.0.md), [credits](AUTHORS.md), [notices](THIRD_PARTY_NOTICES.md). Original assets are user-supplied; upstream source redistribution is subject to license review.
