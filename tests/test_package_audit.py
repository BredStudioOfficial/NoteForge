import hashlib

import pytest

from scripts.audit_package import audit_package


def test_changed_dll_blocks_package_even_when_filename_is_unchanged(tmp_path):
    package = tmp_path / "app"
    package.mkdir()
    (package / "NoteForge.exe").write_bytes(b"first-party test fixture")
    dll = package / "dependency.dll"
    dll.write_bytes(b"approved test fixture")
    manifest = {"packages": [{"name": "fixture", "status": "approved", "scope": "runtime",
                              "binary_hashes": {"dependency.dll": hashlib.sha256(
                                  dll.read_bytes()).hexdigest()}}]}
    assert len(audit_package(package, manifest, tmp_path / "audit.json")) == 2
    dll.write_bytes(b"modified test fixture")
    with pytest.raises(ValueError, match="Unknown binary"):
        audit_package(package, manifest, tmp_path / "audit.json")


def test_user_audio_is_never_included_in_portable_archive(tmp_path):
    (tmp_path / "NoteForge.exe").write_bytes(b"first-party test fixture")
    (tmp_path / "composition.wav").write_bytes(b"own authored test fixture")
    with pytest.raises(ValueError, match="Forbidden packaged data"):
        audit_package(tmp_path, {"packages": []}, tmp_path / "audit.json")
