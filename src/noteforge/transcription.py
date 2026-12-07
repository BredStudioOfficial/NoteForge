"""OAF Drums ONNX waveform inference, CPU-only, bounded waveform memory."""

import time
import wave

import numpy as np
import onnxruntime as ort

from noteforge.audio import SAMPLE_RATE
from noteforge.core import DRUMS, CancellationToken, DrumEvent
from noteforge.models import verify_model

CLASSES = tuple(DRUMS)


def pick_events(probabilities, velocities, duration, threshold=0.5):
    """One event per contiguous above-threshold region, at its strongest frame."""
    if not 0 < threshold < 1:
        raise ValueError("Порог распознавания должен быть между 0 и 1")
    if probabilities.shape != velocities.shape or probabilities.ndim != 2:
        raise ValueError("Некорректная форма вероятностей и velocity")
    if probabilities.shape[1] != len(CLASSES):
        raise ValueError("Модель должна возвращать восемь классов")
    if not np.isfinite(probabilities).all() or not np.isfinite(velocities).all():
        raise ValueError("Выход модели содержит некорректные числа")
    events = []
    for column, instrument in enumerate(CLASSES):
        curve = probabilities[:, column]
        active = curve > threshold
        transitions = np.diff(np.pad(active.astype(np.int8), (1, 1)))
        starts = np.flatnonzero(transitions == 1)
        ends = np.flatnonzero(transitions == -1)
        for start, end in zip(starts, ends, strict=True):
            frame = int(start + np.argmax(curve[start:end]))
            seconds = frame / 100
            if seconds >= duration:
                continue
            velocity = max(1, int(np.clip(velocities[frame, column], 0, 1) * 127))
            events.append(DrumEvent(
                seconds, instrument, DRUMS[instrument][0], velocity,
                confidence=float(np.clip(curve[frame], 0, 1)),
            ))
    return sorted(events, key=lambda event: (event.time_seconds, event.midi_note))


class OafDrumTranscriber:
    def __init__(self, model_path, threads=4):
        if not 1 <= threads <= 64:
            raise ValueError("Количество потоков: 1–64")
        options = ort.SessionOptions()
        options.intra_op_num_threads = threads
        options.inter_op_num_threads = 1
        self.session = ort.InferenceSession(
            str(verify_model(model_path)), sess_options=options,
            providers=["CPUExecutionProvider"],
        )
        # Audio must not leave the computer through optional diagnostic telemetry.
        ort.disable_telemetry_events()
        if [item.name for item in self.session.get_inputs()] != ["waveform"]:
            raise ValueError("Неожиданный вход модели OAF")
        names = {item.name for item in self.session.get_outputs()}
        if not {"onset_probs", "velocity"}.issubset(names):
            raise ValueError("Неожиданные выходы модели OAF")

    def transcribe(self, audio_path, token=None, progress=None, segment_seconds=30, threshold=0.5):
        token = token or CancellationToken()
        if not 1 <= segment_seconds <= 120:
            raise ValueError("Длина сегмента: 1–120 секунд")
        step = round(segment_seconds * 100) * 441
        context = SAMPLE_RATE  # Trim one second of context at internal segment boundaries.
        probability_chunks, velocity_chunks = [], []
        started = time.perf_counter()
        with wave.open(str(audio_path), "rb") as audio:
            if (audio.getframerate(), audio.getnchannels(), audio.getsampwidth()) != (44100, 1, 2):
                raise ValueError("OAF требует mono PCM16 44100 Hz")
            frames = audio.getnframes()
            if not frames:
                raise ValueError("Аудиофайл пуст")
            for start in range(0, frames, step):
                token.check()
                end = min(frames, start + step)
                left, right = max(0, start - context), min(frames, end + context)
                audio.setpos(left)
                signal = np.frombuffer(audio.readframes(right - left), dtype="<i2")
                signal = signal.astype(np.float32) / 32768
                if len(signal) < 2049:
                    signal = np.pad(signal, (0, 2049 - len(signal)))
                outputs = self.session.run(
                    ["onset_probs", "velocity"], {"waveform": signal[None, :]},
                )
                token.check()
                first = (start - left) // 441
                count = (end - start + 440) // 441
                for output, chunks in zip(
                    outputs, (probability_chunks, velocity_chunks), strict=True,
                ):
                    output = np.asarray(output)
                    if output.ndim != 3 or output.shape[0] != 1 or output.shape[2] != 8:
                        raise ValueError("Неожиданная форма выхода OAF")
                    kept = output[0, first:first + count].copy()
                    if len(kept) != count:
                        raise ValueError("Модель вернула недостаточно кадров")
                    chunks.append(kept)
                if progress:
                    progress(end / frames)
        probabilities = np.concatenate(probability_chunks)
        velocities = np.concatenate(velocity_chunks)
        events = pick_events(probabilities, velocities, frames / SAMPLE_RATE, threshold)
        return events, probabilities, velocities, time.perf_counter() - started
