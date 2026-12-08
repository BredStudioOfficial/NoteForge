import hashlib
import io

import pytest

from noteforge import models
from noteforge.core import CancellationToken, CancelledError


@pytest.fixture
def payload(monkeypatch):
    data = b"authored transport test fixture" * 5000
    artifact = {"filename": "approved.onnx", "url": "https://huggingface.co/fixture",
                "size": len(data), "sha256": hashlib.sha256(data).hexdigest()}
    monkeypatch.setattr(models, "approved_model", lambda **kwargs: {"artifacts": [artifact]})
    return artifact, data


def test_corrupt_file_is_atomically_repaired_with_progress(tmp_path, monkeypatch, payload):
    artifact, data = payload
    target = tmp_path / artifact["filename"]
    target.write_bytes(b"corrupt existing component")
    monkeypatch.setattr(models.urllib.request, "urlopen", lambda *a, **k: io.BytesIO(data))
    received = []
    result = models._download_artifact(tmp_path, models.MODEL_ID, artifact,
                                      progress=received.append)
    assert result == target
    assert target.read_bytes() == data
    assert received[-1] == len(data)
    assert received == sorted(received)
    assert len(received) > 1
    assert not list(tmp_path.glob("*.part"))


def test_bad_download_preserves_existing_file_for_retry(tmp_path, monkeypatch, payload):
    artifact, data = payload
    target = tmp_path / artifact["filename"]
    target.write_bytes(b"existing component")
    monkeypatch.setattr(models.urllib.request, "urlopen", lambda *a, **k: io.BytesIO(data[:-1]))
    with pytest.raises(ValueError, match="сумма"):
        models._download_artifact(tmp_path, models.MODEL_ID, artifact)
    assert target.read_bytes() == b"existing component"
    assert not list(tmp_path.glob("*.part"))


def test_cancelled_download_leaves_no_partial_success(tmp_path, monkeypatch, payload):
    artifact, data = payload
    monkeypatch.setattr(models.urllib.request, "urlopen", lambda *a, **k: io.BytesIO(data))
    token = CancellationToken()
    with pytest.raises(CancelledError):
        models._download_artifact(tmp_path, models.MODEL_ID, artifact, token,
                                  lambda _: token.cancel())
    assert list(tmp_path.iterdir()) == []
