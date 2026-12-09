"""Local analysis pipeline, shared by CLI and the future UI."""

import json
import shutil
import tempfile
import time
import wave
from collections import Counter
from contextlib import ExitStack
from dataclasses import asdict
from pathlib import Path

from noteforge import __version__
from noteforge.audio import decoded_audio, waveform
from noteforge.core import CancellationToken, MusicalGrid
from noteforge.export import export_midi, export_musicxml
from noteforge.models import approved_model, sha256_file
from noteforge.recognition import (
    DEFAULT_RECOGNITION_PATH,
    DEFAULT_SELECTION_EVIDENCE,
    hybrid_events,
)
from noteforge.rhythm import estimate_tempo, quantize
from noteforge.transcription import OafDrumTranscriber


def analyze(
    source, output, model_path, *, bpm=None, beats=4, beat_type=4,
    subdivision=16, offset_seconds=0, threads=4, segment_seconds=30,
    threshold=0.5, token=None, progress=None, ffmpeg=None, ffprobe=None,
    input_mode="isolated-drums", separation_model_dir=None, cache_dir=None, notation_program=None,
    recognition_path=DEFAULT_RECOGNITION_PATH,
):
    token = token or CancellationToken()
    source, output = Path(source).resolve(), Path(output).resolve()
    if output.exists():
        raise FileExistsError("Папка результата уже существует. Выберите новую папку.")
    if not source.is_file():
        raise FileNotFoundError("Аудиофайл не найден")
    if input_mode not in ("isolated-drums", "mix"):
        raise ValueError("Режим входа: isolated-drums или mix")
    if recognition_path not in ("direct", "separated", "hybrid"):
        raise ValueError("Неподдерживаемый путь распознавания")
    if not 0 < threshold < 1:
        raise ValueError("Порог распознавания должен быть между 0 и 1")
    MusicalGrid(bpm if bpm is not None else 120, beats, beat_type, offset_seconds)
    output.parent.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    source_hash = sha256_file(source)
    if progress:
        progress("Проверка модели", 0)
    model_info = approved_model()
    token.check()
    transcriber = OafDrumTranscriber(model_path, threads)
    temporary = Path(tempfile.mkdtemp(prefix="noteforge-result-", dir=output.parent))
    try:
        if progress:
            progress("Декодирование аудио", 0)
        separation_report = None
        separation_model = None
        fusion_report = None
        with ExitStack() as stack:
            if input_mode == "mix":
                from noteforge.separation import SpleeterSeparator

                if separation_model_dir is None:
                    raise ValueError("Укажите папку проверенных моделей Spleeter")
                separation_model = approved_model(model_id="spleeter-4stems-onnx")
                stereo, metadata = stack.enter_context(decoded_audio(
                    source, token, ffmpeg, ffprobe, temporary, channels=2,
                ))
                shutil.copyfile(stereo, temporary / "original.wav")
                if progress:
                    progress("Разделение инструментов", 0)
                separator = SpleeterSeparator(separation_model_dir, threads)
                cached, separation_report = separator.separate_cached(
                    stereo, cache_dir or output.parent / ".noteforge-cache", token,
                    lambda value: progress("Разделение инструментов", value) if progress else None,
                )
                for name in ("drums", "bass", "vocals", "other", "backing"):
                    shutil.copyfile(cached / (name + ".wav"), temporary / (name + ".wav"))
                audio_path, _ = stack.enter_context(decoded_audio(
                    source if recognition_path in ("direct", "hybrid") else temporary / "drums.wav",
                    token, ffmpeg, ffprobe, temporary,
                ))
            else:
                audio_path, metadata = stack.enter_context(decoded_audio(
                    source, token, ffmpeg, ffprobe, temporary,
                ))
                shutil.copyfile(audio_path, temporary / "drums.wav")
            with wave.open(str(audio_path), "rb") as audio:
                duration = audio.getnframes() / audio.getframerate()
            events, probabilities, _velocities, inference_seconds = transcriber.transcribe(
                audio_path, token,
                lambda value: progress("Распознавание", value) if progress else None,
                segment_seconds, threshold,
            )
            if input_mode == "mix" and recognition_path == "hybrid":
                separated_audio, _ = stack.enter_context(decoded_audio(
                    temporary / "drums.wav", token, ffmpeg, ffprobe, temporary,
                ))
                separated_events, _, _, extra_seconds = transcriber.transcribe(
                    separated_audio, token,
                    lambda value: progress("Уточнение барабанной партии", value)
                    if progress else None,
                    segment_seconds, threshold,
                )
                events, fusion_report = hybrid_events(events, separated_events)
                inference_seconds += extra_seconds
            token.check()
            detected_bpm = estimate_tempo(probabilities)
            grid = MusicalGrid(
                bpm if bpm is not None else (detected_bpm or 120), beats, beat_type, offset_seconds,
            )
            quantized = quantize(events, grid, subdivision)
            collision_groups = Counter(
                (event.quantized_tick, event.midi_note) for event in quantized
                if event.quantized_tick is not None
            )
            collisions = sum(count - 1 for count in collision_groups.values() if count > 1)
            warnings = [
                "Постоянный темп; размер и начало сетки требуют проверки пользователем.",
                "Выход onset_probs — оценка модели, не измеренная вероятность правильного класса.",
            ]
            if input_mode == "isolated-drums":
                warnings.append("Вход обрабатывается как изолированная барабанная дорожка.")
            if separation_report and any(separation_report["clipped_samples"].values()):
                warnings.append("В PCM16 stems есть перегрузка; счётчики указаны в отчёте.")
            if detected_bpm is None and bpm is None:
                warnings.append("Темп не определён; для экспорта временно выбран 120 BPM.")
            if subdivision is None:
                warnings.append(
                    "Квантование отключено; неквантованная партитура может быть нечитаемой.",
                )
            if collisions:
                warnings.append(
                    f"Квантование совместило {collisions} ударов одного класса. "
                    "В MusicXML они показаны форшлагами; JSON/MIDI сохраняют все события.",
                )
            bins = waveform(audio_path, token=token)
        if progress:
            progress("Экспорт", 0)
        export_midi(events, temporary / "original.mid", grid, duration=duration)
        if subdivision is not None:
            export_midi(quantized, temporary / "quantized.mid", grid, True, duration)
        export_musicxml(quantized, temporary / "score.musicxml", grid, duration)
        if notation_program:
            from noteforge.rendering import render_pdf

            if progress:
                progress("Создание нотной партитуры", 0)
            render_pdf(temporary / "score.musicxml", temporary / "score.pdf",
                       notation_program, token)
        tags = {str(k).lower(): v for k, v in metadata.get("format", {}).get("tags", {}).items()}
        report = {
            "schema_version": 1, "application_version": __version__,
            "mode": input_mode, "source_sha256": source_hash,
            "recognition_path": recognition_path if input_mode == "mix" else "direct",
            "recognition_selection_evidence": DEFAULT_SELECTION_EVIDENCE,
            "fusion": fusion_report,
            "source_metadata": {
                "title": tags.get("title", source.stem),
                "artist": tags.get("artist", ""),
            },
            "separation": separation_report,
            "separation_model": {
                "name": separation_model["name"], "revision": separation_model["revision"],
                "hashes": {a["filename"]: a["sha256"] for a in separation_model["artifacts"]},
            } if separation_model else None,
            "duration_seconds": duration, "sample_rate": 44100,
            "model": {key: model_info[key] for key in ("name", "version", "revision", "license")},
            "model_sha256": model_info["artifacts"][0]["sha256"],
            "velocity_source": "model", "confidence_source": "onset_probs_uncalibrated",
            "grid": asdict(grid), "estimated_bpm": detected_bpm,
            "subdivision": subdivision, "threshold": threshold,
            "quantization_collision_count": collisions,
            "notation_collision_policy": "earlier-duplicate-onsets-as-grace-notes",
            "segment_seconds": segment_seconds, "context_seconds": 1,
            "event_count": len(events), "original_events": [e.to_dict() for e in events],
            "quantized_events": [e.to_dict() for e in quantized], "waveform": bins,
            "inference_seconds": inference_seconds,
            "total_seconds": time.perf_counter() - started, "warnings": warnings,
        }
        (temporary / "transcription.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
            encoding="utf-8",
        )
        token.check()
        if sha256_file(source) != source_hash:
            raise ValueError("Исходный аудиофайл изменился во время обработки")
        temporary.rename(output)
        if progress:
            progress("Готово", 1)
        return report
    finally:
        if temporary.exists() and temporary.resolve().parent == output.parent:
            shutil.rmtree(temporary)
