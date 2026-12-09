import gc
import os
import time
from pathlib import Path
from tkinter import filedialog, ttk

import pytest

from noteforge.models import sha256_file
from noteforge.studio import Studio


def wait_for(app, condition, seconds=45):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        app.update()
        if condition():
            return
        if app.error_text.get():
            pytest.fail(app.error_text.get())
        time.sleep(0.02)
    pytest.fail("The real application operation timed out")


def test_home_has_no_technical_inputs_and_editor_is_separate(tmp_path, monkeypatch):
    monkeypatch.setenv("NOTEFORGE_DATA_DIR", str(tmp_path))
    monkeypatch.setattr("noteforge.studio.runtime_issues", lambda _: [])
    app = Studio()
    app.withdraw()
    try:
        wait_for(app, lambda: app.app_ready)
        assert app.screen == "home"
        assert app.analyze_button.label == "Распознать"
        assert not app.editor.winfo_ismapped()
        assert not app.diagnostics.winfo_ismapped()
        assert not any(isinstance(w, (ttk.Entry, ttk.Combobox))
                       for w in app.screens["home"].winfo_children())
        assert app.tree.cget("displaycolumns") == ("time", "instrument", "velocity")
    finally:
        app.destroy()
        app = None
        gc.collect()


@pytest.mark.skipif(os.environ.get("NOTEFORGE_SYSTEM_PDF_TEST") != "1",
                    reason="Approved local models/FFmpeg/MuseScore and Windows PDF broker required")
def test_real_studio_preview_recognition_embedded_score_exports_and_project(tmp_path, monkeypatch):
    source = Path(".tools/evaluation/egmd/synthetic_mix.wav").resolve()
    if not source.is_file():
        pytest.skip("Licensed local evaluation fixture required")
    monkeypatch.setenv("NOTEFORGE_DATA_DIR", str(tmp_path / "appdata"))
    app = Studio()
    app.withdraw()
    try:
        wait_for(app, lambda: app.app_ready)
        app.select_audio(source)
        wait_for(app, lambda: bool(app.preview))
        assert app.preview["duration_seconds"] == pytest.approx(4)
        assert app.preview["waveform"]
        assert app.preview["title"]
        app.start_analysis()
        wait_for(app, lambda: app.screen == "result" and app.score.photo is not None)
        assert app.report["event_count"] > 0
        assert app.current_pdf.is_file()
        assert app.score.pages >= 1
        assert app.score.document == app.current_pdf
        destination = tmp_path / "экспорт.pdf"
        monkeypatch.setattr(filedialog, "asksaveasfilename", lambda **_: str(destination))
        app.export("pdf")
        assert sha256_file(destination) == sha256_file(app.current_pdf)
        destination = tmp_path / "минусовка.wav"
        app.export_audio(True)
        assert sha256_file(destination) == sha256_file(app.output / "backing.wav")
        app.tree.selection_set("0")
        app.select_event()
        app.edit_velocity.set("70")
        app.edit_event(False)
        destination = tmp_path / "проект.nforge"
        app.save_project()
        app.edited = []
        monkeypatch.setattr(filedialog, "askopenfilename", lambda **_: str(destination))
        app.open_project()
        wait_for(app, lambda: app.screen == "result" and not app.score_dirty)
        assert app.edited[0].velocity == 70
        assert app.analysis_source == str(source)
        assert app.current_pdf.is_file()
        assert app.score.document == app.current_pdf
    finally:
        app.token.cancel()
        app.player.close()
        app.destroy()
        app = None
        gc.collect()
