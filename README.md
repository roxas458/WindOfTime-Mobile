# WindOfTime-Mobile

An independent, unofficial project to adapt S.T.A.L.K.E.R.: Wind of Time 1.3 to native Android (ARM64). No Windows emulation. Maintained by roxas458.

**0.1.0-dev — Native Android Engine Foundation**: upstream revision selected; local source acquisition, build entry point and compatibility inventory prepared. No validated APK or playable campaign yet.

## Build candidate (Windows PowerShell)

Requires Git, JDK 17, Android SDK Platform 34, NDK 27.0.12077973 and CMake 3.22.1. Set ANDROID_HOME and JAVA_HOME appropriately.

```powershell
.\scripts\Fetch-Engine.ps1
.\scripts\Build-Android.ps1
.\scripts\Inspect-Mod.ps1 -ModRoot "C:\Games\Wind of Time"
```

The build initially targets the unmodified upstream Android engine, not a Wind of Time-specific launcher. Do not copy upstream overlays into your only copy of the mod: test on a separate copy. Game and mod assets are supplied locally by the user and not redistributed here.

See [integration notes](docs/INTEGRATION.md), [credits](AUTHORS.md) and [third-party notices](THIRD_PARTY_NOTICES.md).
