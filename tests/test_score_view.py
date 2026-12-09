import gc
import os
import time
import tkinter as tk

import pytest
from test_pdf_view import authored_pdf

from noteforge.score_view import ScoreViewer

pytestmark = pytest.mark.skipif(os.environ.get("NOTEFORGE_SYSTEM_PDF_TEST") != "1",
                                reason="Windows PDF broker outside sandbox required")


def wait_for(root, condition):
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        root.update()
        if condition():
            return
        time.sleep(0.02)
    pytest.fail("The real PDF page was not displayed in time")


def test_real_score_pages_zoom_and_fullscreen(tmp_path, monkeypatch):
    monkeypatch.setenv("NOTEFORGE_DATA_DIR", str(tmp_path / "appdata"))
    source = authored_pdf(tmp_path / "партитура.pdf")
    root = tk.Tk()
    root.withdraw()
    viewer = ScoreViewer(root)
    viewer.pack(fill="both", expand=True)
    try:
        viewer.show_document(source)
        wait_for(root, lambda: viewer.page_label.get() == "1 / 2")
        assert viewer.photo.width() == 1100
        viewer.turn(1)
        wait_for(root, lambda: viewer.page_label.get() == "2 / 2")
        viewer.scale(-20)
        wait_for(root, lambda: viewer.photo.width() == 880)
        assert viewer.page == 1
        viewer.fullscreen()
        root.update()
        dialogs = [w for w in viewer.winfo_children() if isinstance(w, tk.Toplevel)]
        assert len(dialogs) == 1
        wait_for(root, lambda: dialogs[0].attributes("-fullscreen"))
        dialogs[0].destroy()
    finally:
        root.destroy()
        root, viewer = None, None
        gc.collect()
