param([switch]$Candidate)
$ErrorActionPreference = 'Stop'
function Invoke-Python {
    & python @args
    if ($LASTEXITCODE -ne 0) { throw "Python failed: $args" }
}
if (!$Candidate) { Invoke-Python scripts/check_release_ready.py }
Invoke-Python scripts/build_package.py
$package = (Resolve-Path dist/candidate/main.dist).Path
Invoke-Python scripts/audit_package.py $package --report dist/candidate/package-inventory.json
$env:NOTEFORGE_EXE = Join-Path $package 'NoteForge.exe'
$env:NOTEFORGE_SMOKE_MODEL = (Resolve-Path .tools/model_weights/oaf/oaf_drums.onnx).Path
$env:NOTEFORGE_SMOKE_SEPARATOR = (Resolve-Path .tools/model_weights/spleeter).Path
Invoke-Python -m pytest tests/test_packaged_app.py --junitxml=reports/package-tests.xml
$version = (Invoke-Python -c 'from noteforge import __version__; print(__version__)').Trim()
New-Item -ItemType Directory -Force dist/release | Out-Null
Compress-Archive -Path "$package/*" -DestinationPath "dist/release/NoteForge_${version}_Portable.zip"
if (!$Candidate) {
    $ready = Get-Content release-readiness.json -Raw | ConvertFrom-Json
    if ($ready.installer_verified -eq $true) {
        & iscc installer/NoteForge.iss "/DAppVersion=$version" "/Odist/release" "/FNoteForge_${version}_Setup"
        if ($LASTEXITCODE -ne 0) { throw 'Inno Setup failed' }
        if (!(Test-Path "dist/release/NoteForge_${version}_Setup.exe")) { throw 'Installer missing' }
    }
}
Copy-Item WORK_REPORT_RU.md dist/release/
Copy-Item dist/candidate/smoke.json dist/release/PACKAGE_TEST_REPORT.json
$sums = Get-ChildItem dist/release -File | Where-Object Name -ne 'SHA256SUMS.txt' | Sort-Object Name | ForEach-Object {
    "{0}  {1}" -f (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant(), $_.Name
}
[IO.File]::WriteAllLines((Join-Path $PWD 'dist/release/SHA256SUMS.txt'), [string[]]$sums)
