"""Rasterize real PDF pages with the Windows system renderer; no PDF library is bundled."""

import base64
import json
import os
import tempfile
from pathlib import Path

from noteforge.audio import run_process
from noteforge.models import resource_root


def pdf_page(source, destination=None, *, page=0, width=1100, token=None):
    source = Path(source).resolve(strict=True)
    with source.open("rb") as stream:
        header = stream.read(5)
    if header != b"%PDF-":
        raise ValueError("Файл партитуры повреждён")
    if not isinstance(page, int) or page < 0 or not 128 <= width <= 4096:
        raise ValueError("Недопустимый номер страницы или масштаб")
    program = Path(os.environ.get("SystemRoot", "C:/Windows")) / (
        "System32/WindowsPowerShell/v1.0/powershell.exe"
    )
    if os.name != "nt" or not program.is_file():
        raise RuntimeError("Средство просмотра партитуры доступно в Windows 10/11")
    script = (resource_root() / "resources/render_pdf_page.ps1").read_text(encoding="utf-8")
    # Data is encoded independently of the executable script. A filename can never
    # become a PowerShell command, including quotes, semicolons and dollar signs.
    def invoke(temporary=None):
        request = json.dumps({"source": str(source), "destination": temporary,
                              "page": page, "width": width}, ensure_ascii=True)
        payload = base64.b64encode(request.encode("utf-8")).decode("ascii")
        prefix = ("$env:NOTEFORGE_PDF_REQUEST=[Text.Encoding]::UTF8.GetString("
                  f"[Convert]::FromBase64String('{payload}'));\n")
        command = base64.b64encode((prefix + script).encode("utf-16-le")).decode("ascii")
        output = run_process([program, "-NoProfile", "-NonInteractive", "-EncodedCommand",
                              command], token, timeout=60)
        return json.loads(output.decode("utf-8-sig"))

    if destination is None:
        return invoke()
    destination = Path(destination).resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="noteforge-pdf-", dir=destination.parent) as work:
        temporary = Path(work) / "page.png"
        result = invoke(str(temporary))
        if not temporary.is_file() or temporary.read_bytes()[:8] != b"\x89PNG\r\n\x1a\n":
            raise ValueError("Не удалось подготовить страницу партитуры")
        temporary.replace(destination)
    return result
