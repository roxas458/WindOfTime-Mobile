# Integration gates

1. Obtain the locked engine and recursive dependencies. Audit individual licenses before importing any source snapshot into this public repository.
2. Build the unchanged upstream ARM64 debug APK. Check install, engine startup and original Call of Pripyat assets on a real device.
3. Inventory the original Wind of Time 1.3 installation: archives, loose gamedata, Lua scripts, configs, shaders, textures, models, audio and native Windows DLLs.
4. Compare the mod's configuration and Lua bindings with upstream. Examine filesystem case sensitivity, archive and LTX parsing, renderer-specific shaders, and save compatibility. Preserve mod files during overlay extraction.
5. Implement a separate launcher profile and storage sandbox. Disable optional external crash reporting unless explicitly configured and consented to. Do not embed credentials in APKs.
6. Validate first campaign boot, level transitions, UI and touch input, save/load, scripting and audio on physical ARM64 hardware. Record actual test outcomes.

Current status: not compiled, not device-tested. The upstream launcher is not yet a Wind of Time launcher. No mod files were supplied or inspected.
