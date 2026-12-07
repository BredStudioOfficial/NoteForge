import os
import wave
from pathlib import Path

import numpy as np
import pytest

from noteforge.core import CancellationToken
from noteforge.separation import SpleeterSeparator, istft, stft


@pytest.mark.parametrize("length", [1, 4095, 4096, 44100, 44101])
def test_stft_inverse_recovers_edges_and_stereo(length):
    # Own deterministic signal, including nonzero first/last samples.
    time = np.arange(length) / 44100
    signal = np.column_stack((0.2 * np.cos(time * 1000), 0.1 * np.cos(time * 4321)))
    recovered = istft(stft(signal), length)
    assert recovered.shape == signal.shape
    np.testing.assert_allclose(recovered, signal, atol=1e-10)


def test_real_spleeter_cpu_and_cache(tmp_path, monkeypatch):
    model_dir = Path(os.environ.get("NOTEFORGE_SPLEETER_DIR", ".tools/model_weights/spleeter"))
    if not (model_dir / "drums.wide.fp16.onnx").is_file():
        pytest.skip("Approved Spleeter model pack not downloaded")
    audio_path = tmp_path / "stereo.wav"
    time = np.arange(44100) / 44100
    signal = (np.column_stack((np.sin(time * 690), np.cos(time * 830))) * 3000).astype("<i2")
    with wave.open(str(audio_path), "wb") as audio:
        audio.setparams((2, 2, 44100, 0, "NONE", "not compressed"))
        audio.writeframes(signal.tobytes())
    engine = SpleeterSeparator(model_dir, threads=2)
    path, report = engine.separate_cached(audio_path, tmp_path / "cache", CancellationToken())
    assert report["max_reconstruction_error"] < 1e-6
    assert report["cache_hit"] is False
    reconstructed = np.zeros_like(signal, dtype=np.float64)
    for stem in ("drums", "bass", "vocals", "other"):
        with wave.open(str(path / (stem + ".wav")), "rb") as audio:
            assert audio.getnframes() == 44100
            reconstructed += np.frombuffer(audio.readframes(44100), dtype="<i2").reshape(-1, 2)
    np.testing.assert_allclose(reconstructed, signal, atol=4)
    monkeypatch.setattr(engine, "separate", lambda *_a, **_kw: pytest.fail("Cache not reused"))
    again, report = engine.separate_cached(audio_path, tmp_path / "cache")
    assert again == path and report["cache_hit"] is True
