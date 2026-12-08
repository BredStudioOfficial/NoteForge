"""Independent external MuseScore CLI; no MuseScore code is linked into NoteForge."""

import json
import tempfile
from pathlib import Path

from noteforge.audio import executable, run_process
from noteforge.models import resource_root, sha256_file


def render_pdf(musicxml, destination, musescore, token=None):
    source, destination = Path(musicxml).resolve(), Path(destination).resolve()
    if not source.is_file():
        raise FileNotFoundError("MusicXML не найден")
    if destination.exists():
        raise FileExistsError("PDF уже существует. Выберите новое имя.")
    program = executable("MuseScore", musescore)
    manifest = json.loads((resource_root() / "license_manifest.json").read_text(encoding="utf-8"))
    entry = next(
        (e for e in manifest.get("external_programs", []) if e["name"] == "musescore-studio"), None
    )
    if not entry or entry.get("status") != "approved" or entry.get("bundled"):
        raise ValueError("Внешний MuseScore не прошёл лицензионный аудит")
    accepted = {a["sha256"] for a in entry["artifacts"] if a["filename"] == "MuseScore4.exe"}
    if sha256_file(program) not in accepted:
        raise ValueError(
            "Эта сборка MuseScore не проверена; требуется обновление лицензионного реестра"
        )
    help_text = run_process([program, "--help"], token, timeout=30).decode(
        "utf-8", errors="replace"
    )
    if "--export-to" not in help_text:
        raise ValueError("Эта версия MuseScore не поддерживает проверенный параметр --export-to")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="noteforge-render-", dir=destination.parent) as work:
        temporary = Path(work) / "score.pdf"
        run_process([program, "--export-to", temporary, source], token, timeout=180)
        if not temporary.is_file() or temporary.read_bytes()[:5] != b"%PDF-":
            raise ValueError("MuseScore не создал корректный PDF")
        temporary.rename(destination)
    return destination
