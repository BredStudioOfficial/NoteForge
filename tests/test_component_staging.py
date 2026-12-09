import hashlib

import pytest

from scripts.stage_components import stage_ffmpeg


def test_corrupt_component_is_rejected_before_copying_any_files(tmp_path):
    source, target = tmp_path / "source", tmp_path / "installed"
    source.mkdir()
    (source / "decoder.exe").write_bytes(b"authored fixture")
    (source / "source.tar.xz").write_bytes(b"corrupt source")
    entry = {"bundle_files": {
        "decoder.exe": hashlib.sha256(b"authored fixture").hexdigest(),
        "source.tar.xz": hashlib.sha256(b"corresponding source").hexdigest(),
    }}
    with pytest.raises(ValueError, match="hash mismatch"):
        stage_ffmpeg(source, target, entry)
    assert not target.exists()


def test_component_copy_cannot_escape_installation_root(tmp_path):
    entry = {"bundle_files": {"../outside.exe": "0" * 64}}
    with pytest.raises(ValueError, match="Unsafe"):
        stage_ffmpeg(tmp_path / "source", tmp_path / "installed", entry)
