"""Commercially audited Spleeter ONNX, local CPU stereo separation and cache."""

import gc
import hashlib
import json
import shutil
import tempfile
import time
import wave
from contextlib import ExitStack
from pathlib import Path

import numpy as np
import onnxruntime as ort

from noteforge.core import CancellationToken
from noteforge.models import approved_model, sha256_file, verify_model

MODEL_ID = "spleeter-4stems-onnx"
STEMS = ("vocals", "drums", "bass", "other")
FFT_SIZE, HOP, FRAMES, BINS = 4096, 1024, 512, 1536
FRONT_PAD = FFT_SIZE - HOP
WINDOW = 0.5 - 0.5 * np.cos(2 * np.pi * np.arange(FFT_SIZE) / FFT_SIZE)


def stft(signal):
    frames = (FRONT_PAD + len(signal) + HOP - 1) // HOP
    total = (frames - 1) * HOP + FFT_SIZE
    padded = np.zeros((2, total), dtype=np.float64)
    padded[:, FRONT_PAD:FRONT_PAD + len(signal)] = signal.T
    windows = np.lib.stride_tricks.sliding_window_view(padded, FFT_SIZE, axis=1)[:, ::HOP]
    return np.fft.rfft(windows * WINDOW, axis=-1)


def istft(spectrum, length):
    frames = np.fft.irfft(spectrum, n=FFT_SIZE, axis=-1)
    total = (frames.shape[1] - 1) * HOP + FFT_SIZE
    result = np.zeros((2, total), dtype=np.float64)
    weight = np.zeros(total, dtype=np.float64)
    for index in range(frames.shape[1]):
        offset = index * HOP
        result[:, offset:offset + FFT_SIZE] += frames[:, index] * WINDOW
        weight[offset:offset + FFT_SIZE] += WINDOW ** 2
    np.divide(result, weight, out=result, where=weight > 1e-10)
    return result[:, FRONT_PAD:FRONT_PAD + length].T


def pcm16(signal):
    return (np.clip(signal, -1, 1 - 1 / 32768) * 32768).round().astype("<i2").tobytes()


