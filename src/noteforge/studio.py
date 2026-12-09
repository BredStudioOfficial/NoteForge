"""Musician-facing home, processing and score screens, backed by the existing editor/core."""

import math
import os
import queue
import shutil
import tempfile
import time
import tkinter as tk
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from noteforge import __version__
from noteforge.audio import inspect_audio
from noteforge.export import export_musicxml
from noteforge.models import data_root, resource_root
from noteforge.pipeline import analyze
from noteforge.rendering import render_pdf
from noteforge.runtime import runtime_issues, runtime_paths
from noteforge.score_view import ScoreViewer
from noteforge.ui import ACCENT, BG, MUTED, PANEL, TEXT
from noteforge.ui import Studio as EditorStudio
from noteforge.windows_ui import FileDrop, app_running_marker, enable_dpi


class Action(tk.Canvas):
    def __init__(self, parent, text, command, *, primary=False, width=190):
        self.label, self.command, self.enabled = text, command, True
        self.primary, self.hover = primary, False
        super().__init__(
            parent, width=width, height=44, background=BG, highlightthickness=0, takefocus=1
        )
        self.bind("<Configure>", lambda _: self._paint())
        self.bind("<Enter>", lambda _: self._hover(True))
        self.bind("<Leave>", lambda _: self._hover(False))
        self.bind("<Button-1>", lambda _: self.invoke())
        self.bind("<Return>", lambda _: self.invoke())
        self.bind("<space>", lambda _: self.invoke())
        self._paint()

    def _hover(self, value):
        self.hover = value
        self._paint()

    def _paint(self):
        self.delete("all")
        w, h, r = max(30, self.winfo_width()), 42, 12
        color = (ACCENT if self.primary else "#2c303d") if self.enabled else "#242731"
        if self.hover and self.enabled:
            color = "#a489ff" if self.primary else "#3b4050"
        points = [
            r,
            1,
            w - r,
            1,
            w - 1,
            1,
            w - 1,
            r,
            w - 1,
            h - r,
            w - 1,
            h,
            w - r,
            h,
            r,
            h,
            1,
            h,
            1,
            h - r,
            1,
            r,
            1,
            1,
        ]
        self.create_polygon(points, smooth=True, fill=color, outline="")
        self.create_text(
            w / 2,
            h / 2,
            text=self.label,
            fill=TEXT if self.enabled else MUTED,
            font=("Segoe UI", 11, "bold" if self.primary else "normal"),
        )

    def configure(self, cnf=None, **kwargs):
        if "state" in kwargs:
            self.enabled = kwargs.pop("state") != "disabled"
        result = super().configure(cnf, **kwargs)
        self._paint()
        return result

    def invoke(self):
        if self.enabled:
            self.command()

    def set_text(self, text):
        self.label = text
        self._paint()


