"""Russian command-line entry point; no inference is simulated."""

import argparse
import json
import sys
from pathlib import Path

from noteforge import __version__
from noteforge.core import CancelledError
from noteforge.models import approved_model, download_model, model_directory


def parser():
    result = argparse.ArgumentParser(description="NoteForge — Bred Studio: транскрипция ударных")
    result.add_argument("--version", action="version", version=__version__)
    commands = result.add_subparsers(dest="command", required=True)
    models = commands.add_parser("models", help="Проверенные модели")
    models.add_argument("action", choices=["info", "download"])
    models.add_argument("--name", choices=["oaf-drums-onnx", "spleeter-4stems-onnx"],
                        default="oaf-drums-onnx")
    models.add_argument(
        "--directory", type=Path,
    )
    analyze = commands.add_parser(
        "analyze", help="Распознать барабаны из дорожки или полного микса",
    )
    analyze.add_argument("source", type=Path)
    analyze.add_argument("--output", type=Path, required=True)
    analyze.add_argument("--model", type=Path,
                         default=model_directory() / "oaf_drums.onnx")
    analyze.add_argument("--bpm", type=float)
    analyze.add_argument("--time-signature", default="4/4", help="Например, 4/4 или 6/8")
    analyze.add_argument("--quantize", choices=["off", "4", "8", "16", "32"], default="16")
    analyze.add_argument("--offset", type=float, default=0)
    analyze.add_argument("--threads", type=int, default=4)
    analyze.add_argument("--segment-seconds", type=int, default=30)
    analyze.add_argument("--threshold", type=float, default=0.5)
    analyze.add_argument("--ffmpeg", type=Path)
    analyze.add_argument("--ffprobe", type=Path)
    analyze.add_argument(
        "--input-mode", choices=["isolated-drums", "mix"], default="isolated-drums",
    )
    analyze.add_argument("--separation-model-directory", type=Path,
                         default=model_directory("spleeter-4stems-onnx"))
    analyze.add_argument("--cache-directory", type=Path)
    commands.add_parser("gui", help="Открыть русский интерфейс студии")
    prepare = commands.add_parser("prepare-runtime", help=argparse.SUPPRESS)
    prepare.add_argument("--silent", action="store_true")
    probe = commands.add_parser("self-test", help="Проверить CPU, экспорт и GUI без сети")
    probe.add_argument("--output", type=Path, required=True)
    probe.add_argument("--model", type=Path, default=model_directory() / "oaf_drums.onnx")
    probe.add_argument("--separator-directory", type=Path)
    return result


def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    arguments = list(argv) if argv is not None else sys.argv[1:]
    if not arguments or arguments == ["gui"]:
        from noteforge.studio import run

        return run()
    args = parser().parse_args(arguments)
    try:
        if args.command == "prepare-runtime":
            from noteforge.bootstrap import run

            return run(args.silent)
        if args.command == "self-test":
            from noteforge.selftest import run

            print(json.dumps(run(args.output, args.model, args.separator_directory),
                             ensure_ascii=False, indent=2))
            return 0
        if args.command == "models":
            if args.action == "info":
                entry = approved_model(model_id=args.name)
                print(json.dumps({key: entry[key] for key in (
                    "name", "version", "revision", "license", "source", "obligations",
                )}, ensure_ascii=False, indent=2))
            else:
                directory = args.directory or model_directory(args.name)
                print(f"Модель проверена: {download_model(directory, args.name)}")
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
            input_mode=args.input_mode, separation_model_dir=args.separation_model_directory,
            cache_dir=args.cache_directory,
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
