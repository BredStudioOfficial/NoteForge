"""Only explicitly approved, checksum-pinned commercial models can be loaded."""

import hashlib
import json
import os
import sys
import tempfile
import urllib.request
from pathlib import Path

MODEL_ID = "oaf-drums-onnx"


def is_packaged():
    return bool(getattr(sys, "frozen", False) or "__compiled__" in globals())


def resource_root():
    if is_packaged():
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    return Path(__file__).resolve().parents[2]


def data_root():
    if os.environ.get("NOTEFORGE_DATA_DIR"):
        return Path(os.environ["NOTEFORGE_DATA_DIR"]).resolve()
    if is_packaged():
        return (
            Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData/Local"))
            / "BredStudio/NoteForge"
        )
    return resource_root() / ".tools/appdata"


def model_directory(model_id=MODEL_ID):
    name = "oaf" if model_id == MODEL_ID else "spleeter"
    if is_packaged():
        return data_root() / "models" / name
    return resource_root() / ".tools/model_weights" / name


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def approved_model(root=None, model_id=MODEL_ID):
    root = Path(root) if root else resource_root()
    manifest = json.loads((root / "license_manifest.json").read_text(encoding="utf-8"))
    approvals = json.loads((root / "model_approvals.json").read_text(encoding="utf-8"))
    if manifest.get("policy") != "commercial-2026-12-07":
        raise ValueError("Лицензионная политика не подтверждена")
    entry = next((item for item in manifest["models"] if item["name"] == model_id), None)
    if not entry or not entry.get("notices") or not entry.get("evidence"):
        raise ValueError("Лицензионные документы модели не подтверждены")
    expected = {key: entry[key] for key in ("version", "revision")}
    expected["artifacts"] = {a["filename"]: a["sha256"] for a in entry["artifacts"]}
    if (
        entry.get("status") != "approved"
        or entry.get("license") not in ("Apache-2.0", "MIT AND Apache-2.0")
        or entry.get("commercial_use") is not True
        or entry.get("redistribution") is not True
        or entry.get("noteforge_source_disclosure") is not False
        or entry.get("fees_required") is not False
        or approvals.get(model_id) != expected
    ):
        raise ValueError("Модель не допущена для коммерческого NoteForge")
    for notice in entry["notices"]:
        path = (root / notice["path"]).resolve()
        if not path.is_relative_to(root.resolve()) or sha256_file(path) != notice["sha256"]:
            raise ValueError("Лицензионные уведомления модели отсутствуют или изменены")
    return entry


def verify_model(path, model_id=MODEL_ID, filename=None):
    entry = approved_model(model_id=model_id)
    artifact = next(
        (a for a in entry["artifacts"] if a["filename"] == (filename or Path(path).name)),
        None,
    )
    if artifact is None and model_id == MODEL_ID and filename is None:
        artifact = entry["artifacts"][0]  # OAF may be stored under a user-chosen local name.
    if artifact is None:
        raise ValueError("Файл модели отсутствует в одобренном реестре")
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError("Модель не установлена. Выполните команду models download.")
    if path.stat().st_size != artifact["size"] or sha256_file(path) != artifact["sha256"]:
        raise ValueError("Контрольная сумма модели не совпадает")
    return path


def download_model(directory, model_id=MODEL_ID):
    entry = approved_model(model_id=model_id)
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    results = []
    for artifact in entry["artifacts"]:
        if (
            not artifact["url"].startswith("https://huggingface.co/")
            or Path(artifact["filename"]).name != artifact["filename"]
        ):
            raise ValueError("Источник или имя модели не разрешены")
        results.append(_download_artifact(directory, model_id, artifact))
    for notice in entry["notices"]:
        source = resource_root() / notice["path"]
        (directory / source.name).write_bytes(source.read_bytes())
    return results[0] if len(results) == 1 else results


def _download_artifact(directory, model_id, artifact):
    destination = directory / artifact["filename"]
    if destination.exists():
        return verify_model(destination, model_id, artifact["filename"])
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
        verify_model(temporary, model_id, artifact["filename"])
        Path(temporary).replace(destination)
    finally:
        Path(temporary).unlink(missing_ok=True)
    return destination
