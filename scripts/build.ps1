$ErrorActionPreference = 'Stop'
function Invoke-Python {
    & python @args
    if ($LASTEXITCODE -ne 0) { throw "Python failed: $args" }
}
Invoke-Python scripts/check_release_ready.py
if (!(Test-Path NoteForge.spec)) { throw 'Application packager has not been audited yet' }
Invoke-Python -m pytest tests/test_midi_export.py tests/test_musicxml_export.py tests/test_packaged_app.py
Invoke-Python -m PyInstaller --clean --noconfirm NoteForge.spec
if (!(Test-Path dist/NoteForge/NoteForge.exe)) { throw 'NoteForge.exe missing' }
# This future test must exercise the frozen executable outside the developer environment.
Invoke-Python scripts/smoke_package.py dist/NoteForge/NoteForge.exe
$version = (Invoke-Python -c 'from noteforge import __version__; print(__version__)').Trim()
Copy-Item THIRD_PARTY_LICENSES.md,LICENSE_AUDIT.md,license_manifest.json,model_approvals.json dist/NoteForge/
Copy-Item licenses dist/NoteForge/licenses -Recurse -Force
New-Item -ItemType Directory -Force dist/release | Out-Null
Copy-Item dist/NoteForge/NoteForge.exe dist/release/NoteForge.exe
Compress-Archive -Path dist/NoteForge/* -DestinationPath "dist/release/NoteForge_${version}_Portable.zip" -Force
$ready = Get-Content release-readiness.json -Raw | ConvertFrom-Json
if ($ready.installer_verified -eq $true) {
    & iscc installer/NoteForge.iss "/DAppVersion=$version" "/Odist/release" "/FNoteForge_${version}_Setup"
    if ($LASTEXITCODE -ne 0) { throw 'Inno Setup failed' }
    if (!(Test-Path "dist/release/NoteForge_${version}_Setup.exe")) { throw 'Installer missing' }
}
Copy-Item WORK_REPORT_RU.md dist/release/
$sums = Get-ChildItem dist/release -File | Where-Object Name -ne 'SHA256SUMS.txt' | Sort-Object Name | ForEach-Object {
    "{0}  {1}" -f (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant(), $_.Name
}
[IO.File]::WriteAllLines((Join-Path $PWD 'dist/release/SHA256SUMS.txt'), [string[]]$sums)
