"""Russian command-line entry point; no inference is simulated."""

import argparse
import json
import sys
from pathlib import Path

from noteforge import __version__
from noteforge.core import CancelledError
from noteforge.models import approved_model, download_model, resource_root


def parser():
    result = argparse.ArgumentParser(description="NoteForge — Bred Studio: транскрипция ударных")
    result.add_argument("--version", action="version", version=__version__)
    commands = result.add_subparsers(dest="command", required=True)
    models = commands.add_parser("models", help="Проверенные модели")
    models.add_argument("action", choices=["info", "download"])
    models.add_argument(
        "--directory", type=Path, default=resource_root() / ".tools/model_weights/oaf",
    )
    analyze = commands.add_parser("analyze", help="Распознать изолированную барабанную дорожку")
    analyze.add_argument("source", type=Path)
    analyze.add_argument("--output", type=Path, required=True)
    analyze.add_argument("--model", type=Path,
                         default=resource_root() / ".tools/model_weights/oaf/oaf_drums.onnx")
    analyze.add_argument("--bpm", type=float)
    analyze.add_argument("--time-signature", default="4/4", help="Например, 4/4 или 6/8")
    analyze.add_argument("--quantize", choices=["off", "4", "8", "16", "32"], default="16")
    analyze.add_argument("--offset", type=float, default=0)
    analyze.add_argument("--threads", type=int, default=4)
    analyze.add_argument("--segment-seconds", type=int, default=30)
    analyze.add_argument("--threshold", type=float, default=0.5)
    analyze.add_argument("--ffmpeg", type=Path)
    analyze.add_argument("--ffprobe", type=Path)
    return result


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = parser().parse_args(argv)
    try:
        if args.command == "models":
            if args.action == "info":
                entry = approved_model()
                print(json.dumps({key: entry[key] for key in (
                    "name", "version", "revision", "license", "source", "obligations",
                )}, ensure_ascii=False, indent=2))
            else:
                print(f"Модель проверена: {download_model(args.directory)}")
            return 0
        from noteforge.pipeline import analyze

        try:
            beats, beat_type = (int(value) for value in args.time_signature.split("/"))
        except ValueError as error:
            raise ValueError("Размер задаётся как 4/4, 3/4 или 6/8") from error
        report = analyze(
            args.source, args.output, args.model, bpm=args.bpm,
            beats=beats, beat_type=beat_type,
            subdivision=None if args.quantize == "off" else int(args.quantize),
            offset_seconds=args.offset, threads=args.threads,
            segment_seconds=args.segment_seconds, threshold=args.threshold,
            ffmpeg=args.ffmpeg, ffprobe=args.ffprobe,
            progress=lambda stage, value: print(f"{stage}: {value:.0%}", file=sys.stderr),
        )
        print(f"Событий: {report['event_count']}; результат: {args.output}")
        for warning in report["warnings"]:
            print(f"Предупреждение: {warning}", file=sys.stderr)
        return 0
    except (KeyboardInterrupt, CancelledError):
        print("Обработка отменена", file=sys.stderr)
        return 130
    except (ValueError, OSError, RuntimeError) as error:
        print(f"Ошибка: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
