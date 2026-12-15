# WindOfTime-Mobile

Unofficial native Android adaptation of S.T.A.L.K.E.R.: Wind of Time 1.3. Maintained by roxas458.

**0.4.0-dev** — runtime validation candidate. Previous 0.3 build succeeded with 27 ARM64 libraries; 0.4 compilation and real campaign boot require validation.

## Build locally (Windows)
Git, Python 3.10+, JDK 17, Android SDK 34, NDK 27.0.12077973, CMake 3.22.1. Configure JAVA_HOME and ANDROID_HOME.

```powershell
.\scripts\Fetch-Engine.ps1
python -m unittest discover -s tests -v
.\scripts\Build-Android.ps1
python tools/audit_compatibility.py "C:\Games\Wind of Time" --output audit.json
python tools/prepare_mod.py "C:\Games\Wind of Time" "local-assets\cop"
```

For an existing patched checkout at the locked revision, skip Fetch-Engine.ps1. Linux: bash scripts/build-android.sh. Debug APK output: upstream/openxray-android/android/app/build/outputs/apk/debug/app-debug.apk.

Copy the prepared cop folder including the marker to /storage/emulated/0/WindOfTime-Mobile/ on a test device. Do not overwrite an existing installation. Mobile overlay installation remains disabled until resource conflicts are reviewed. Native GLES is the default.

CI reports APK alignment and signature verification. Public APK artifact upload is opt-in via manual workflow dispatch only after redistribution rights have been reviewed.

See [0.4.0 status and validation](docs/0.4.0.md), [credits](AUTHORS.md), [notices](THIRD_PARTY_NOTICES.md). Original assets are user-supplied; upstream source redistribution is subject to license review.
