"""Managed runtime paths and health checks; ordinary users never choose executable paths."""

import json
import os
import shutil
from pathlib import Path

from noteforge.components import (
    install_renderer,
    renderer_approval,
    repair_audio,
    verify_audio,
    verify_renderer,
)
from noteforge.models import (
    approved_model,
    data_root,
    download_model,
    is_packaged,
    model_directory,
    resource_root,
    sha256_file,
    verify_model,
)


def runtime_paths():
    root = resource_root()
    if not is_packaged():
        managed = data_root() / "components/musescore/MuseScore 4/bin/MuseScore4.exe"
        return {
            "ffmpeg": shutil.which("ffmpeg") or "",
            "ffprobe": shutil.which("ffprobe") or "",
            "musescore": str(
                managed
                if managed.is_file()
                else root / ".tools/musescore/App/MuseScore/bin/MuseScore4.exe"
            ),
            "oaf": str(model_directory()),
            "spleeter": str(model_directory("spleeter-4stems-onnx")),
        }
    return {
        "ffmpeg": str(root / "components/ffmpeg/bin/ffmpeg.exe"),
        "ffprobe": str(root / "components/ffmpeg/bin/ffprobe.exe"),
        "musescore": str(data_root() / "components/musescore/MuseScore 4/bin/MuseScore4.exe"),
        "oaf": str(model_directory()),
        "spleeter": str(model_directory("spleeter-4stems-onnx")),
    }


def runtime_issues(paths):
    issues = []
    for model_id, key in (("oaf-drums-onnx", "oaf"), ("spleeter-4stems-onnx", "spleeter")):
        try:
            for artifact in approved_model(model_id=model_id)["artifacts"]:
                verify_model(
                    Path(paths[key]) / artifact["filename"], model_id, artifact["filename"]
                )
        except (OSError, ValueError):
            issues.append("Обработка музыки")
    manifest = json.loads((resource_root() / "license_manifest.json").read_text(encoding="utf-8"))
    if not renderer_ready(paths["musescore"]):
        issues.append("Создание нот")
    if not all(Path(paths[key]).is_file() for key in ("ffmpeg", "ffprobe")):
        issues.append("Чтение аудио")
    if is_packaged():
        audio = next(
            (
                e
                for e in manifest.get("redistributed_programs", [])
                if e["name"] == "ffmpeg-audio" and e["status"] == "approved"
            ),
            None,
        )
        if not audio:
            issues.append("Чтение аудио")
        else:
            try:
                verify_audio(resource_root() / "components/ffmpeg", audio)
            except (OSError, ValueError):
                issues.append("Чтение аудио")
    system = Path(os.environ.get("SystemRoot", "C:/Windows"))
    if not (system / "System32/WindowsPowerShell/v1.0/powershell.exe").is_file():
        issues.append("Просмотр нот")
    return sorted(set(issues))


def renderer_ready(program):
    program = Path(program)
    try:
        if program.parent.parent.name == "MuseScore 4":
            verify_renderer(program.parents[2])
        else:
            entry, _ = renderer_approval()
            accepted = {
                a["sha256"] for a in entry["artifacts"] if a["filename"] == "MuseScore4.exe"
            }
            if not program.is_file() or sha256_file(program) not in accepted:
                return False
        return True
    except (OSError, ValueError):
        return False


def restore_runtime(paths, *, token, progress=None):
    """Restore approved models and the independent publisher-provided score engine."""
    if is_packaged():
        manifest = json.loads(
            (resource_root() / "license_manifest.json").read_text(encoding="utf-8")
        )
        audio = next(e for e in manifest["redistributed_programs"] if e["name"] == "ffmpeg-audio")
        repair_audio(resource_root(), audio, token)
    ids = (("oaf-drums-onnx", "oaf"), ("spleeter-4stems-onnx", "spleeter"))
    sizes = {
        name: sum(a["size"] for a in approved_model(model_id=name)["artifacts"]) for name, _ in ids
    }
    needs_renderer = not renderer_ready(paths["musescore"])
    renderer, _ = renderer_approval()
    renderer_size = (
        next(a["size"] for a in renderer["artifacts"] if a["filename"].endswith(".msi"))
        if needs_renderer
        else 0
    )
    completed, total = 0, sum(sizes.values()) + renderer_size
    for name, key in ids:
        offset = completed

        def update(received, _size, _file, offset=offset):
            if progress:
                progress(offset + received, total)

        download_model(paths[key], name, token=token, progress=update)
        completed += sizes[name]
    if needs_renderer:
        program = install_renderer(
            data_root() / "components/musescore",
            token,
            lambda received, _size: progress(completed + received, total) if progress else None,
        )
        paths["musescore"] = str(program)
    missing = runtime_issues(paths)
    if missing:
        raise RuntimeError("Не удалось подготовить все компоненты: " + ", ".join(missing))
    return paths
