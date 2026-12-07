$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
function Invoke-Checked {
    param([string]$Executable, [string[]]$Arguments)
    & $Executable @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Command failed: $Executable" }
}
Invoke-Checked python @('scripts/check_licenses.py')
if (!(Test-Path .venv/Scripts/python.exe)) {
    Invoke-Checked python @('-m', 'venv', '.venv')
}
$gh = (Get-Command gh -ErrorAction SilentlyContinue).Source
if (!$gh -and (Test-Path .tools/gh/bin/gh.exe)) { $gh = (Resolve-Path .tools/gh/bin/gh.exe).Path }
if (!$gh) { throw 'Install GitHub CLI and sign in to BredStudioOfficial/NoteForge first.' }
$manifest = Get-Content license_manifest.json -Raw | ConvertFrom-Json
$numpy = $manifest.packages | Where-Object name -eq 'numpy'
if (!$numpy) { throw 'MSVC NumPy has not been approved yet.' }
$wheel = Join-Path '.tools/audited-wheels' $numpy.artifacts[0].filename
if (!(Test-Path -LiteralPath $wheel)) {
    Invoke-Checked $gh @('run', 'download', '47821046755', '--repo', 'BredStudioOfficial/NoteForge', '--name', 'numpy-msvc-no-blas', '--dir', '.tools/audited-wheels')
}
Invoke-Checked .venv/Scripts/python.exe @('scripts/fetch_dependencies.py')
Invoke-Checked .venv/Scripts/python.exe @('-m', 'pip', 'install', '--no-index', '--find-links', '.tools/audited-wheels', '--require-hashes', '-r', 'requirements-lock-windows.txt')
Invoke-Checked .venv/Scripts/python.exe @('-m', 'pip', 'install', '--no-deps', '--no-build-isolation', '-e', '.')
Invoke-Checked .venv/Scripts/python.exe @('scripts/check_licenses.py', '--installed')
