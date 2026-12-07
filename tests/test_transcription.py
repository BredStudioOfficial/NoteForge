import os
import wave
from pathlib import Path

import numpy as np
import pytest

from noteforge.core import CancellationToken
from noteforge.models import verify_model
from noteforge.transcription import OafDrumTranscriber, pick_events


def test_peak_regions_use_real_velocity_and_do_not_repeat_sustained_onsets():
    probabilities = np.zeros((100, 8), dtype=np.float32)
    velocities = np.full((100, 8), 0.75, dtype=np.float32)
    probabilities[10:13, 0] = [0.6, 0.9, 0.7]
    probabilities[11, 1] = 0.8
    probabilities[30, 0] = 0.95
    events = pick_events(probabilities, velocities, 1)
    assert [(e.time_seconds, e.midi_note) for e in events] == [(0.11, 36), (0.11, 38), (0.3, 36)]
    assert all(e.velocity == 95 for e in events)
    assert all(e.source == "model" and e.quantized_tick is None for e in events)


def test_unverified_weights_cannot_be_loaded(tmp_path):
    missing = tmp_path / "missing.onnx"
    with pytest.raises(FileNotFoundError):
        verify_model(missing)
    missing.write_bytes(b"unverified model")
    with pytest.raises(ValueError, match="сумма"):
        verify_model(missing)


def test_real_onnx_cpu_silence_offline(tmp_path, monkeypatch):
    model = Path(os.environ.get("NOTEFORGE_MODEL_PATH", ".tools/model_weights/oaf/oaf_drums.onnx"))
    if not model.is_file():
        pytest.skip("Approved OAF weights not downloaded; integration test requires model")
    import urllib.request

    monkeypatch.setattr(urllib.request, "urlopen", lambda *_a, **_kw: pytest.fail("Network used"))
    audio_path = tmp_path / "тишина.wav"
    with wave.open(str(audio_path), "wb") as audio:
        audio.setnchannels(1)
        audio.setsampwidth(2)
        audio.setframerate(44100)
        audio.writeframes(bytes(44100 * 2))
    engine = OafDrumTranscriber(model, threads=2)
    assert engine.session.get_providers() == ["CPUExecutionProvider"]
    events, probabilities, velocities, seconds = engine.transcribe(
        audio_path, CancellationToken(), segment_seconds=1,
    )
    assert events == []
    assert probabilities.shape == velocities.shape == (100, 8)
    assert np.isfinite(probabilities).all()
    assert seconds > 0
