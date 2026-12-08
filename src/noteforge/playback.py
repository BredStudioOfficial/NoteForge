"""One native Windows player; changing a track closes the previous one."""

import ctypes
import os
from pathlib import Path


class WindowsPlayer:
    def __init__(self):
        if os.name != "nt":
            raise RuntimeError("Проигрыватель доступен только на Windows")
        self.api = ctypes.windll.winmm
        self.alias = "noteforge_audio"
        self.opened = False
        self.path = None

    def _command(self, command):
        output = ctypes.create_unicode_buffer(512)
        error = self.api.mciSendStringW(command, output, len(output), None)
        if error:
            message = ctypes.create_unicode_buffer(512)
            self.api.mciGetErrorStringW(error, message, len(message))
            raise RuntimeError("Ошибка проигрывателя: " + message.value)
        return output.value

    def open(self, path):
        self.close()
        path = Path(path).resolve()
        if not path.is_file() or '"' in str(path):
            raise FileNotFoundError("Аудиодорожка не найдена")
        self._command(f'open "{path}" type mpegvideo alias {self.alias}')
        self.opened = True
        self.path = path
        self._command(f"set {self.alias} time format milliseconds")

    def play(self):
        if self.opened:
            self._command(f"play {self.alias}")

    def pause(self):
        if self.opened:
            self._command(f"pause {self.alias}")

    def stop(self):
        if self.opened:
            self._command(f"stop {self.alias}")
            self.seek(0)

    def seek(self, seconds):
        if self.opened:
            was_playing = self._command(f"status {self.alias} mode") == "playing"
            self._command(f"seek {self.alias} to {max(0, round(seconds * 1000))}")
            if was_playing:
                self.play()

    def volume(self, value):
        if self.opened:
            self._command(f"setaudio {self.alias} volume to {max(0, min(1000, int(value)))}")

    @property
    def position(self):
        return int(self._command(f"status {self.alias} position")) / 1000 if self.opened else 0

    def close(self):
        if self.opened:
            self._command(f"close {self.alias}")
            self.opened = False
        self.path = None
