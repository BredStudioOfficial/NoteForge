import hashlib
import shutil
import subprocess
import sys
import time
import wave
from threading import Timer

import numpy as np
import pytest

from noteforge.audio import decoded_audio, run_process, waveform
from noteforge.core import CancellationToken, CancelledError

HAS_FFMPEG = shutil.which("ffmpeg") and shutil.which("ffprobe")


def write_wave(path, signal, sample_rate=44100):
    with wave.open(str(path), "wb") as audio:
        audio.setnchannels(1 if signal.ndim == 1 else signal.shape[1])
        audio.setsampwidth(2)
        audio.setframerate(sample_rate)
        audio.writeframes((np.clip(signal, -1, 1) * 32767).astype("<i2").tobytes())


@pytest.mark.skipif(not HAS_FFMPEG, reason="External FFmpeg/ffprobe not installed")
@pytest.mark.parametrize("extension", ["wav", "flac", "mp3", "m4a", "ogg"])
def test_decode_real_formats_with_cyrillic_paths(tmp_path, extension):
    original = tmp_path / "исходный звук.wav"
    signal = np.sin(np.arange(16000) / 16000 * 2 * np.pi * 440) * 0.3
    write_wave(original, np.column_stack((signal, signal)), 16000)
    source = original
    if extension != "wav":
        source = tmp_path / f"копия файла.{extension}"
        subprocess.run([
            "ffmpeg", "-v", "error", "-nostdin", "-y", "-i", str(original), str(source),
        ], check=True, capture_output=True)
    before = hashlib.sha256(source.read_bytes()).hexdigest()
    with decoded_audio(source) as (decoded, metadata):
        assert metadata["streams"]
        with wave.open(str(decoded), "rb") as audio:
            assert (audio.getframerate(), audio.getnchannels()) == (44100, 1)
            assert audio.getnframes() / 44100 == pytest.approx(1, abs=0.1)
        bins = waveform(decoded, points=30)
        assert 1 <= len(bins) <= 30
        assert max(peak for _, peak in bins) > 0.1
    assert not decoded.exists()
    assert hashlib.sha256(source.read_bytes()).hexdigest() == before


@pytest.mark.skipif(not HAS_FFMPEG, reason="External FFmpeg/ffprobe not installed")
def test_corrupt_audio_is_rejected_and_original_kept(tmp_path):
    source = tmp_path / "повреждённый.wav"
    source.write_bytes(b"not an audio stream")
    with pytest.raises(ValueError):
        with decoded_audio(source):
            pytest.fail("Corrupt audio was accepted")
    assert source.read_bytes() == b"not an audio stream"


def test_external_process_cancellation_terminates_promptly():
    token = CancellationToken()
    timer = Timer(0.15, token.cancel)
    timer.start()
    started = time.monotonic()
    try:
        with pytest.raises(CancelledError):
            run_process([sys.executable, "-c", "import time; time.sleep(30)"], token)
    finally:
        timer.cancel()
    assert time.monotonic() - started < 5
