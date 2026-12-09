"""Russian desktop studio backed by the real local processing pipeline."""

import json
import logging
import os
import queue
import shutil
import threading
import time
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from noteforge import __version__
from noteforge.core import DRUMS, CancellationToken, CancelledError, DrumEvent, MusicalGrid
from noteforge.export import export_midi, export_musicxml
from noteforge.logging_setup import configure_logging
from noteforge.models import data_root, download_model, model_directory, resource_root
from noteforge.pipeline import analyze
from noteforge.playback import WindowsPlayer
from noteforge.projects import Project, ProjectRepository
from noteforge.rendering import render_pdf
from noteforge.rhythm import quantize

BG, PANEL, TEXT, MUTED, ACCENT = "#13151b", "#20232d", "#edf0fa", "#a5acc2", "#916bff"
LABELS = {label: name for name, (_, label, *_rest) in DRUMS.items()}


class Studio(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(f"NoteForge {__version__} · Bred Studio")
        icon = resource_root() / "assets/NoteForge.ico"
        if icon.is_file():
            self.iconbitmap(default=str(icon))
        self.geometry("1240x820")
        self.minsize(1000, 760)
        self.configure(background=BG)
        self.log_directory = configure_logging()
        self.logger = logging.getLogger("noteforge")
        self.messages = queue.Queue()
        self.worker = None
        self.token = CancellationToken()
        self.report = None
        self.analysis_source = ""
        self.processing_started = None
        self.output = None
        self.original = []
        self.edited = []
        self.undo_stack, self.redo_stack = [], []
        self.player = WindowsPlayer()
        self.settings_path = data_root() / "settings.json"
        self.settings = self._settings()
        self.source = tk.StringVar()
        self.mode = tk.StringVar(value="Полный микс")
        self.bpm = tk.StringVar(value="Авто")
        self.signature = tk.StringVar(value="4/4")
        self.subdivision = tk.StringVar(value="16")
        self.offset = tk.StringVar(value="0")
        self.threads = tk.StringVar(value="4")
        self.status = tk.StringVar(value="Откройте аудиофайл. Все вычисления выполняются локально.")
        self.elapsed = tk.StringVar()
        self.track = tk.StringVar(value="Барабаны")
        self.volume_value = tk.DoubleVar(value=70)
        self.edit_time, self.edit_velocity = tk.StringVar(), tk.StringVar(value="100")
        self.edit_instrument = tk.StringVar(value=next(iter(LABELS)))
        self.page_start = 0
        self._style()
        self._layout()
        self.protocol("WM_DELETE_WINDOW", self._close)
        self.bind("<Control-o>", lambda _e: self.open_audio())
        self.bind("<Control-s>", lambda _e: self.save_project())
        self.bind("<Control-z>", lambda _e: self.undo())
        self.bind("<Control-y>", lambda _e: self.redo())
        self.after(100, self._poll)

    def _settings(self):
        defaults = {
            "ffmpeg": shutil.which("ffmpeg") or "",
            "ffprobe": shutil.which("ffprobe") or "",
            "musescore": "",
            "oaf": str(model_directory()),
            "spleeter": str(model_directory("spleeter-4stems-onnx")),
        }
        local = resource_root() / ".tools/musescore/App/MuseScore/bin/MuseScore4.exe"
        if local.is_file():
            defaults["musescore"] = str(local)
        if self.settings_path.is_file():
            try:
                defaults.update(json.loads(self.settings_path.read_text(encoding="utf-8")))
            except (OSError, ValueError):
                pass
        return defaults

    def _style(self):
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure(".", background=PANEL, foreground=TEXT, font=("Segoe UI", 10))
        style.configure("TFrame", background=BG)
        style.configure("Card.TFrame", background=PANEL)
        style.configure("TLabel", background=BG)
        style.configure("Muted.TLabel", foreground=MUTED)
        style.configure("Title.TLabel", font=("Segoe UI", 24, "bold"))
        style.configure("TButton", padding=(13, 8), background="#313646", borderwidth=0)
        style.map("TButton", background=[("active", "#444b62")])
        style.configure("Accent.TButton", background=ACCENT, foreground="#ffffff")
        style.map("Accent.TButton", background=[("active", "#a184ff")])
        style.configure("TEntry", fieldbackground="#2b303d", foreground=TEXT, padding=6)
        style.configure("TCombobox", fieldbackground="#2b303d", foreground=TEXT, padding=4)
        style.map(
            "TCombobox", fieldbackground=[("readonly", "#2b303d")], foreground=[("readonly", TEXT)]
        )
        style.configure(
            "Treeview",
            background=PANEL,
            fieldbackground=PANEL,
            foreground=TEXT,
            rowheight=27,
            borderwidth=0,
        )
        style.configure("Treeview.Heading", background="#2b303d", foreground=TEXT)
        style.map("Treeview", background=[("selected", "#594295")])
        style.configure("TNotebook", background=BG, borderwidth=0)
        style.configure("TNotebook.Tab", background="#252a37", padding=(18, 8))
        style.map("TNotebook.Tab", background=[("selected", "#57408b")])
        style.configure("Horizontal.TProgressbar", background=ACCENT, troughcolor=PANEL)

    def _layout(self):
        header = ttk.Frame(self, padding=(22, 16))
        header.pack(fill="x")
        ttk.Label(header, text="NoteForge", style="Title.TLabel").pack(side="left")
        ttk.Label(header, text="  BRED STUDIO  /  CPU · ЛОКАЛЬНО", style="Muted.TLabel").pack(
            side="left"
        )
        ttk.Button(header, text="Настройки", command=self.settings_dialog).pack(side="right")
        ttk.Button(header, text="Открыть проект", command=self.open_project).pack(
            side="right", padx=6
        )
        ttk.Button(header, text="Сохранить проект", command=self.save_project).pack(side="right")
        source_row = ttk.Frame(self, padding=(22, 0, 22, 14))
        source_row.pack(fill="x")
        ttk.Button(source_row, text="Открыть аудио…", command=self.open_audio).pack(side="left")
        ttk.Entry(source_row, textvariable=self.source).pack(
            side="left", fill="x", expand=True, padx=10
        )
        ttk.Button(source_row, text="Проверенные модели", command=self.install_models).pack(
            side="right"
        )
        body = ttk.Frame(self, padding=(22, 0, 22, 10))
        body.pack(fill="both", expand=True)
        sidebar_holder = ttk.Frame(body, style="Card.TFrame", width=230)
        sidebar_holder.pack(side="left", fill="y", padx=(0, 16))
        sidebar_holder.pack_propagate(False)
        sidebar_canvas = tk.Canvas(
            sidebar_holder, background=PANEL, highlightthickness=0, width=212
        )
        sidebar_scroll = ttk.Scrollbar(
            sidebar_holder, orient="vertical", command=sidebar_canvas.yview
        )
        sidebar_canvas.configure(yscrollcommand=sidebar_scroll.set)
        sidebar_scroll.pack(side="right", fill="y")
        sidebar_canvas.pack(side="left", fill="both", expand=True)
        sidebar = ttk.Frame(sidebar_canvas, padding=12, style="Card.TFrame")
        sidebar_window = sidebar_canvas.create_window(0, 0, window=sidebar, anchor="nw")
        sidebar.bind("<Configure>", lambda _e: sidebar_canvas.configure(
            scrollregion=sidebar_canvas.bbox("all")
        ))
        sidebar_canvas.bind("<Configure>", lambda event: sidebar_canvas.itemconfigure(
            sidebar_window, width=event.width
        ))
        for label, variable, values in (
            ("Входная дорожка", self.mode, ["Полный микс", "Только барабаны"]),
            ("BPM · Авто или число", self.bpm, None),
            ("Размер", self.signature, ["4/4", "3/4", "6/8", "7/8"]),
            ("Квантование", self.subdivision, ["4", "8", "16", "32", "Выкл."]),
            ("Смещение сетки, с", self.offset, None),
            ("Потоки CPU", self.threads, ["1", "2", "4", "6", "8"]),
        ):
            ttk.Label(sidebar, text=label, background=PANEL).pack(anchor="w", pady=(3, 3))
            widget = (
                ttk.Combobox(sidebar, textvariable=variable, values=values, state="readonly")
                if values
                else ttk.Entry(sidebar, textvariable=variable)
            )
            widget.pack(fill="x", pady=(0, 4))
        self.analyze_button = ttk.Button(
            sidebar, text="Распознать", style="Accent.TButton", command=self.start_analysis
        )
        self.analyze_button.pack(fill="x", pady=(14, 8))
        ttk.Button(sidebar, text="Отмена", command=lambda: self.token.cancel()).pack(fill="x")
        ttk.Label(
            sidebar,
            text="Результат модели требует\nпроверки слухом и редактирования.",
            background=PANEL,
            foreground=MUTED,
            wraplength=195,
        ).pack(anchor="w", pady=12)
        for label, kind in (
            ("Экспорт MIDI", "midi"),
            ("Экспорт MusicXML", "xml"),
            ("Экспорт PDF", "pdf"),
        ):
            ttk.Button(sidebar, text=label, command=lambda value=kind: self.export(value)).pack(
                fill="x",
                pady=4,
            )
        ttk.Button(
            sidebar, text="Папка журналов", command=lambda: os.startfile(self.log_directory)
        ).pack(
            fill="x",
            pady=(18, 4),
        )
        content = ttk.Frame(body)
        content.pack(side="left", fill="both", expand=True)
        self.wave = tk.Canvas(content, height=135, background=PANEL, highlightthickness=0)
        self.wave.pack(fill="x", pady=(0, 10))
        self.wave.bind("<Configure>", lambda _e: self.draw_waveform())
        self.wave.bind("<Button-1>", self.seek_wave)
        player = ttk.Frame(content)
        player.pack(fill="x", pady=(0, 12))
        ttk.Combobox(
            player,
            textvariable=self.track,
            state="readonly",
            width=18,
            values=["Оригинал", "Барабаны", "Минусовка", "Бас", "Вокал", "Остальное"],
        ).pack(
            side="left",
            padx=(0, 8),
        )
        ttk.Button(player, text="▶", command=self.play).pack(side="left", padx=2)
        ttk.Button(player, text="Ⅱ", command=lambda: self.player_action(self.player.pause)).pack(
            side="left"
        )
        ttk.Button(player, text="■", command=lambda: self.player_action(self.player.stop)).pack(
            side="left", padx=2
        )
        self.position_label = ttk.Label(player, text="0:00 / 0:00", style="Muted.TLabel")
        self.position_label.pack(side="left", padx=12)
        ttk.Label(player, text="Громкость", style="Muted.TLabel").pack(side="left")
        ttk.Scale(
            player,
            from_=0,
            to=100,
            variable=self.volume_value,
            command=lambda value: self.player_action(lambda: self.player.volume(float(value) * 10)),
        ).pack(
            side="left",
            fill="x",
            expand=True,
            padx=8,
        )
        notebook = ttk.Notebook(content)
        notebook.pack(fill="both", expand=True)
        event_page, note_page, log_page = (ttk.Frame(notebook, padding=10) for _ in range(3))
        notebook.add(event_page, text="События")
        notebook.add(note_page, text="Партитура")
        notebook.add(log_page, text="Обработка")
        self.build_event_editor(event_page)
        ttk.Label(
            note_page,
            text="MusicXML и PDF создаёт профессиональный нотный движок.",
            style="Muted.TLabel",
        ).pack(anchor="w", pady=8)
        ttk.Button(
            note_page, text="Сформировать и открыть PDF", command=lambda: self.export("pdf")
        ).pack(
            anchor="w",
            pady=8,
        )
        ttk.Label(
            note_page,
            text="Сохраните MusicXML для дальнейшего редактирования в MuseScore.\n"
            "Совпавшие при квантовании удары отображаются форшлагами.\n"
            "Исходные события сохраняются отдельно и не меняются.",
            style="Muted.TLabel",
            wraplength=650,
        ).pack(anchor="w", pady=14)
        self.build_log(log_page)
        footer = ttk.Frame(self, padding=(22, 4, 22, 12))
        footer.pack(side="bottom", fill="x", before=body)
        self.progress = ttk.Progressbar(footer, maximum=100)
        self.progress.pack(fill="x", pady=(0, 7))
        ttk.Label(footer, textvariable=self.elapsed, style="Muted.TLabel").pack(side="right")
        ttk.Label(footer, textvariable=self.status, style="Muted.TLabel", wraplength=1100).pack(
            anchor="w"
        )

    def build_event_editor(self, event_page):
        table = ttk.Frame(event_page)
        table.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(
            table,
            columns=("time", "instrument", "velocity", "confidence"),
            show="headings",
            selectmode="browse",
        )
        for column, title, width in (
            ("time", "Время, с", 85),
            ("instrument", "Инструмент", 320),
            ("velocity", "Сила удара", 85),
            ("confidence", "Выход модели", 100),
        ):
            self.tree.heading(column, text=title)
            self.tree.column(column, width=width, minwidth=60)
        scroll = ttk.Scrollbar(table, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self.select_event)
        editor = ttk.Frame(event_page)
        editor.pack(side="bottom", fill="x", before=table, pady=(8, 0))
        ttk.Entry(editor, textvariable=self.edit_time, width=9).pack(side="left")
        ttk.Combobox(
            editor,
            textvariable=self.edit_instrument,
            values=list(LABELS),
            state="readonly",
            width=30,
        ).pack(side="left", padx=5)
        ttk.Entry(editor, textvariable=self.edit_velocity, width=5).pack(side="left")
        ttk.Button(editor, text="Изменить", command=lambda: self.edit_event(False)).pack(
            side="left", padx=3
        )
        ttk.Button(editor, text="Добавить", command=lambda: self.edit_event(True)).pack(side="left")
        controls = ttk.Frame(event_page)
        controls.pack(side="bottom", fill="x", before=editor, pady=(5, 0))
        for label, action in (
            ("Удалить", self.delete_event),
            ("↶ Отменить", self.undo),
            ("↷ Повторить", self.redo),
            ("←", lambda: self.change_page(-1)),
            ("→", lambda: self.change_page(1)),
        ):
            ttk.Button(controls, text=label, command=action).pack(side="left", padx=2)
        self.event_summary = ttk.Label(controls, text="Нет событий", style="Muted.TLabel")
        self.event_summary.pack(side="right")

    def build_log(self, log_page):
        self.log = tk.Text(
            log_page,
            background=PANEL,
            foreground=TEXT,
            insertbackground=TEXT,
            borderwidth=0,
            wrap="word",
            font=("Segoe UI", 10),
            state="disabled",
        )
        self.log.pack(fill="both", expand=True)

    def open_audio(self):
        path = filedialog.askopenfilename(
            filetypes=[("Аудио", "*.wav *.mp3 *.flac *.m4a *.ogg"), ("Все файлы", "*.*")]
        )
        if path:
            self.source.set(path)
            self.status.set("Аудио выбрано. Укажите режим и нажмите «Распознать».")

    def _grid(self):
        beats, beat_type = (int(value) for value in self.signature.get().split("/"))
        bpm = (
            float(self.bpm.get())
            if self.bpm.get() != "Авто"
            else (self.report["grid"]["bpm"] if self.report else 120)
        )
        return MusicalGrid(bpm, beats, beat_type, float(self.offset.get()))

    def _quantized(self):
        subdivision = None if self.subdivision.get() == "Выкл." else int(self.subdivision.get())
        return quantize(self.edited, self._grid(), subdivision)

    def _run(self, action, callback):
        if self.worker and self.worker.is_alive():
            return messagebox.showinfo("Обработка", "Дождитесь завершения текущей операции.")
        self.token = CancellationToken()
        self.analyze_button.configure(state="disabled")
        self.progress["value"] = 0
        self.processing_started = time.monotonic()
        self.elapsed.set("Прошло 0:00")

        def execute():
            try:
                result = action()
                self.messages.put(("done", callback, result))
            except CancelledError:
                self.messages.put(("cancelled",))
            except Exception as error:
                self.logger.exception("Operation failed")
                self.messages.put(("error", str(error)))

        self.worker = threading.Thread(target=execute, daemon=True)
        self.worker.start()

    def start_analysis(self):
        try:
            source = Path(self.source.get())
            if not source.is_file():
                raise ValueError("Выберите существующий аудиофайл")
            grid = self._grid()
            mode = "mix" if self.mode.get() == "Полный микс" else "isolated-drums"
            subdivision = None if self.subdivision.get() == "Выкл." else int(self.subdivision.get())
            threads = int(self.threads.get())
            bpm = None if self.bpm.get() == "Авто" else grid.bpm
            output = data_root() / "results" / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
            self.player.close()
            settings = dict(self.settings)

            def work():
                result = analyze(
                    source,
                    output,
                    Path(settings["oaf"]) / "oaf_drums.onnx",
                    bpm=bpm,
                    beats=grid.beats,
                    beat_type=grid.beat_type,
                    subdivision=subdivision,
                    offset_seconds=grid.offset_seconds,
                    threads=threads,
                    token=self.token,
                    input_mode=mode,
                    separation_model_dir=settings["spleeter"],
                    cache_dir=data_root() / "cache/stems",
                    ffmpeg=settings["ffmpeg"] or None,
                    ffprobe=settings["ffprobe"] or None,
                    progress=lambda stage, value: self.messages.put(("progress", stage, value)),
                )
                return result, output

            self._run(work, lambda value: self.load_result(*value, source_path=source.resolve()))
        except (ValueError, OSError) as error:
            messagebox.showerror("Проверьте параметры", str(error))

    def load_result(self, report, output, source_path=None):
        self.player.close()
        self.report, self.output = report, Path(output)
        seconds = int(report["duration_seconds"])
        self.position_label.configure(text=f"0:00 / {seconds // 60}:{seconds % 60:02}")
        self.analysis_source = str(source_path) if source_path is not None else self.source.get()
        self.source.set(self.analysis_source)
        self.original = [DrumEvent(**event) for event in report["original_events"]]
        self.edited = list(self.original)
        self.undo_stack.clear()
        self.redo_stack.clear()
        self.bpm.set(str(report["grid"]["bpm"]))
        self.signature.set(f"{report['grid']['beats']}/{report['grid']['beat_type']}")
        self.offset.set(str(report["grid"].get("offset_seconds", 0)))
        subdivision = report.get("subdivision", 16)
        self.subdivision.set("Выкл." if subdivision is None else str(subdivision))
        self.page_start = 0
        self.refresh_events()
        self.draw_waveform()
        self.status.set(
            f"Готово: {len(self.original)} событий. Проверьте ноты и прослушайте результат."
        )
        self.append_log("\n".join(report["warnings"]))

    def refresh_events(self):
        self.tree.delete(*self.tree.get_children())
        for index in range(self.page_start, min(self.page_start + 1000, len(self.edited))):
            event = self.edited[index]
            self.tree.insert(
                "",
                "end",
                iid=str(index),
                values=(
                    f"{event.time_seconds:.3f}",
                    DRUMS[event.instrument][1],
                    event.velocity,
                    "—" if event.confidence is None else f"{event.confidence:.3f}",
                ),
            )
        self.event_summary.configure(text=f"{len(self.edited)} событий · от {self.page_start + 1}")

    def change_page(self, step):
        self.page_start = max(
            0, min(max(0, len(self.edited) - 1) // 1000 * 1000, self.page_start + step * 1000)
        )
        self.refresh_events()

    def select_event(self, _event=None):
        selected = self.tree.selection()
        if selected:
            event = self.edited[int(selected[0])]
            self.edit_time.set(f"{event.time_seconds:.3f}")
            self.edit_velocity.set(str(event.velocity))
            self.edit_instrument.set(DRUMS[event.instrument][1])

    def _snapshot(self):
        self.undo_stack.append(list(self.edited))
        self.undo_stack = self.undo_stack[-100:]
        self.redo_stack.clear()

    def edit_event(self, add):
        try:
            instrument = LABELS[self.edit_instrument.get()]
            event = DrumEvent(
                float(self.edit_time.get()),
                instrument,
                DRUMS[instrument][0],
                int(self.edit_velocity.get()),
                source="user",
            )
            if self.report and event.time_seconds > self.report["duration_seconds"]:
                raise ValueError("Событие за пределами композиции")
            selected = self.tree.selection()
            if not add and not selected:
                return
            self._snapshot()
            if add:
                self.edited.append(event)
            else:
                self.edited[int(selected[0])] = event
            self.edited.sort(key=lambda hit: (hit.time_seconds, hit.midi_note))
            self.refresh_events()
        except (ValueError, KeyError) as error:
            messagebox.showerror("Параметры события", str(error))

    def delete_event(self):
        selected = self.tree.selection()
        if selected:
            self._snapshot()
            del self.edited[int(selected[0])]
            self.refresh_events()

    def undo(self):
        if self.undo_stack:
            self.redo_stack.append(list(self.edited))
            self.edited = self.undo_stack.pop()
            self.refresh_events()

    def redo(self):
        if self.redo_stack:
            self.undo_stack.append(list(self.edited))
            self.edited = self.redo_stack.pop()
            self.refresh_events()

    def draw_waveform(self):
        self.wave.delete("all")
        width, height = self.wave.winfo_width(), self.wave.winfo_height()
        if not self.report:
            self.wave.create_text(
                width / 2, height / 2, text="АУДИОДОРОЖКА", fill=MUTED, font=("Segoe UI", 12)
            )
            return
        bins = self.report.get("waveform", [])
        scale = max((max(abs(a), abs(b)) for a, b in bins), default=1) or 1
        for index, (low, high) in enumerate(bins):
            x = index / max(1, len(bins) - 1) * width
            self.wave.create_line(
                x,
                height / 2 - high / scale * height * 0.4,
                x,
                height / 2 - low / scale * height * 0.4,
                fill=ACCENT,
            )
        self.wave.create_line(0, 0, 0, height, fill="#f2cb72", tags="cursor")

    def seek_wave(self, event):
        if self.report:
            seconds = event.x / max(1, self.wave.winfo_width()) * self.report["duration_seconds"]
            self.player_action(lambda: self.player.seek(seconds))

    def player_action(self, action):
        try:
            action()
        except (OSError, RuntimeError) as error:
            self.status.set(str(error))

    def play(self):
        if not self.output:
            return self.status.set("Сначала распознайте дорожку или откройте проект с аудио.")
        names = {
            "Оригинал": "original",
            "Барабаны": "drums",
            "Минусовка": "backing",
            "Бас": "bass",
            "Вокал": "vocals",
            "Остальное": "other",
        }
        path = self.output / (names[self.track.get()] + ".wav")
        if not path.is_file() and self.track.get() == "Оригинал":
            path = self.output / "drums.wav"

        def action():
            if self.player.path != path.resolve():
                self.player.open(path)
            self.player.volume(self.volume_value.get() * 10)
            self.player.play()

        self.player_action(action)

    def export(self, kind):
        if kind == "pdf" and self.worker and self.worker.is_alive():
            return messagebox.showinfo("Обработка", "Дождитесь завершения текущей операции.")
        if self.report is None:
            return messagebox.showinfo("Экспорт", "Сначала распознайте аудио или откройте проект.")
        extension = {"midi": ".mid", "xml": ".musicxml", "pdf": ".pdf"}[kind]
        path = filedialog.asksaveasfilename(
            defaultextension=extension, initialfile="NoteForge" + extension
        )
        if not path:
            return
        try:
            grid, events = self._grid(), self._quantized()
            duration = self.report["duration_seconds"]
            if kind == "midi":
                export_midi(events, path, grid, self.subdivision.get() != "Выкл.", duration)
            elif kind == "xml":
                export_musicxml(events, path, grid, duration)
            else:
                if not self.settings["musescore"]:
                    raise ValueError("Укажите проверенный MuseScore в настройках для экспорта PDF.")
                temporary = data_root() / "preview.musicxml"
                temporary.parent.mkdir(parents=True, exist_ok=True)
                export_musicxml(events, temporary, grid, duration)
                musescore = self.settings["musescore"]
                self._run(
                    lambda: render_pdf(temporary, path, musescore, self.token),
                    lambda value: os.startfile(value),
                )
                return
            self.status.set("Экспорт сохранён")
        except (ValueError, OSError) as error:
            messagebox.showerror("Экспорт", str(error))

    def save_project(self):
        if self.report is None:
            return
        path = filedialog.asksaveasfilename(defaultextension=".nforge", initialfile="Проект.nforge")
        if not path:
            return
        try:
            project = Project(
                self.analysis_source,
                self.report["source_sha256"],
                self._grid(),
                list(self.original),
                list(self.edited),
                self._quantized(),
                self.report["duration_seconds"],
                str(self.output) if self.output else None,
                subdivision=(
                    None if self.subdivision.get() == "Выкл." else int(self.subdivision.get())
                ),
            )
            ProjectRepository().save(project, path, overwrite=True)
            self.status.set("Проект сохранён")
        except (OSError, ValueError) as error:
            messagebox.showerror("Проект", str(error))

    def open_project(self):
        path = filedialog.askopenfilename(filetypes=[("Проект NoteForge", "*.nforge")])
        if not path:
            return
        try:
            project = ProjectRepository().load(path)
            report_path = Path(project.analysis_directory or "") / "transcription.json"
            report = (
                json.loads(report_path.read_text(encoding="utf-8"))
                if report_path.is_file()
                else {
                    "source_sha256": project.source_sha256,
                    "duration_seconds": project.duration_seconds,
                    "grid": vars(project.grid),
                    "waveform": [],
                    "warnings": [],
                    "original_events": [e.to_dict() for e in project.original_events],
                }
            )
            self.load_result(report, project.analysis_directory or Path(path).parent,
                             source_path=project.source_path)
            self.original, self.edited = project.original_events, project.edited_events
            self.source.set(project.source_path)
            self.bpm.set(str(project.grid.bpm))
            self.signature.set(f"{project.grid.beats}/{project.grid.beat_type}")
            self.offset.set(str(project.grid.offset_seconds))
            self.subdivision.set(
                "Выкл." if project.subdivision is None else str(project.subdivision)
            )
            self.refresh_events()
        except (OSError, ValueError, KeyError) as error:
            messagebox.showerror("Проект", str(error))

    def install_models(self):
        if messagebox.askyesno(
            "Модели",
            "Скачать/проверить OAF и Spleeter (~85 МБ)?\n"
            "Лицензии Apache-2.0/MIT проверены. Аудио никуда не отправляется.",
        ):

            def work():
                download_model(self.settings["oaf"])
                self.token.check()
                download_model(self.settings["spleeter"], "spleeter-4stems-onnx")

            self._run(
                work, lambda _value: self.status.set("Модели установлены и проверены SHA-256")
            )

    def settings_dialog(self):
        dialog = tk.Toplevel(self)
        dialog.title("Настройки NoteForge")
        dialog.configure(background=BG)
        dialog.transient(self)
        variables = {}
        for row, (key, label) in enumerate(
            (
                ("ffmpeg", "FFmpeg"),
                ("ffprobe", "FFprobe"),
                ("musescore", "MuseScore 4.7.8"),
                ("oaf", "Папка OAF"),
                ("spleeter", "Папка Spleeter"),
            )
        ):
            ttk.Label(dialog, text=label).grid(row=row, column=0, padx=12, pady=10, sticky="w")
            variable = tk.StringVar(value=self.settings[key])
            variables[key] = variable
            ttk.Entry(dialog, textvariable=variable, width=65).grid(row=row, column=1, padx=8)

            def browse(name=key, target=variable):
                value = (
                    filedialog.askdirectory(parent=dialog)
                    if name in ("oaf", "spleeter")
                    else filedialog.askopenfilename(parent=dialog, filetypes=[("EXE", "*.exe")])
                )
                if value:
                    target.set(value)

            ttk.Button(dialog, text="…", command=browse).grid(row=row, column=2, padx=10)

        def save():
            self.settings.update({key: value.get() for key, value in variables.items()})
            self.settings_path.parent.mkdir(parents=True, exist_ok=True)
            self.settings_path.write_text(
                json.dumps(self.settings, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            dialog.destroy()

        ttk.Button(dialog, text="Сохранить", command=save).grid(
            row=6, column=1, pady=15, sticky="e"
        )

    def append_log(self, text):
        self.log.configure(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def _poll(self):
        if self.processing_started is not None:
            elapsed = int(time.monotonic() - self.processing_started)
            self.elapsed.set(f"Прошло {elapsed // 60}:{elapsed % 60:02}")
        while True:
            try:
                item = self.messages.get_nowait()
            except queue.Empty:
                break
            if item[0] == "progress":
                self.progress["value"] = item[2] * 100
                self.status.set(f"{item[1]} · {item[2]:.0%}")
            else:
                self.processing_started = None
                self.analyze_button.configure(state="normal")
                if item[0] == "done":
                    self.progress["value"] = 100
                    item[1](item[2])
                elif item[0] == "cancelled":
                    self.status.set("Обработка отменена")
                else:
                    self.status.set("Ошибка обработки; подробности в журнале")
                    messagebox.showerror("NoteForge", item[1])
        if self.player.opened and self.report:
            try:
                position, duration = self.player.position, self.report["duration_seconds"]
                self.position_label.configure(
                    text=f"{int(position) // 60}:{int(position) % 60:02} / "
                    f"{int(duration) // 60}:{int(duration) % 60:02}"
                )
                x = position / max(duration, 0.001) * self.wave.winfo_width()
                self.wave.coords("cursor", x, 0, x, self.wave.winfo_height())
            except (RuntimeError, ValueError):
                pass
        self.after(100, self._poll)

    def _close(self):
        self.token.cancel()
        self.player_action(self.player.close)
        if self.worker and self.worker.is_alive():
            self.status.set("Завершение обработки…")
            self.after(150, self._close)
        else:
            self.destroy()


def run():
    app = Studio()
    app.mainloop()
    return 0
