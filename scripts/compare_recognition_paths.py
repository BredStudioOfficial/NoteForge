"""Run frozen paths before opening references; publish metrics, never audio/events."""

import json
import time
import wave
from pathlib import Path

import numpy as np

from noteforge.audio import decoded_audio
from noteforge.core import DrumEvent
from noteforge.evaluation import evaluate
from noteforge.models import sha256_file
from noteforge.pipeline import analyze
from scripts.evaluate_midi import reference_events

ROOT = Path(".tools/evaluation/alpha2")
MODES = ("direct", "separated", "hybrid")
FFMPEG = Path(".tools/ffmpeg-candidate-48243161827/bin/ffmpeg.exe").resolve()
FFPROBE = FFMPEG.with_name("ffprobe.exe")


def authored_mix(source, destination):
    with decoded_audio(source, channels=1, ffmpeg=FFMPEG, ffprobe=FFPROBE) as (decoded, _):
        with wave.open(str(decoded), "rb") as stream:
            drums = np.frombuffer(stream.readframes(stream.getnframes()), dtype="<i2")
            drums = drums.astype(np.float64) / 32768
    seconds = np.arange(len(drums)) / 44100
    backing = 0.045 * np.sin(2 * np.pi * 110 * seconds)
    for pitch in (261.63, 329.63, 392):
        backing += (
            0.028 * np.sin(2 * np.pi * pitch * seconds) * (0.7 + 0.3 * np.cos(np.pi * seconds))
        )
    mixture = np.column_stack((drums + backing, drums + 0.9 * backing))
    gain = min(1, 0.98 / max(float(np.max(np.abs(mixture))), 1e-9))
    with wave.open(str(destination), "wb") as stream:
        stream.setparams((2, 2, 44100, 0, "NONE", "not compressed"))
        stream.writeframes((mixture * gain * 32767).round().astype("<i2").tobytes())
    return gain


def main():
    plan_path = Path("docs/benchmarks/alpha2-evaluation-plan.json")
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    records = []
    for number, row in enumerate(plan["samples"], 1):
        folder = ROOT / f"sample{number:02}"
        provenance = json.loads((folder / "provenance.json").read_text(encoding="utf-8"))
        if provenance["sample"] != row:
            raise ValueError("Downloaded sample differs from frozen selection")
        for name, expected in provenance["sha256"].items():
            if sha256_file(folder / name) != expected:
                raise ValueError("Evaluation sample changed")
        mixed = folder / "authored_mix.wav"
        gain = authored_mix(folder / "sample.wav", mixed)
        reports = {}
        for mode in MODES:
            output = folder / ("analysis-" + mode)
            existing = output / "transcription.json"
            if existing.exists():
                raise ValueError("Refusing previously evaluated results; use fresh selection")
            started = time.perf_counter()
            report = analyze(
                mixed,
                output,
                ".tools/model_weights/oaf/oaf_drums.onnx",
                threads=4,
                input_mode="mix",
                recognition_path=mode,
                ffmpeg=FFMPEG,
                ffprobe=FFPROBE,
                separation_model_dir=".tools/model_weights/spleeter",
                cache_dir=folder / ("fresh-cache-" + mode),
            )
            reports[mode] = (report, time.perf_counter() - started)
        # The reference is consumed only after all three paths completed.
        reference, unsupported = reference_events(folder / "reference.mid")
        for mode, (report, wall) in reports.items():
            metrics = evaluate(reference, [DrumEvent(**e) for e in report["original_events"]])
            records.append(
                {
                    "sample": folder.name,
                    "mode": mode,
                    "provenance": provenance,
                    "mixed_sha256": sha256_file(mixed),
                    "mix_gain": gain,
                    "metrics": metrics,
                    "unsupported_reference_event_count": len(unsupported),
                    "duration_seconds": report["duration_seconds"],
                    "total_seconds": wall,
                    "inference_seconds": report["inference_seconds"],
                    "fusion": report["fusion"],
                }
            )
            print(folder.name, mode, {k: metrics[k] for k in ("tp", "fp", "fn", "f1")}, flush=True)
        # Resume evidence only; a crash does not silently reuse partially seen references.
        Path("reports").mkdir(exist_ok=True)
        Path("reports/alpha2-quality-progress.json").write_text(
            json.dumps(records, indent=2), encoding="utf-8"
        )
    aggregate = {}
    for mode in MODES:
        selected = [r for r in records if r["mode"] == mode]
        tp, fp, fn = (sum(r["metrics"][k] for r in selected) for k in ("tp", "fp", "fn"))
        seconds = sum(r["duration_seconds"] for r in selected)
        wall = sum(r["total_seconds"] for r in selected)
        aggregate[mode] = {
            "tp": tp,
            "fp": fp,
            "fn": fn,
            "precision": tp / (tp + fp) if tp + fp else 0,
            "recall": tp / (tp + fn) if tp + fn else 0,
            "f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0,
            "duration_seconds": seconds,
            "total_seconds": wall,
            "real_time_factor": wall / seconds,
        }
    best_f1 = max(r["f1"] for r in aggregate.values())
    eligible = [mode for mode in MODES if best_f1 - aggregate[mode]["f1"] <= 0.005]
    chosen = min(eligible, key=lambda mode: aggregate[mode]["total_seconds"])
    result = {
        "plan_sha256": sha256_file(plan_path),
        "sample_count": len(plan["samples"]),
        "selection_and_policy_frozen_commit": "7c3be07",
        "default_selected": chosen,
        "micro_average": aggregate,
        "records": records,
        "hardware": "Intel Core i5-13420H; 4 inference threads, CPU only",
        "warning": plan["limitations"],
        "tolerance_seconds": 0.05,
        "audio_or_transcription_events_distributed": False,
    }
    destination = Path("docs/benchmarks/2026-12-09-alpha2-paths.json")
    destination.write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps({"selected": chosen, "micro_average": aggregate}, indent=2), flush=True)


if __name__ == "__main__":
    main()
