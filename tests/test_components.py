import hashlib
import io
import os
import shutil
import zipfile
from pathlib import Path

import pytest

from noteforge.components import download_verified, install_renderer, repair_audio, verify_renderer
from noteforge.core import CancellationToken, CancelledError, DrumEvent, MusicalGrid
from noteforge.export import export_musicxml
from noteforge.models import sha256_file
from noteforge.rendering import render_pdf


def test_download_failure_preserves_previous_and_removes_partial(tmp_path, monkeypatch):
    target = tmp_path / "component.msi"
    target.write_bytes(b"previous")
    artifact = {
        "url": "https://example.test/fixture",
        "size": 4,
        "sha256": hashlib.sha256(b"good").hexdigest(),
    }
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: io.BytesIO(b"bad!"))
    with pytest.raises(ValueError, match="сумма"):
        download_verified(artifact, target, CancellationToken())
    assert target.read_bytes() == b"previous"
    assert not list(tmp_path.glob("*.part"))
    token = CancellationToken()

    def cancel(*_):
        token.cancel()

    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: io.BytesIO(b"good"))
    with pytest.raises(CancelledError):
        download_verified(artifact, target, token, cancel)
    assert target.read_bytes() == b"previous"
    assert not list(tmp_path.glob("*.part"))


def test_verified_download_cache_needs_no_network(tmp_path, monkeypatch):
    target = tmp_path / "approved.msi"
    target.write_bytes(b"authored approved fixture")
    artifact = {"size": target.stat().st_size, "sha256": sha256_file(target)}
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: pytest.fail("Network used"))
    observed = []
    assert (
        download_verified(artifact, target, CancellationToken(), lambda *v: observed.append(v))
        == target
    )
    assert observed == [(artifact["size"], artifact["size"])]


def test_renderer_file_map_rejects_escape_and_damaged_dependency(tmp_path):
    parent = tmp_path / "component"
    parent.mkdir()
    outer = tmp_path / "outside.dll"
    outer.write_bytes(b"outside")
    with pytest.raises(ValueError, match="восстановления"):
        verify_renderer(parent, {"../outside.dll": sha256_file(outer)})
    dependency = parent / "needed.dll"
    dependency.write_bytes(b"broken")
    with pytest.raises(ValueError, match="восстановления"):
        verify_renderer(parent, {"needed.dll": hashlib.sha256(b"expected").hexdigest()})


def test_audio_recovers_offline_and_bad_archive_preserves_existing_files(tmp_path, monkeypatch):
    target = tmp_path / "components/ffmpeg"
    target.mkdir(parents=True)
    (target / "user-project.nforge").write_bytes(b"keep")
    archive = tmp_path / "repair.zip"
    with zipfile.ZipFile(archive, "w") as stream:
        stream.writestr("bin/ffmpeg.exe", b"verified authored executable fixture")
    entry = {
        "bundle_files": {
            "bin/ffmpeg.exe": hashlib.sha256(b"verified authored executable fixture").hexdigest()
        },
        "repair_archive": {"path": "repair.zip", "sha256": "0" * 64},
    }
    with pytest.raises(ValueError, match="Резервный компонент повреждён"):
        repair_audio(tmp_path, entry, CancellationToken())
    assert (target / "user-project.nforge").read_bytes() == b"keep"
    entry["repair_archive"]["sha256"] = sha256_file(archive)
    monkeypatch.setattr("urllib.request.urlopen", lambda *a, **k: pytest.fail("Network used"))
    repair_audio(tmp_path, entry, CancellationToken())
    assert (target / "bin/ffmpeg.exe").read_bytes() == b"verified authored executable fixture"
    previous = next((tmp_path / "components").glob("ffmpeg.previous-*"))
    assert (previous / "user-project.nforge").read_bytes() == b"keep"
    # A healthy component is not recopied, even if recovery media becomes missing.
    archive.unlink()
    repair_audio(tmp_path, entry, CancellationToken())


@pytest.mark.skipif(
    os.environ.get("NOTEFORGE_COMPONENT_INSTALL_TEST") != "1",
    reason="Real verified publisher MSI and Windows Installer required",
)
def test_original_msi_preparation_hashes_pdf_and_preserved_previous(tmp_path, monkeypatch):
    monkeypatch.setenv("NOTEFORGE_DATA_DIR", str(tmp_path / "runtime"))
    cache = Path(".tools/alpha2-audit/MuseScore-Studio-4.7.8.261202124-x86_64.msi").resolve()
    if not cache.is_file():
        pytest.skip("Pinned publisher MSI is not cached")

    def cached(artifact, destination, token, progress):
        assert sha256_file(cache) == artifact["sha256"]
        assert cache.stat().st_size == artifact["size"]
        Path(destination).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(cache, destination)
        return destination

    monkeypatch.setattr("noteforge.components.download_verified", cached)
    target = tmp_path / "ноты с пробелами"
    target.mkdir()
    (target / "user-project.nforge").write_bytes(b"keep")
    program = install_renderer(target, CancellationToken())
    assert verify_renderer(target) == program
    backup = next(tmp_path.glob(target.name + ".previous-*"))
    assert (backup / "user-project.nforge").read_bytes() == b"keep"
    source = tmp_path / "score.musicxml"
    export_musicxml([DrumEvent(0, "snare", 38, 90)], source, MusicalGrid(), duration=2)
    pdf = render_pdf(source, tmp_path / "score.pdf", program)
    assert pdf.read_bytes().startswith(b"%PDF-")
