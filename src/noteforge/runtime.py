"""Managed runtime paths and health checks; ordinary users never choose executable paths."""

import json
import os
import shutil
from pathlib import Path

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
        return {
            "ffmpeg": shutil.which("ffmpeg") or "",
            "ffprobe": shutil.which("ffprobe") or "",
            "musescore": str(root / ".tools/musescore/App/MuseScore/bin/MuseScore4.exe"),
            "oaf": str(model_directory()),
            "spleeter": str(model_directory("spleeter-4stems-onnx")),
        }
    return {
        "ffmpeg": str(root / "components/ffmpeg/bin/ffmpeg.exe"),
        "ffprobe": str(root / "components/ffmpeg/bin/ffprobe.exe"),
        "musescore": str(data_root() / "components/musescore/App/MuseScore/bin/MuseScore4.exe"),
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
    renderer = next(e for e in manifest["external_programs"] if e["name"] == "musescore-studio")
    expected = next(a["sha256"] for a in renderer["artifacts"] if a["filename"] == "MuseScore4.exe")
    if not Path(paths["musescore"]).is_file() or sha256_file(paths["musescore"]) != expected:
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
            folder = resource_root() / "components/ffmpeg"
            for relative, expected_hash in audio["binary_hashes"].items():
                path = (folder / relative).resolve()
                if (
                    not path.is_relative_to(folder.resolve())
                    or not path.is_file()
                    or sha256_file(path) != expected_hash
                ):
                    issues.append("Чтение аудио")
                    break
    system = Path(os.environ.get("SystemRoot", "C:/Windows"))
    if not (system / "System32/WindowsPowerShell/v1.0/powershell.exe").is_file():
        issues.append("Просмотр нот")
    return sorted(set(issues))


def restore_runtime(paths, *, token, progress=None):
    """Restore approved models; a missing external program must still fail readiness."""
    ids = (("oaf-drums-onnx", "oaf"), ("spleeter-4stems-onnx", "spleeter"))
    sizes = {
        name: sum(a["size"] for a in approved_model(model_id=name)["artifacts"]) for name, _ in ids
    }
    completed, total = 0, sum(sizes.values())
    for name, key in ids:
        offset = completed

        def update(received, _size, _file, offset=offset):
            if progress:
                progress(offset + received, total)

        download_model(paths[key], name, token=token, progress=update)
        completed += sizes[name]
    missing = runtime_issues(paths)
    if missing:
        raise RuntimeError("Не удалось подготовить все компоненты: " + ", ".join(missing))
    return paths
