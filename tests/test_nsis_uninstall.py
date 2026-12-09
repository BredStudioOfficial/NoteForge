"""Exercise the actual NSIS deletion functions, without installing app/dependencies."""

import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.skipif(
    os.name != "nt" or not os.environ.get("NOTEFORGE_NSIS"),
    reason="Approved NSIS compiler required for the native uninstall probe",
)


def build_probe(tmp_path):
    result = tmp_path / "result.txt"
    output = tmp_path / "probe.exe"
    include = ROOT / "installer/UninstallFiles.nsh"
    script = f'''
Unicode true
SetCompressor zlib
RequestExecutionLevel user
!include "LogicLib.nsh"
!include "FileFunc.nsh"
!include "TextFunc.nsh"
!include "StrFunc.nsh"
${{UnStrStr}}
${{UnStrRep}}
Name "NoteForge uninstall integration fixture"
OutFile "{output}"
Var PayloadFolder
Var RelativePath
Var FileHandle
!include "{include}"
Section
  SetOutPath "$INSTDIR"
  WriteUninstaller "$INSTDIR\\Uninstall.exe"
SectionEnd
Section "Uninstall"
  StrCpy $PayloadFolder "$INSTDIR"
  StrCpy $UninstallFailed 0
  Call un.RemoveVersion
  FileOpen $0 "{result}" w
  FileWrite $0 "$UninstallFailed"
  FileClose $0
  SetErrorLevel $UninstallFailed
SectionEnd
'''
    source = tmp_path / "probe.nsi"
    source.write_bytes(script.encode("utf-8-sig"))
    subprocess.run([os.environ["NOTEFORGE_NSIS"], "/V2", str(source)],
                   check=True, capture_output=True)
    return output, result


@pytest.mark.parametrize("locked", [False, True])
def test_real_uninstaller_nested_unicode_preservation_and_locked_retry(tmp_path, locked):
    setup, result = build_probe(tmp_path)
    folder = tmp_path / "установка с пробелами"
    subprocess.run(f'"{setup}" /S /D={folder}', executable=str(setup),
                   check=True, timeout=30)
    nested = folder / "nested/документы"
    nested.mkdir(parents=True)
    owned = nested / "notice.txt"
    owned.write_bytes(b"authored install fixture")
    (folder / "top.txt").write_bytes(b"owned")
    project = nested / "user.nforge"
    project.write_bytes(b"authored project preservation fixture")
    outside = tmp_path / "outside"
    outside.mkdir()
    protected = outside / "notice.txt"
    protected.write_bytes(b"outside this installation")
    redirect = folder / "redirected"
    subprocess.run(["cmd.exe", "/c", "mklink", "/J", str(redirect), str(outside)],
                   check=True, capture_output=True)
    files = ["top.txt", "nested/документы/notice.txt", "redirected/notice.txt",
             "../outside/notice.txt"]
    for name, rows in (("install-files.txt", files),
                       ("install-dirs.txt", ["nested/документы", "nested"])):
        (folder / name).write_bytes(("\r\n".join(rows) + "\r\n").encode("utf-16-le"))
    uninstaller = folder / "Uninstall.exe"
    stream = owned.open("rb") if locked else None
    try:
        process = subprocess.run(f'"{uninstaller}" /S _?={folder}',
                                 executable=str(uninstaller), timeout=30)
    finally:
        if stream:
            stream.close()
    assert process.returncode == int(locked)
    assert result.read_text() == str(int(locked))
    if locked:
        assert owned.exists()
        assert (folder / "install-files.txt").exists()
        subprocess.run(f'"{uninstaller}" /S _?={folder}', executable=str(uninstaller),
                       check=True, timeout=30)
    assert not owned.exists()
    assert not (folder / "top.txt").exists()
    assert not (folder / "install-files.txt").exists()
    assert project.read_bytes() == b"authored project preservation fixture"
    assert protected.read_bytes() == b"outside this installation"
