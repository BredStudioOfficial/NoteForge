"""Only explicitly approved, checksum-pinned commercial models can be loaded."""

import hashlib
import json
import os
import sys
import tempfile
import urllib.request
from pathlib import Path

MODEL_ID = "oaf-drums-onnx"


def resource_root():
    if getattr(sys, "frozen", False):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parents[2]


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def approved_model(root=None):
    root = Path(root) if root else resource_root()
    manifest = json.loads((root / "license_manifest.json").read_text(encoding="utf-8"))
    approvals = json.loads((root / "model_approvals.json").read_text(encoding="utf-8"))
    if manifest.get("policy") != "commercial-2026-12-07":
        raise ValueError("Лицензионная политика не подтверждена")
    entry = next((item for item in manifest["models"] if item["name"] == MODEL_ID), None)
    if not entry or not entry.get("notices") or not entry.get("evidence"):
        raise ValueError("Лицензионные документы модели не подтверждены")
    artifact = entry["artifacts"][0]
    expected = {key: entry[key] for key in ("version", "revision")}
    expected["sha256"] = artifact["sha256"]
    if (
        entry.get("status") != "approved" or entry.get("license") != "Apache-2.0"
        or entry.get("commercial_use") is not True or entry.get("redistribution") is not True
        or entry.get("noteforge_source_disclosure") is not False
        or entry.get("fees_required") is not False or approvals.get(MODEL_ID) != expected
    ):
        raise ValueError("Модель не допущена для коммерческого NoteForge")
    for notice in entry["notices"]:
        path = (root / notice["path"]).resolve()
        if not path.is_relative_to(root.resolve()) or sha256_file(path) != notice["sha256"]:
            raise ValueError("Лицензионные уведомления модели отсутствуют или изменены")
    return entry


def verify_model(path):
    entry = approved_model()
    artifact = entry["artifacts"][0]
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError("Модель не установлена. Выполните команду models download.")
    if path.stat().st_size != artifact["size"] or sha256_file(path) != artifact["sha256"]:
        raise ValueError("Контрольная сумма OAF-модели не совпадает")
    return path


def download_model(directory):
    entry = approved_model()
    artifact = entry["artifacts"][0]
    if not artifact["url"].startswith("https://huggingface.co/"):
        raise ValueError("Источник модели не разрешён")
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / artifact["filename"]
    if destination.exists():
        return verify_model(destination)
    descriptor, temporary = tempfile.mkstemp(dir=directory, suffix=".part")
    try:
        with os.fdopen(descriptor, "wb") as stream:
            with urllib.request.urlopen(artifact["url"], timeout=60) as response:
                total = 0
                while block := response.read(64 * 1024):
                    total += len(block)
                    if total > artifact["size"]:
                        raise ValueError("Превышен ожидаемый размер модели")
                    stream.write(block)
        verify_model(temporary)
        Path(temporary).replace(destination)
        for notice in entry["notices"]:
            source = resource_root() / notice["path"]
            (directory / source.name).write_bytes(source.read_bytes())
    finally:
        Path(temporary).unlink(missing_ok=True)
    return destination
