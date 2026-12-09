"""Responsive in-app viewer of real PDF pages rendered by Windows."""

import logging
import queue
import threading
import tkinter as tk
from tkinter import ttk

from noteforge.core import CancellationToken, CancelledError
from noteforge.models import data_root, sha256_file
from noteforge.pdf_view import pdf_page


class ScoreViewer(ttk.Frame):
    def __init__(self, parent, *, fullscreen_button=True):
        super().__init__(parent)
        self.document = None
        self.page, self.pages, self.zoom = 0, 0, 100
        self.photo = None
        self.worker = None
        self.token = CancellationToken()
        self.messages = queue.Queue()
        self.serial = 0
        self.pending = False
        self.closed = False
        self.page_label = tk.StringVar(self, value="Партитура")
        self.zoom_label = tk.StringVar(self, value="100%")
        toolbar = ttk.Frame(self, padding=(0, 4))
        toolbar.pack(fill="x")
        self.previous = ttk.Button(toolbar, text="←", width=4, command=lambda: self.turn(-1))
        self.previous.pack(side="left")
        ttk.Label(toolbar, textvariable=self.page_label, width=17, anchor="center").pack(
            side="left"
        )
        self.next = ttk.Button(toolbar, text="→", width=4, command=lambda: self.turn(1))
        self.next.pack(side="left")
        if fullscreen_button:
            ttk.Button(toolbar, text="На весь экран", command=self.fullscreen).pack(side="right")
        ttk.Button(toolbar, text="+", width=3, command=lambda: self.scale(10)).pack(side="right")
        ttk.Label(toolbar, textvariable=self.zoom_label, width=6, anchor="center").pack(
            side="right"
        )
        ttk.Button(toolbar, text="−", width=3, command=lambda: self.scale(-10)).pack(side="right")
        area = ttk.Frame(self)
        area.pack(fill="both", expand=True)
        self.canvas = tk.Canvas(area, background="#282c35", highlightthickness=0)
        vertical = ttk.Scrollbar(area, orient="vertical", command=self.canvas.yview)
        horizontal = ttk.Scrollbar(area, orient="horizontal", command=self.canvas.xview)
        self.canvas.configure(yscrollcommand=vertical.set, xscrollcommand=horizontal.set)
        area.rowconfigure(0, weight=1)
        area.columnconfigure(0, weight=1)
        self.canvas.grid(row=0, column=0, sticky="nsew")
        vertical.grid(row=0, column=1, sticky="ns")
        horizontal.grid(row=1, column=0, sticky="ew")
        self.canvas.bind("<MouseWheel>", self._wheel)
        self.bind("<Destroy>", self._destroyed)
        self._navigation()
        self._poll_id = self.after(80, self._poll)

    def _navigation(self):
        self.previous.configure(state="normal" if self.page > 0 else "disabled")
        self.next.configure(state="normal" if self.page + 1 < self.pages else "disabled")

    def show_document(self, path):
        self.document = path
        self.page, self.pages = 0, 0
        self._request()

    def turn(self, offset):
        if self.pages:
            self.page = max(0, min(self.pages - 1, self.page + offset))
            self._request()

    def scale(self, offset):
        self.zoom = max(40, min(250, self.zoom + offset))
        self.zoom_label.set(f"{self.zoom}%")
        self._request()

    def _wheel(self, event):
        if event.state & 4:
            self.scale(10 if event.delta > 0 else -10)
        else:
            self.canvas.yview_scroll(-int(event.delta / 120), "units")
        return "break"

    def _request(self):
        self.serial += 1
        self.token.cancel()
        self.pending = bool(self.document)
        self.page_label.set("Готовим страницу…" if self.document else "Партитура")
        self._navigation()
        self._start()

    def _start(self):
        if self.closed or not self.pending or (self.worker and self.worker.is_alive()):
            return
        self.pending = False
        self.token = token = CancellationToken()
        serial, document, page, zoom = self.serial, self.document, self.page, self.zoom
        messages, cache_root = self.messages, data_root() / "cache/score-pages"

        def render():
            try:
                token.check()
                cache = cache_root / sha256_file(document)
                cache.mkdir(parents=True, exist_ok=True)
                target = cache / f"page-{page}-{zoom}.png"
                info = pdf_page(document, target, page=page, width=1100 * zoom // 100, token=token)
                token.check()
                messages.put((serial, "page", (target, info)))
            except CancelledError:
                messages.put((serial, "cancelled", None))
            except Exception:
                logging.getLogger("noteforge").exception("PDF page rendering failed")
                messages.put((serial, "error", None))

        self.worker = threading.Thread(target=render, daemon=True)
        self.worker.start()

    def _poll(self):
        if self.closed:
            return
        while True:
            try:
                serial, kind, value = self.messages.get_nowait()
            except queue.Empty:
                break
            if serial != self.serial:
                continue
            if kind == "page":
                target, info = value
                self.pages = info["pages"]
                self.photo = tk.PhotoImage(master=self.canvas, file=str(target))
                self.canvas.delete("all")
                self.canvas.create_image(18, 18, image=self.photo, anchor="nw")
                self.canvas.configure(
                    scrollregion=(0, 0, self.photo.width() + 36, self.photo.height() + 36)
                )
                self.canvas.yview_moveto(0)
                self.page_label.set(f"{self.page + 1} / {self.pages}")
                self._navigation()
            elif kind == "error":
                self.page_label.set("Не удалось открыть ноты")
        self._start()
        self._poll_id = self.after(80, self._poll)

    def fullscreen(self):
        if not self.document:
            return
        dialog = tk.Toplevel(self)
        dialog.title("Партитура — NoteForge")
        dialog.configure(background="#13151b")
        dialog.attributes("-fullscreen", True)
        dialog.bind("<Escape>", lambda _: dialog.destroy())
        bar = ttk.Frame(dialog, padding=8)
        bar.pack(fill="x")
        ttk.Button(bar, text="Закрыть · Esc", command=dialog.destroy).pack(side="right")
        viewer = ScoreViewer(dialog, fullscreen_button=False)
        viewer.pack(fill="both", expand=True, padx=16, pady=(0, 16))
        viewer.document, viewer.page, viewer.pages = self.document, self.page, self.pages
        viewer.zoom = self.zoom
        viewer.zoom_label.set(f"{self.zoom}%")
        viewer._request()

    def _destroyed(self, event):
        if event.widget is self:
            self.closed = True
            self.token.cancel()
            self.after_cancel(self._poll_id)
            if self.worker and self.worker.is_alive():
                self.worker.join(timeout=1)
