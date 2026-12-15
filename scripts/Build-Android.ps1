$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$lock = Get-Content -Raw (Join-Path $root 'engine.lock.json') | ConvertFrom-Json
$engine = Join-Path $root 'upstream/openxray-android'
$android = Join-Path $engine 'android'
if (-not (Test-Path (Join-Path $android 'gradlew.bat'))) { throw 'Run Fetch-Engine.ps1 first.' }
$head = & git -C $engine rev-parse HEAD
if ($LASTEXITCODE -ne 0 -or $head -ne $lock.revision) { throw 'Engine revision does not match lock file.' }
if (-not $env:JAVA_HOME -or -not $env:ANDROID_HOME) { throw 'Configure JAVA_HOME (JDK 17) and ANDROID_HOME before building.' }
foreach ($component in @("platforms/android-$($lock.compileSdk)", "ndk/$($lock.ndk)", "cmake/$($lock.cmake)", "build-tools/34.0.0")) {
    if (-not (Test-Path (Join-Path $env:ANDROID_HOME $component))) { throw "Missing SDK component: $component" }
}
Push-Location $root
try {
    & python -m unittest discover -s tests -v
    if ($LASTEXITCODE -ne 0) { throw 'Regression tests failed.' }
} finally { Pop-Location }
& python (Join-Path $root 'tools/apply_android_profile.py')
if ($LASTEXITCODE -ne 0) { throw 'Android profile patch failed.' }
Push-Location $android
try {
    & .\gradlew.bat :app:assembleDebug '-POXR_GITHUB_TOKEN=' '-POXR_GITHUB_REPO=roxas458/WindOfTime-Mobile'
    if ($LASTEXITCODE -ne 0) { throw "Gradle failed with exit code $LASTEXITCODE" }
    $apks = @(Get-ChildItem (Join-Path $android 'app/build/outputs/apk/debug') -Filter '*.apk' -File -ErrorAction Stop)
    if (-not $apks) { throw 'No debug APK was produced.' }
    $apks | ForEach-Object {
        & python (Join-Path $root 'tools/verify_apk.py') $_.FullName --strict-16k
        if ($LASTEXITCODE -ne 0) { throw 'APK native verification failed.' }
        $signer = Join-Path $env:ANDROID_HOME 'build-tools/34.0.0/apksigner.bat'
        $aapt = Join-Path $env:ANDROID_HOME 'build-tools/34.0.0/aapt.exe'
        & $signer verify --verbose $_.FullName
        if ($LASTEXITCODE -ne 0) { throw 'APK signature verification failed.' }
        $badging = & $aapt dump badging $_.FullName
        if ($LASTEXITCODE -ne 0 -or -not ($badging -like "*package: name='org.windof.mobile' versionCode='11' versionName='0.6.0-dev'*")) {
            throw 'Unexpected APK package or version.'
        }
        Write-Host $_.FullName
        Get-FileHash $_.FullName -Algorithm SHA256
    }
} finally { Pop-Location }
