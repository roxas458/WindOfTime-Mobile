# WindOfTime-Mobile

Unofficial native Android adaptation of S.T.A.L.K.E.R.: Wind of Time 1.3. Maintained by roxas458.

**0.6.2-dev** — on-device game asset preparation, portable profile configuration and progress reporting. [0.6.0 ARM64 validation succeeded](https://github.com/roxas458/WindOfTime-Mobile/actions/runs/49579810772); APK upload was skipped. No campaign boot or device installation verified.

**Automatic builds are disabled.** GitHub Actions is manual-only.

## Local build (Windows)
Git, Python 3.10+, JDK 17, Android SDK 34, NDK 27.0.12077973, CMake 3.22.1. Configure JAVA_HOME and ANDROID_HOME.

```powershell
.\scripts\Fetch-Engine.ps1
python -m unittest discover -s tests -v
.\scripts\Build-Android.ps1
python tools/resource_preflight.py "C:\Games\Wind of Time" --output resource-preflight.json
python tools/audit_compatibility.py "C:\Games\Wind of Time" --output audit.json
python tools/prepare_mod.py "C:\Games\Wind of Time" "local-assets\cop"
```

For an existing patched checkout at the locked revision, skip Fetch-Engine.ps1. Linux: bash scripts/build-android.sh. Versioned debug APK: `build/apk/WindOfTime-Mobile-0.6.2-arm64.apk` (version derived from Gradle output metadata and checked against the APK). The original Gradle output remains unchanged.

On Android, extract your original full mod installation, select its directory in the launcher and tap «Подготовить ресурсы». A separate profile is created under WindOfTime-Mobile-Profiles; allow extra disk space. Alternatively, copy a PC-prepared cop folder including the marker to /storage/emulated/0/WindOfTime-Mobile/. Do not overwrite an existing installation. Retail overlays remain disabled until resource conflicts are reviewed. Native GLES is the default.

See [0.6.0 build and device validation](docs/0.6.0.md), [0.5.0 validation gate](docs/0.5.0.md), [0.4.5 mobile UI notes](docs/0.4.5.md), [0.4.4 world loading notes](docs/0.4.4.md), [0.4.3 integration notes](docs/0.4.3.md) and [0.4.2 resource preflight](docs/0.4.2.md). For manual device validation and runtime log triage see [0.4.1 guide](docs/0.4.1.md). Public APK artifact upload requires a manual workflow dispatch after redistribution rights have been reviewed. Original assets are user-supplied. See [credits](AUTHORS.md) and [notices](THIRD_PARTY_NOTICES.md).