class SpleeterSeparator:
    def __init__(self, model_directory, threads=4):
        if not 1 <= threads <= 64:
            raise ValueError("Количество потоков: 1–64")
        approved_model(model_id=MODEL_ID)
        ort.disable_telemetry_events()
        options = ort.SessionOptions()
        options.intra_op_num_threads = threads
        options.inter_op_num_threads = 1
        options.enable_cpu_mem_arena = False
        options.enable_mem_pattern = False
        self.sessions = {}
        for stem in STEMS:
            filename = stem + ".wide.fp16.onnx"
            path = verify_model(Path(model_directory) / filename, MODEL_ID, filename)
            session = ort.InferenceSession(
                str(path), sess_options=options, providers=["CPUExecutionProvider"],
            )
            if [item.name for item in session.get_inputs()] != ["x"]:
                raise ValueError("Неожиданный вход Spleeter ONNX")
            metadata = session.get_modelmeta().custom_metadata_map
            if any(metadata.get(key) != "ELU" for key in ("conv_activation", "deconv_activation")):
                raise ValueError("Spleeter 4stems требует проверенную ELU-архитектуру")
            self.sessions[stem] = session

    def _separate_segment(self, signal, token):
        spectrum = stft(signal)
        frame_count = spectrum.shape[1]
        splits = (frame_count + FRAMES - 1) // FRAMES
        magnitudes = np.zeros((2, splits * FRAMES, BINS), dtype=np.float32)
        magnitudes[:, :frame_count] = np.abs(spectrum[:, :, :BINS])
        network_input = magnitudes.reshape(2, splits, FRAMES, BINS)
        estimates = {}
        for stem, session in self.sessions.items():
            token.check()
            output = session.run(["y"], {"x": network_input})[0]
            if output.shape != network_input.shape or not np.isfinite(output).all():
                raise ValueError("Некорректный выход Spleeter ONNX")
            estimates[stem] = output.reshape(2, -1, BINS)[:, :frame_count]
        denominator = sum(estimate.astype(np.float64) ** 2 for estimate in estimates.values())
        denominator += 1e-10
        separated = {}
        for stem, estimate in estimates.items():
            token.check()
            mask = (estimate.astype(np.float64) ** 2 + 1e-10 / 4) / denominator
            tail = np.repeat(mask.mean(axis=-1, keepdims=True), spectrum.shape[2] - BINS, axis=2)
            full_mask = np.concatenate((mask, tail), axis=2)
            separated[stem] = istft(spectrum * full_mask, len(signal))
        residual = float(np.max(np.abs(sum(separated.values()) - signal), initial=0))
        if residual > 1e-6:
            raise ValueError("Разделённые stems не восстанавливают исходный сигнал")
        return separated, residual

    def separate(self, audio_path, directory, token=None, progress=None):
        token = token or CancellationToken()
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        started = time.perf_counter()
        residual = 0.0
        clipping = {stem: 0 for stem in (*STEMS, "backing")}
        with wave.open(str(audio_path), "rb") as audio, ExitStack() as stack:
            if (audio.getframerate(), audio.getnchannels(), audio.getsampwidth()) != (44100, 2, 2):
                raise ValueError("Spleeter требует stereo PCM16 44100 Hz")
            total = audio.getnframes()
            if total == 0:
                raise ValueError("Аудиофайл пуст")
            if shutil.disk_usage(directory).free < total * 4 * 8 + 128 * 1024 * 1024:
                raise OSError("Недостаточно места для stems и кэша")
            writers = {}
            for name in (*STEMS, "backing"):
                writer = stack.enter_context(wave.open(str(directory / (name + ".wav")), "wb"))
                writer.setparams((2, 2, 44100, 0, "NONE", "not compressed"))
                writers[name] = writer
            step, context = FRAMES * HOP, 128 * HOP
            for start in range(0, total, step):
                token.check()
                end = min(total, start + step)
                left, right = max(0, start - context), min(total, end + context)
                audio.setpos(left)
                signal = np.frombuffer(audio.readframes(right - left), dtype="<i2")
                signal = signal.reshape(-1, 2).astype(np.float64) / 32768
                separated, error = self._separate_segment(signal, token)
                residual = max(residual, error)
                separated["backing"] = sum(separated[name] for name in ("bass", "vocals", "other"))
                for name, result in separated.items():
                    core = result[start - left:end - left]
                    clipping[name] += int(np.count_nonzero(np.abs(core) >= 1))
                    writers[name].writeframes(pcm16(core))
                if progress:
                    progress(end / total)
                del separated, signal
                gc.collect()
        return {"seconds": time.perf_counter() - started, "max_reconstruction_error": residual,
                "clipped_samples": clipping, "context_samples": 128 * HOP,
                "chunk_samples": FRAMES * HOP, "sample_rate": 44100, "frames": total}

    def separate_cached(self, audio_path, cache_root, token=None, progress=None):
        token = token or CancellationToken()
        entry = approved_model(model_id=MODEL_ID)
        fingerprint = json.dumps({
            "audio_sha256": sha256_file(audio_path), "models": entry["artifacts"], "algorithm": 1,
        }, sort_keys=True)
        key = hashlib.sha256(fingerprint.encode()).hexdigest()
        cache_root = Path(cache_root).resolve()
        cache_root.mkdir(parents=True, exist_ok=True)
        target = cache_root / key
        metadata_path = target / "cache.json"
        if metadata_path.is_file():
            data = json.loads(metadata_path.read_text(encoding="utf-8"))
            files = [name + ".wav" for name in (*STEMS, "backing")]
            if all(
                (target / name).is_file() and sha256_file(target / name) == data["files"].get(name)
                for name in files
            ):
                return target, {**data["report"], "cache_hit": True}
            raise ValueError("Кэш stems повреждён; выберите другую папку кэша")
        temporary = Path(tempfile.mkdtemp(prefix="noteforge-separation-", dir=cache_root))
        try:
            report = self.separate(audio_path, temporary, token, progress)
            token.check()
            data = {"report": report, "files": {
                path.name: sha256_file(path) for path in temporary.glob("*.wav")
            }}
            (temporary / "cache.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
            temporary.rename(target)
            return target, {**report, "cache_hit": False}
        finally:
            if temporary.exists() and temporary.resolve().parent == cache_root:
                shutil.rmtree(temporary)