class Studio(EditorStudio):
    def __init__(self):
        enable_dpi()
        self.preview = {}
        self.current_pdf = None
        self.score_dirty = False
        self._job = "startup"
        self.app_ready = False
        super().__init__()
        self.geometry(
            f"{min(1240, self.winfo_screenwidth() - 80)}x"
            f"{min(840, self.winfo_screenheight() - 100)}"
        )
        self.minsize(860, 600)
        self.threads.set(str(min(4, max(1, (os.cpu_count() or 2) // 2))))
        self.after(150, self.check_components)
        self.update_idletasks()
        messages = self.messages
        self.file_drop = FileDrop(
            [self.winfo_id(), self.drop_area.winfo_id()],
            lambda paths: messages.put(("drop", paths)),
        )

    def _settings(self):
        return runtime_paths()

    def _style(self):
        super()._style()
        style = ttk.Style(self)
        style.configure("Hero.TLabel", font=("Segoe UI", 28, "bold"), background=BG)
        style.configure("Sub.TLabel", foreground=MUTED, background=BG, font=("Segoe UI", 12))
        style.configure("TCombobox", borderwidth=0, arrowsize=14)
        style.configure(
            "TCombobox", bordercolor=PANEL, lightcolor=PANEL, darkcolor=PANEL, arrowcolor=TEXT
        )
        style.map("TCombobox", fieldbackground=[("readonly", PANEL)])
        style.configure(
            "TScrollbar",
            borderwidth=0,
            arrowsize=12,
            troughcolor=BG,
            bordercolor=BG,
            lightcolor="#353948",
            darkcolor="#353948",
            background="#353948",
            arrowcolor=TEXT,
        )
        style.configure(
            "Horizontal.TScale",
            troughcolor=PANEL,
            background=ACCENT,
            bordercolor=PANEL,
            lightcolor=PANEL,
            darkcolor=PANEL,
        )
        style.configure(
            "Horizontal.TProgressbar",
            borderwidth=0,
            bordercolor=PANEL,
            lightcolor=PANEL,
            darkcolor=PANEL,
            troughcolor=PANEL,
        )
        self._button_images = []
        for name, normal, active in (
            ("TButton", "#303441", "#414757"),
            ("Accent.TButton", ACCENT, "#aa8cff"),
        ):
            images = []
            for color in (normal, active, "#242731"):
                image = tk.PhotoImage(master=self, width=24, height=24)
                for y in range(24):
                    dy = max(0, 9.5 - y, y - 13.5)
                    inset = math.ceil(10 - math.sqrt(max(0, 100 - dy * dy)))
                    image.put(color, to=(inset, y, 24 - inset, y + 1))
                images.append(image)
            self._button_images.extend(images)
            element = "NoteForge." + name
            style.element_create(
                element,
                "image",
                images[0],
                ("disabled", images[2]),
                ("active", images[1]),
                border=10,
                sticky="nsew",
            )
            style.layout(
                name,
                [
                    (
                        element,
                        {
                            "sticky": "nsew",
                            "children": [
                                (
                                    "Button.padding",
                                    {
                                        "sticky": "nsew",
                                        "children": [("Button.label", {"sticky": "nsew"})],
                                    },
                                )
                            ],
                        },
                    )
                ],
            )
        self.option_add("*TCombobox*Listbox.background", PANEL)
        self.option_add("*TCombobox*Listbox.foreground", TEXT)
        self.option_add("*TCombobox*Listbox.selectBackground", ACCENT)

    def _layout(self):
        self.song_title = tk.StringVar(value="Ваша музыка. Ваша партия.")
        self.song_artist = tk.StringVar(value="Выберите композицию, остальное сделает NoteForge")
        self.song_info = tk.StringVar(value="WAV · MP3 · FLAC · M4A · OGG")
        self.display_stage = tk.StringVar(value="Все композиции обрабатываются на этом компьютере")
        self.error_text = tk.StringVar()
        header = ttk.Frame(self, padding=(28, 18))
        header.pack(fill="x")
        ttk.Label(header, text="♫  NoteForge", style="Title.TLabel").pack(side="left")
        ttk.Label(header, text="BRED STUDIO", style="Muted.TLabel").pack(side="left", padx=18)
        Action(header, "Настройки", self.settings_dialog, width=130).pack(side="right")
        Action(header, "Открыть проект", self.open_project, width=165).pack(side="right", padx=8)
        self.content = ttk.Frame(self, padding=(28, 0, 28, 18))
        self.content.pack(fill="both", expand=True)
        self.screens = {name: ttk.Frame(self.content) for name in ("home", "process", "result")}
        home = self.screens["home"]
        home_title = ttk.Label(home, textvariable=self.song_title, style="Hero.TLabel")
        home_title.pack(pady=(16, 6))
        home_artist = ttk.Label(home, textvariable=self.song_artist, style="Sub.TLabel")
        home_artist.pack(pady=(0, 12))
        drop = tk.Canvas(home, background=PANEL, highlightthickness=0, height=180)
        self.drop_area = drop
        drop.pack(fill="x", padx=75, pady=10)

        def drop_art(_event=None):
            drop.delete("all")
            w, h = drop.winfo_width(), drop.winfo_height()
            drop.create_rectangle(16, 16, w - 16, h - 16, outline="#635185", dash=(5, 6), width=2)
            bins = self.preview.get("waveform", [])
            if bins:
                amplitude = max(max(abs(lo), abs(hi)) for lo, hi in bins) or 1
                for index, (lo, hi) in enumerate(bins):
                    x = 25 + index / max(1, len(bins) - 1) * (w - 50)
                    drop.create_line(
                        x, h / 2 - hi / amplitude * 50, x, h / 2 - lo / amplitude * 50, fill=ACCENT
                    )
                drop.create_text(
                    w / 2,
                    h - 33,
                    text="Выбрать другую композицию",
                    fill=MUTED,
                    font=("Segoe UI", 10),
                )
                return
            drop.create_text(w / 2, h / 2 - 24, text="＋", fill=ACCENT, font=("Segoe UI", 35))
            drop.create_text(
                w / 2,
                h / 2 + 27,
                text="Перетащите композицию сюда",
                fill=TEXT,
                font=("Segoe UI", 14),
            )

        drop.bind("<Configure>", drop_art)
        self._draw_drop = drop_art

        def resize_home(event):
            drop.configure(height=max(80, min(180, event.height - 330)))
            home_title.configure(wraplength=max(400, event.width - 100))
            home_artist.configure(wraplength=max(400, event.width - 100))

        home.bind("<Configure>", resize_home)
        drop.bind("<Button-1>", lambda _: self.open_audio())
        Action(home, "Выбрать композицию", self.open_audio, width=240).pack(pady=7)
        ttk.Label(home, textvariable=self.song_info, style="Sub.TLabel").pack(pady=4)
        self.analyze_button = Action(
            home, "Распознать", self.start_analysis, primary=True, width=260
        )
        self.analyze_button.pack(pady=(8, 4))
        ttk.Label(home, text="Барабаны  ·  Локальная обработка", style="Muted.TLabel").pack(pady=6)
        process = self.screens["process"]
        ttk.Label(
            process,
            textvariable=self.song_title,
            style="Hero.TLabel",
            wraplength=640,
            justify="center",
        ).pack(pady=(25, 18))
        ttk.Label(process, textvariable=self.display_stage, style="Sub.TLabel").pack(pady=12)
        self.progress = ttk.Progressbar(process, maximum=100, length=600)
        self.progress.pack(fill="x", padx=100, pady=25)
        ttk.Label(process, textvariable=self.elapsed, style="Sub.TLabel").pack(pady=10)
        ttk.Label(process, textvariable=self.error_text, wraplength=650, style="Sub.TLabel").pack(
            pady=8
        )
        actions = ttk.Frame(process)
        actions.pack(pady=15)
        Action(actions, "Отмена / Назад", self.cancel_operation).pack(side="left", padx=6)
        self.retry_button = Action(actions, "Повторить", self.retry)
        result = self.screens["result"]
        title = ttk.Frame(result)
        title.pack(fill="x", pady=(0, 8))
        Action(title, "Другая композиция", lambda: self.show("home"), width=210).pack(side="right")
        result_title = ttk.Label(title, textvariable=self.song_title, style="Title.TLabel")
        result_title.pack(side="left", fill="x", expand=True)
        title.bind(
            "<Configure>",
            lambda event: result_title.configure(wraplength=max(240, event.width - 250)),
        )
        ttk.Label(result, textvariable=self.song_artist, style="Muted.TLabel").pack(anchor="w")
        ttk.Label(result, textvariable=self.song_info, style="Sub.TLabel").pack(anchor="w", pady=5)
        self.wave = tk.Canvas(result, height=80, background=PANEL, highlightthickness=0)
        self.wave.pack(fill="x", pady=8)
        self.wave.bind("<Configure>", lambda _: self.draw_waveform())
        self.wave.bind("<Button-1>", self.seek_wave)
        player = ttk.Frame(result)
        player.pack(fill="x", pady=(0, 8))
        ttk.Combobox(
            player,
            textvariable=self.track,
            state="readonly",
            width=16,
            values=["Оригинал", "Барабаны", "Минусовка"],
        ).pack(side="left")
        ttk.Button(player, text="▶", width=5, command=self.play).pack(side="left", padx=5)
        ttk.Button(
            player, text="Ⅱ", width=5, command=lambda: self.player_action(self.player.pause)
        ).pack(side="left")
        ttk.Button(
            player, text="■", width=5, command=lambda: self.player_action(self.player.stop)
        ).pack(side="left", padx=5)
        self.position_label = ttk.Label(player, text="0:00 / 0:00")
        self.position_label.pack(side="left", padx=12)
        ttk.Scale(
            player,
            from_=0,
            to=100,
            variable=self.volume_value,
            command=lambda v: self.player_action(lambda: self.player.volume(float(v) * 10)),
        ).pack(side="right", fill="x", expand=True, padx=20)
        exports = ttk.Frame(result)
        exports.pack(side="bottom", fill="x", pady=(10, 0))
        for index, (label, action) in enumerate(
            (
                ("PDF", lambda: self.export("pdf")),
                ("MIDI", lambda: self.export("midi")),
                ("MusicXML", lambda: self.export("xml")),
                ("Дорожка", lambda: self.export_audio(False)),
                ("Минусовка", lambda: self.export_audio(True)),
                ("Сохранить проект", self.save_project),
                ("Редактор партии", self.open_editor),
            )
        ):
            ttk.Button(exports, text=label, command=action).grid(
                row=0 if index < 5 else 1,
                column=index if index < 5 else index - 5,
                sticky="w",
                padx=(0, 5),
                pady=3,
            )
        self.score = ScoreViewer(result)
        self.score.pack(fill="both", expand=True)
        self.editor = tk.Toplevel(self)
        self.editor.title("Редактор партии — NoteForge")
        self.editor.geometry("1000x600")
        self.editor.configure(background=BG)
        self.editor.withdraw()
        self.editor.protocol("WM_DELETE_WINDOW", self.close_editor)
        editor_body = ttk.Frame(self.editor, padding=16)
        editor_body.pack(fill="both", expand=True)
        self.build_event_editor(editor_body)
        self.tree.configure(displaycolumns=("time", "instrument", "velocity"))
        self.diagnostics = tk.Toplevel(self)
        self.diagnostics.title("Диагностика — NoteForge")
        self.diagnostics.configure(background=BG)
        self.diagnostics.withdraw()
        self.diagnostics.protocol("WM_DELETE_WINDOW", self.diagnostics.withdraw)
        self.build_log(self.diagnostics)
        self.show("home")

    def show(self, name):
        for screen in self.screens.values():
            screen.pack_forget()
        self.screens[name].pack(fill="both", expand=True)
        self.screen = name

    def _button_state(self):
        busy = self.worker and self.worker.is_alive()
        self.analyze_button.configure(
            state="normal" if self.app_ready and self.source.get() and not busy else "disabled"
        )

    def check_components(self):
        self._job = "startup"
        self._run(lambda: runtime_issues(self.settings), self._components_checked)

    def _components_checked(self, issues):
        self.app_ready = not issues
        if issues:
            self.repair_components()
        self._button_state()

    def repair_components(self):
        self._job = "repair"
        self.error_text.set("")
        self.show("process")
        self.display_stage.set("Подготовка приложения")

        def work():
            from noteforge.bootstrap import prepare

            return prepare(
                self.token,
                paths=self.settings,
                progress=lambda stage, value: self.messages.put(("progress", stage, value)),
            )

        def ready(_):
            self.app_ready = True
            self.show("home")

        self._run(work, ready)

    def open_audio(self):
        path = filedialog.askopenfilename(
            filetypes=[("Музыкальные файлы", "*.wav *.mp3 *.flac *.m4a *.ogg")]
        )
        if path:
            self.select_audio(path)

    def select_audio(self, path):
        if self.worker and self.worker.is_alive():
            return
        self.source.set(str(Path(path).resolve()))
        self.preview = {}
        self._draw_drop()
        self._job = "preview"
        self.show("home")
        self.song_title.set("Подготовка композиции…")
        settings = dict(self.settings)

        def prepared(info):
            self.preview = {**info, "path": self.source.get()}
            self.song_title.set(self._display_text(info["title"]))
            self.song_artist.set(self._display_text(info["artist"], 100))
            self.song_info.set(self._info(info))
            self._draw_drop()

        self._run(
            lambda: inspect_audio(
                path, token=self.token, ffmpeg=settings["ffmpeg"], ffprobe=settings["ffprobe"]
            ),
            prepared,
        )

    def dropped_files(self, paths):
        for path in paths:
            if Path(path).suffix.lower() in (".wav", ".mp3", ".flac", ".m4a", ".ogg"):
                self.select_audio(path)
                return
        self.song_artist.set("Перетащите музыкальный файл WAV, MP3, FLAC, M4A или OGG")

    @staticmethod
    def _display_text(value, limit=70):
        value = " ".join(str(value).split())
        return value if len(value) <= limit else value[: limit - 1] + "…"

    @staticmethod
    def _info(info):
        seconds = int(info["duration_seconds"])
        bpm = info.get("grid", {}).get("bpm") or info.get("estimated_bpm")
        tempo = f" · {bpm:g} BPM" if bpm else ""
        grid = info.get("grid", {})
        signature = f" · {grid['beats']}/{grid['beat_type']}" if grid else ""
        return f"{seconds // 60}:{seconds % 60:02}{tempo}{signature}"

    def start_analysis(self):
        if not self.app_ready or not self.source.get() or (self.worker and self.worker.is_alive()):
            return
        source = Path(self.source.get()).resolve()
        try:
            grid = self._grid()
            threads = int(self.threads.get())
            if not 1 <= threads <= 64:
                raise ValueError("Число потоков должно быть от 1 до 64")
            self._quantized()
        except ValueError:
            self.error_text.set("Проверьте значения в расширенных настройках")
            self.show("process")
            return
        settings = dict(self.settings)
        output = data_root() / "results" / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        subdivision = None if self.subdivision.get() == "Выкл." else int(self.subdivision.get())
        bpm = None if self.bpm.get() == "Авто" else grid.bpm
        mode = "mix" if self.mode.get() == "Полный микс" else "isolated-drums"
        self._job = "analysis"
        self.retry_button.pack_forget()
        self.error_text.set("")
        self.player.close()
        self.show("process")

        def work():
            report = analyze(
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
                ffmpeg=settings["ffmpeg"],
                ffprobe=settings["ffprobe"],
                notation_program=settings["musescore"],
                progress=lambda stage, value: self.messages.put(("progress", stage, value)),
            )
            return report, output

        self._run(work, lambda value: self.load_result(*value, source_path=source))

    def load_result(self, report, output, source_path=None):
        super().load_result(report, output, source_path)
        metadata = report.get("source_metadata", {})
        self.song_title.set(
            self._display_text(metadata.get("title") or Path(self.analysis_source).stem or "Партия")
        )
        self.song_artist.set(
            self._display_text(metadata.get("artist") or "Исполнитель не указан", 100)
        )
        self.song_info.set(self._info(report))
        self.score_dirty = False
        self.current_pdf = self.output / "score.pdf"
        self.show("result")
        if self.current_pdf.is_file():
            self.score.show_document(self.current_pdf)
        elif not getattr(self, "_restoring_project", False):
            self.regenerate_score()

    def open_project(self):
        if self.worker and self.worker.is_alive():
            return
        previous = self.report
        self._restoring_project = True
        try:
            super().open_project()
        finally:
            self._restoring_project = False
        if self.report is not previous:
            self.regenerate_score()

    def refresh_events(self):
        super().refresh_events()
        self.score_dirty = True

    def open_editor(self):
        self.editor.deiconify()
        self.editor.lift()

    def close_editor(self):
        self.editor.withdraw()
        if self.score_dirty:
            self.regenerate_score()

    def regenerate_score(self, after=None):
        if self.worker and self.worker.is_alive():
            return
        events, grid = self._quantized(), self._grid()
        duration, program = self.report["duration_seconds"], self.settings["musescore"]
        folder = data_root() / "cache/scores" / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        folder.mkdir(parents=True, exist_ok=True)
        self._job = "score"
        self.show("process")
        self.display_stage.set("Создание нотной партитуры")

        def work():
            xml, pdf = folder / "score.musicxml", folder / "score.pdf"
            export_musicxml(events, xml, grid, duration)
            return render_pdf(xml, pdf, program, self.token)

        def ready(path):
            self.current_pdf, self.score_dirty = Path(path), False
            self.song_info.set(self._info({"duration_seconds": duration, "grid": vars(grid)}))
            self.show("result")
            self.score.show_document(path)
            if after:
                after()

        self._run(work, ready)

    def export(self, kind):
        if kind != "pdf":
            return super().export(kind)
        if self.score_dirty or not self.current_pdf or not self.current_pdf.is_file():
            return self.regenerate_score(lambda: self.export("pdf"))
        path = filedialog.asksaveasfilename(defaultextension=".pdf", initialfile="Партитура.pdf")
        if path and Path(path).resolve() != self.current_pdf.resolve():
            self._copy_result_file(self.current_pdf, path)

    def _copy_result_file(self, source, destination):
        temporary = None
        try:
            descriptor, name = tempfile.mkstemp(dir=Path(destination).parent, suffix=".part")
            os.close(descriptor)
            temporary = Path(name)
            shutil.copyfile(source, temporary)
            temporary.replace(destination)
        except OSError:
            self.logger.exception("Export copy failed")
            messagebox.showerror(
                "Не удалось сохранить файл",
                "Проверьте свободное место и доступ к выбранной папке. "
                "Предыдущий файл сохранён. Подробности есть в диагностике.",
            )
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

    def export_audio(self, backing):
        if not self.output:
            return
        source = self.output / ("backing.wav" if backing else "drums.wav")
        if not source.is_file():
            self.error_text.set("Для этой дорожки минусовка не создавалась")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".wav", initialfile="Минусовка.wav" if backing else "Барабаны.wav"
        )
        if path and Path(path).resolve() != source.resolve():
            self._copy_result_file(source, path)

    def settings_dialog(self):
        dialog = tk.Toplevel(self)
        dialog.title("Настройки — NoteForge")
        dialog.configure(background=BG)
        body = ttk.Frame(dialog, padding=22)
        body.pack(fill="both", expand=True)
        ttk.Label(
            body, text="Всё необходимое настраивается автоматически", style="Sub.TLabel"
        ).pack(pady=10)
        Action(
            body,
            "Проверить и восстановить",
            lambda: (dialog.destroy(), self.repair_components()),
            width=300,
        ).pack(pady=10)
        Action(body, "Расширенные настройки", self.advanced_settings, width=300).pack(pady=10)
        Action(body, "Диагностика", self.diagnostics.deiconify, width=300).pack(pady=10)
        Action(body, "О программе и лицензии", self.about, width=300).pack(pady=10)

    def about(self):
        dialog = tk.Toplevel(self)
        dialog.title("О программе — NoteForge")
        dialog.configure(background=BG)
        dialog.geometry("820x600")
        body = ttk.Frame(dialog, padding=20)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text=f"NoteForge {__version__} · Bred Studio", style="Title.TLabel").pack(
            anchor="w", pady=(0, 15)
        )
        text = tk.Text(
            body,
            background=PANEL,
            foreground=TEXT,
            wrap="word",
            borderwidth=0,
            font=("Segoe UI", 10),
            padx=15,
            pady=15,
        )
        scroll = ttk.Scrollbar(body, orient="vertical", command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        scroll.pack(side="right", fill="y")
        text.pack(fill="both", expand=True)
        text.insert(
            "1.0", (resource_root() / "THIRD_PARTY_LICENSES.md").read_text(encoding="utf-8")
        )
        text.configure(state="disabled")

    def advanced_settings(self):
        dialog = tk.Toplevel(self)
        dialog.title("Расширенные настройки — NoteForge")
        dialog.configure(background=BG)
        body = ttk.Frame(dialog, padding=20)
        body.pack(fill="both", expand=True)
        for label, variable in (
            ("Темп · Авто или BPM", self.bpm),
            ("Размер", self.signature),
            ("Квантование", self.subdivision),
            ("Смещение сетки", self.offset),
            ("Потоки обработки", self.threads),
            ("Режим входа", self.mode),
        ):
            row = ttk.Frame(body)
            row.pack(fill="x", pady=6)
            ttk.Label(row, text=label, width=24).pack(side="left")
            choices = (
                {
                    "Размер": ["4/4", "3/4", "6/8", "7/8"],
                    "Квантование": ["4", "8", "16", "32", "Выкл."],
                    "Режим входа": ["Полный микс", "Только барабаны"],
                }
            ).get(label)
            control = (
                ttk.Combobox(row, textvariable=variable, values=choices, state="readonly")
                if choices
                else ttk.Entry(row, textvariable=variable)
            )
            control.pack(side="left")
        Action(body, "Готово", dialog.destroy).pack(pady=12)

    def cancel_operation(self):
        if self.worker and self.worker.is_alive():
            self.token.cancel()
            self.display_stage.set("Завершаем операцию…")
        else:
            self.show("home")

    def retry(self):
        if self.worker and self.worker.is_alive():
            return
        if self._job in ("startup", "repair"):
            self.repair_components()
        elif self._job == "score":
            self.regenerate_score()
        else:
            self.start_analysis()

    def _poll(self):
        if self.processing_started is not None:
            seconds = int(time.monotonic() - self.processing_started)
            self.elapsed.set(f"Прошло {seconds // 60}:{seconds % 60:02}")
        while True:
            try:
                item = self.messages.get_nowait()
            except queue.Empty:
                break
            if item[0] == "drop":
                self.dropped_files(item[1])
            elif item[0] == "progress":
                stages = {
                    "Проверка модели": "Подготовка композиции",
                    "Декодирование аудио": "Подготовка композиции",
                    "Разделение инструментов": "Анализ музыкальных инструментов",
                    "Распознавание": "Распознавание барабанов",
                    "Экспорт": "Создание нотной партитуры",
                }
                self.display_stage.set(stages.get(item[1], item[1]))
                if item[2] is None:
                    self.progress.configure(mode="indeterminate")
                    self.progress.start(16)
                else:
                    self.progress.stop()
                    self.progress.configure(mode="determinate", value=item[2] * 100)
            elif item[0] == "download":
                self.display_stage.set(
                    f"Подготовка приложения · {item[1] / 1048576:.1f} из {item[2] / 1048576:.1f} МБ"
                )
                self.progress["value"] = item[1] / max(1, item[2]) * 100
            else:
                self.progress.stop()
                self.processing_started = None
                self.worker = None
                if item[0] == "done":
                    self.progress["value"] = 100
                    item[1](item[2])
                elif item[0] == "cancelled":
                    self.status.set("Обработка отменена")
                    self.show("home")
                else:
                    self.retry_button.set_text("Повторить")
                    self.retry_button.pack(side="left", padx=6)
                    self.display_stage.set("Не удалось завершить операцию")
                    self.error_text.set(
                        "Проверьте доступность файла и свободное место. "
                        "Можно повторить попытку; подробности сохранены в диагностике."
                    )
                    self.show("process")
        self._button_state()
        if self.player.opened and self.report:
            try:
                seconds, duration = self.player.position, self.report["duration_seconds"]
                self.position_label.configure(
                    text=f"{int(seconds) // 60}:{int(seconds) % 60:02} / "
                    f"{int(duration) // 60}:{int(duration) % 60:02}"
                )
                x = seconds / max(duration, 0.001) * self.wave.winfo_width()
                self.wave.coords("cursor", x, 0, x, self.wave.winfo_height())
            except (RuntimeError, ValueError):
                pass
        self.after(100, self._poll)

    def destroy(self):
        if hasattr(self, "file_drop"):
            self.file_drop.close()
        self.token.cancel()
        self.score.token.cancel()
        for timer in self.tk.splitlist(self.tk.call("after", "info")):
            self.tk.call("after", "cancel", timer)
        super().destroy()


def run():
    with app_running_marker():
        Studio().mainloop()
    return 0
