"""Installer/startup preparation with real transfers and an offline CPU/PDF check."""

import json
import logging
import queue
import shutil
import sys
import tempfile
import threading
import time
import tkinter as tk
import wave
from pathlib import Path
from tkinter import ttk

from noteforge import __version__
from noteforge.core import CancellationToken, CancelledError
from noteforge.logging_setup import configure_logging
from noteforge.models import data_root
from noteforge.pdf_view import pdf_page
from noteforge.pipeline import analyze
from noteforge.runtime import restore_runtime, runtime_issues, runtime_paths
from noteforge.windows_ui import enable_dpi


def prepare(token, progress=None, paths=None):
    """Return success only after the actual local inference/export/viewer pipeline."""
    if sys.platform != "win32" or sys.getwindowsversion().build < 10240:
        raise RuntimeError("Требуется Windows 10 или Windows 11, 64-разрядная версия")
    directory = data_root()
    directory.mkdir(parents=True, exist_ok=True)
    paths = paths if paths is not None else runtime_paths()
    if progress:
        progress("Проверяем компоненты", None)
    if runtime_issues(paths):
        if shutil.disk_usage(directory).free < 2 * 1024**3:
            raise OSError("Для подготовки компонентов требуется 2 ГБ свободного места")
        restore_runtime(
            paths,
            token=token,
            progress=lambda received, total: progress(
                f"Подготовлено {received / 1048576:.1f} из {total / 1048576:.1f} МБ",
                received / max(1, total),
            )
            if progress
            else None,
        )
    token.check()
    if progress:
        progress("Проверяем локальную обработку и создание нот", None)
    # Authored silence is a health fixture, never a recognition quality score.
    with tempfile.TemporaryDirectory(prefix="noteforge-check-", dir=directory) as work:
        folder = Path(work)
        source = folder / "silence.wav"
        with wave.open(str(source), "wb") as stream:
            stream.setnchannels(2)
            stream.setsampwidth(2)
            stream.setframerate(44100)
            stream.writeframes(bytes(44100 * 4))
        report = analyze(
            source,
            folder / "result",
            Path(paths["oaf"]) / "oaf_drums.onnx",
            bpm=120,
            threads=2,
            segment_seconds=1,
            token=token,
            ffmpeg=paths["ffmpeg"],
            ffprobe=paths["ffprobe"],
            input_mode="mix",
            separation_model_dir=paths["spleeter"],
            notation_program=paths["musescore"],
            progress=progress,
        )
        page = pdf_page(folder / "result/score.pdf", folder / "page.png", width=256, token=token)
        token.check()
        if report["event_count"] != 0 or page["pages"] < 1:
            raise RuntimeError("Проверка компонентов завершилась с ошибкой")
    return {
        "version": __version__,
        "passed": True,
        "cpu_inference": True,
        "midi_musicxml_pdf": True,
        "system_pdf": True,
    }


def run(silent=False):
    configure_logging()
    logger = logging.getLogger("noteforge.setup")
    output = data_root() / "logs/runtime-preparation.json"
    token = CancellationToken()

    def perform(progress=None):
        started = time.monotonic()
        try:
            report = prepare(token, progress)
            code = 0
        except CancelledError:
            report, code = {"version": __version__, "passed": False, "cancelled": True}, 130
        except Exception:
            logger.exception("Runtime preparation failed")
            report, code = {"version": __version__, "passed": False}, 1
        report["elapsed_seconds"] = round(time.monotonic() - started, 2)
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        return code

    if silent:
        return perform()
    enable_dpi()
    root = tk.Tk()
    root.title("Подготовка NoteForge")
    root.configure(background="#13151b")
    root.geometry("620x320")
    root.resizable(False, False)
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure("TProgressbar", background="#916bff", troughcolor="#20232d")
    title = tk.Label(
        root,
        text="Готовим NoteForge",
        background="#13151b",
        foreground="#edf0fa",
        font=("Segoe UI", 23, "bold"),
    )
    title.pack(pady=(30, 18))
    status = tk.StringVar(value="Проверяем компоненты")
    tk.Label(
        root,
        textvariable=status,
        background="#13151b",
        foreground="#a5acc2",
        font=("Segoe UI", 11),
        wraplength=560,
    ).pack(padx=25, pady=10)
    bar = ttk.Progressbar(root, length=550, maximum=1)
    bar.pack(pady=18)
    messages = queue.Queue()
    state = {"code": 1, "running": False}

    def cancel():
        if state["running"]:
            token.cancel()
            status.set("Отменяем подготовку. Завершаем текущую операцию…")
        else:
            root.destroy()

    button = tk.Button(
        root,
        text="Отмена",
        command=cancel,
        background="#2c303d",
        foreground="#edf0fa",
        relief="flat",
        padx=24,
        pady=8,
    )
    button.pack()

    def start():
        nonlocal token
        token = CancellationToken()
        state["running"] = True
        button.configure(text="Отмена", command=cancel)

        def worker():
            messages.put(
                ("done", perform(lambda stage, value: messages.put(("progress", stage, value))))
            )

        threading.Thread(target=worker, daemon=True).start()

    def poll():
        while not messages.empty():
            item = messages.get_nowait()
            if item[0] == "progress":
                status.set(item[1])
                if item[2] is None:
                    bar.configure(mode="indeterminate")
                    bar.start(16)
                else:
                    bar.stop()
                    bar.configure(mode="determinate", value=item[2])
            else:
                bar.stop()
                state.update(code=item[1], running=False)
                if item[1] in (0, 130):
                    root.destroy()
                    return
                status.set(
                    "Не удалось подготовить компоненты. Проверьте подключение "
                    "к Интернету и свободное место. Подробности сохранены в журнале."
                )
                button.configure(text="Повторить", command=start)
        root.after(100, poll)

    root.protocol("WM_DELETE_WINDOW", cancel)
    root.after(100, poll)
    root.after(150, start)
    root.mainloop()
    return state["code"]
