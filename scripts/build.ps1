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
if ($version -eq '0.1.0-alpha.1') {
    Compress-Archive -Path "$package/*" -DestinationPath "dist/release/NoteForge_${version}_Portable.zip"
} else {
    Invoke-Python scripts/build_installer.py $package --output "dist/release/NoteForge_${version}_Setup.exe"
    # Keep the raw native package available solely as an internal diagnostic artifact.
    Compress-Archive -Path "$package/*" -DestinationPath "dist/candidate/NoteForge_${version}_InternalCandidate.zip"
}
Copy-Item WORK_REPORT_RU.md dist/release/
Copy-Item dist/candidate/smoke.json dist/release/PACKAGE_TEST_REPORT.json
if (!$Candidate -and $version -ne '0.1.0-alpha.1') {
    Invoke-Python scripts/verify_installer_acceptance.py "dist/release/NoteForge_${version}_Setup.exe" validation/INSTALLER_TEST_REPORT.json
    Copy-Item validation/INSTALLER_TEST_REPORT.json dist/release/
}
$sums = Get-ChildItem dist/release -File | Where-Object Name -ne 'SHA256SUMS.txt' | Sort-Object Name | ForEach-Object {
    "{0}  {1}" -f (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant(), $_.Name
}
[IO.File]::WriteAllLines((Join-Path $PWD 'dist/release/SHA256SUMS.txt'), [string[]]$sums)
