import os
import time
import wave
from pathlib import Path
from tkinter import filedialog, messagebox

import pytest

from noteforge.core import DrumEvent, MusicalGrid
from noteforge.projects import ProjectRepository
from noteforge.ui import Studio

pytestmark = pytest.mark.skipif(os.name != "nt", reason="Windows desktop test")


@pytest.fixture(scope="module")
def studio_root(tmp_path_factory):
    environment = pytest.MonkeyPatch()
    environment.setenv("NOTEFORGE_DATA_DIR", str(tmp_path_factory.mktemp("studio")))
    app = Studio()
    app.withdraw()
    yield app
    app.player.close()
    app.destroy()
    environment.undo()


@pytest.fixture
def studio(studio_root, tmp_path, monkeypatch):
    monkeypatch.setenv("NOTEFORGE_DATA_DIR", str(tmp_path / "appdata"))
    monkeypatch.setattr(messagebox, "showerror", lambda *args: pytest.fail(str(args)))
    studio_root.report = None
    studio_root.output = None
    return studio_root


@pytest.mark.parametrize("subdivision", ["Выкл.", "32"])
def test_editor_undo_and_project_roundtrip_preserve_originals(
    studio, tmp_path, monkeypatch, subdivision,
):
    raw = DrumEvent(1, "snare", 38, 90)
    studio.load_result({"original_events": [raw.to_dict()], "grid": vars(MusicalGrid()),
                        "source_sha256": "a" * 64, "duration_seconds": 4,
                        "warnings": [], "waveform": []}, tmp_path)
    studio.tree.selection_set("0")
    studio.select_event()
    studio.edit_velocity.set("70")
    studio.edit_event(False)
    assert studio.original == [raw]
    assert studio.edited[0].velocity == 70
    studio.offset.set("0.125")
    studio.subdivision.set(subdivision)
    studio.undo()
    assert studio.edited[0].velocity == 90
    studio.redo()
    assert studio.edited[0].velocity == 70
    project = tmp_path / "Проверка.nforge"
    monkeypatch.setattr(filedialog, "asksaveasfilename", lambda **_kwargs: str(project))
    studio.save_project()
    restored = ProjectRepository().load(project)
    assert restored.original_events == [raw]
    assert restored.edited_events[0].velocity == 70
    assert restored.grid.offset_seconds == 0.125
    assert restored.subdivision == (None if subdivision == "Выкл." else 32)
    monkeypatch.setattr(filedialog, "askopenfilename", lambda **_kwargs: str(project))
    studio.offset.set("0")
    studio.subdivision.set("8")
    studio.player.path = tmp_path / "previous-project.wav"
    studio.open_project()
    assert studio.player.path is None
    assert studio.position_label.cget("text") == "0:00 / 0:04"
    assert studio.offset.get() == "0.125"
    assert studio.subdivision.get() == subdivision
    assert studio._quantized() == restored.quantized_events
    studio.settings_dialog()
    studio.update_idletasks()
    for window in studio.winfo_children():
        if window.winfo_class() == "Toplevel":
            window.destroy()


def test_gui_runs_actual_cpu_pipeline_in_worker(studio, tmp_path):
    import shutil

    if not shutil.which("ffmpeg") or not Path(studio.settings["oaf"], "oaf_drums.onnx").is_file():
        pytest.skip("External FFmpeg and approved model required")
    source = tmp_path / "тишина.wav"
    with wave.open(str(source), "wb") as audio:
        audio.setparams((1, 2, 44100, 0, "NONE", "not compressed"))
        audio.writeframes(bytes(44100 * 2))
    studio.source.set(str(source))
    studio.mode.set("Только барабаны")
    studio.start_analysis()
    deadline = time.monotonic() + 30
    while studio.report is None and time.monotonic() < deadline:
        studio.update()
        time.sleep(0.02)
    assert studio.report is not None
    assert studio.report["event_count"] == 0
    assert (studio.output / "transcription.json").is_file()
    assert (studio.output / "original.mid").is_file()
    assert studio.analysis_source == str(source.resolve())
    assert studio.elapsed.get().startswith("Прошло ")


def test_selecting_next_input_does_not_change_saved_project_source(studio, tmp_path, monkeypatch):
    analyzed = tmp_path / "исходный.wav"
    pending = tmp_path / "следующий.wav"
    studio.load_result({"original_events": [], "grid": vars(MusicalGrid()),
                        "source_sha256": "a" * 64, "duration_seconds": 4,
                        "warnings": [], "waveform": []}, tmp_path, source_path=analyzed)
    studio.source.set(str(pending))
    path = tmp_path / "сохранённый.nforge"
    monkeypatch.setattr(filedialog, "asksaveasfilename", lambda **_kwargs: str(path))
    studio.save_project()
    project = ProjectRepository().load(path)
    assert project.source_path == str(analyzed)
    assert project.source_sha256 == "a" * 64


def test_cancel_after_real_inference_progress_keeps_no_partial_result(studio, tmp_path):
    import shutil

    if not shutil.which("ffmpeg") or not Path(studio.settings["oaf"], "oaf_drums.onnx").is_file():
        pytest.skip("External FFmpeg and approved model required")
    source = tmp_path / "длинная тишина.wav"
    with wave.open(str(source), "wb") as audio:
        audio.setparams((1, 2, 44100, 0, "NONE", "not compressed"))
        audio.writeframes(bytes(90 * 44100 * 2))
    studio.source.set(str(source))
    studio.mode.set("Только барабаны")
    studio.start_analysis()
    cancelled = False
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        studio.update()
        if studio.status.get().startswith("Распознавание") and studio.progress["value"] > 0:
            studio.token.cancel()
            cancelled = True
        if studio.status.get() == "Обработка отменена" or studio.report is not None:
            break
        time.sleep(0.01)
    studio.worker.join(timeout=5)
    assert cancelled
    assert studio.status.get() == "Обработка отменена"
    assert studio.report is None
    assert list((tmp_path / "appdata/results").iterdir()) == []


def test_repeated_pdf_export_keeps_running_renderer_input(studio, tmp_path, monkeypatch):
    import threading

    from noteforge.models import data_root

    preview = data_root() / "preview.musicxml"
    preview.parent.mkdir(parents=True, exist_ok=True)
    preview.write_text("renderer input", encoding="utf-8")
    entered, finish = threading.Event(), threading.Event()

    def render():
        entered.set()
        finish.wait(timeout=5)
        return preview.read_text(encoding="utf-8")

    notices = []
    monkeypatch.setattr(messagebox, "showinfo", lambda *args: notices.append(args))
    monkeypatch.setattr(filedialog, "asksaveasfilename", lambda **kwargs: pytest.fail(
        "A second export must not open a dialog or rewrite the renderer input"
    ))
    studio._run(render, lambda _: None)
    assert entered.wait(timeout=5)
    try:
        studio.export("pdf")
        assert notices
        assert preview.read_text(encoding="utf-8") == "renderer input"
    finally:
        finish.set()
        studio.worker.join(timeout=5)
        studio.update()
