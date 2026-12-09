"""FFmpeg decoding with bounded memory, cancellation and Unicode paths."""

import json
import shutil
import subprocess
import tempfile
import time
import wave
from contextlib import contextmanager
from pathlib import Path

import numpy as np

from noteforge.core import CancellationToken

SAMPLE_RATE = 44100
CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def executable(name, override=None):
    result = str(override) if override else shutil.which(name)
    if not result or not Path(result).is_file():
        raise FileNotFoundError(f"Не найден {name}. Установите его или укажите путь в настройках.")
    return result


def run_process(command, token=None, timeout=None):
    token = token or CancellationToken()
    token.check()
    with tempfile.TemporaryFile() as output, tempfile.TemporaryFile() as errors:
        process = subprocess.Popen(
            [str(value) for value in command],
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=errors,
            creationflags=CREATE_NO_WINDOW,
        )
        started = time.monotonic()
        try:
            while process.poll() is None:
                token.check()
                if timeout is not None and time.monotonic() - started > timeout:
                    raise TimeoutError("Превышено время ожидания внешней программы")
                time.sleep(0.05)
            token.check()
            if process.returncode:
                errors.seek(0)
                detail = errors.read(4096).decode("utf-8", errors="replace")
                raise ValueError(f"Ошибка внешней программы: {detail.strip()}")
            output.seek(0)
            return output.read()
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()


def probe(path, ffprobe=None, token=None):
    path = Path(path).resolve()
    if not path.is_file():
        raise FileNotFoundError("Аудиофайл не найден")
    metadata = json.loads(run_process([
        executable("ffprobe", ffprobe), "-v", "error", "-show_format", "-show_streams",
        "-of", "json", path,
    ], token, timeout=30))
    streams = [stream for stream in metadata.get("streams", []) if stream["codec_type"] == "audio"]
    if not streams:
        raise ValueError("Файл не содержит аудиодорожки")
    return metadata


@contextmanager
def decoded_audio(path, token=None, ffmpeg=None, ffprobe=None, work_dir=None, channels=1):
    token = token or CancellationToken()
    if channels not in (1, 2):
        raise ValueError("Поддерживается mono или stereo")
    metadata = probe(path, ffprobe, token)
    if work_dir:
        Path(work_dir).mkdir(parents=True, exist_ok=True)
    duration = float(metadata.get("format", {}).get("duration", 0))
    free = shutil.disk_usage(work_dir or tempfile.gettempdir()).free
    if duration > 0 and free < duration * SAMPLE_RATE * 2 * channels + 128 * 1024 * 1024:
        raise OSError("Недостаточно места для декодированного аудио")
    with tempfile.TemporaryDirectory(prefix="noteforge-", dir=work_dir) as temporary:
        target = Path(temporary) / "decoded.wav"
        run_process([
            executable("ffmpeg", ffmpeg), "-v", "error", "-nostdin", "-y", "-i",
            Path(path).resolve(), "-map", "0:a:0", "-vn", "-ac", channels, "-ar", SAMPLE_RATE,
            "-c:a", "pcm_s16le", target,
        ], token)
        with wave.open(str(target), "rb") as audio:
            if not audio.getnframes():
                raise ValueError("Аудиофайл пуст")
        yield target, metadata


def waveform(path, points=1000, token=None):
    token = token or CancellationToken()
    if points < 1:
        raise ValueError("Число точек должно быть положительным")
    with wave.open(str(path), "rb") as audio:
        block_size = max(1, (audio.getnframes() + points - 1) // points)
        result = []
        while raw := audio.readframes(block_size):
            token.check()
            block = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768
            result.append([float(np.min(block)), float(np.max(block))])
    return result


def inspect_audio(path, *, token=None, ffmpeg=None, ffprobe=None):
    """Read real metadata/waveform before recognition, without loading a neural model."""
    from noteforge.rhythm import estimate_tempo

    token = token or CancellationToken()
    with decoded_audio(path, token, ffmpeg, ffprobe) as (decoded, metadata):
        bins = waveform(decoded, token=token)
        energy = []
        with wave.open(str(decoded), "rb") as audio:
            duration = audio.getnframes() / audio.getframerate()
            while raw := audio.readframes(441):
                token.check()
                samples = np.frombuffer(raw, dtype="<i2").astype(np.float32)
                energy.append(float(np.mean(np.abs(samples))))
        envelope = np.maximum(0, np.diff(energy, prepend=0))
        maximum = float(envelope.max(initial=0))
        bpm = estimate_tempo((envelope / maximum)[:, None]) if maximum else None
        tags = {str(k).lower(): v for k, v in metadata.get("format", {}).get("tags", {}).items()}
        return {"title": tags.get("title") or Path(path).stem,
                "artist": tags.get("artist") or "Исполнитель не указан",
                "duration_seconds": duration, "estimated_bpm": bpm, "waveform": bins}
