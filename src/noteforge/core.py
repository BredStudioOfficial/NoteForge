"""Shared, immutable data contracts; original timestamps never change."""

import math
from dataclasses import asdict, dataclass
from threading import Event

PPQ = 480
DRUMS = {
    "kick": (36, "Бас-бочка", "F", 4, False),
    "snare": (38, "Малый / rim / хлопок (общий класс)", "C", 5, False),
    "tom": (48, "Томы / низкая конга (общий класс)", "E", 5, False),
    "hihat": (42, "Хай-хэт / шейкеры (общий класс)", "G", 5, True),
    "ride": (51, "Райд", "F", 5, True),
    "ride_bell_cowbell": (53, "Колокол райда / ковбелл (общий класс)", "G", 5, True),
    "crash": (49, "Крэш", "A", 5, True),
    "clave": (75, "Клаве", "B", 5, True),
}


class CancelledError(Exception):
    """Processing was cancelled by the user."""


class CancellationToken:
    def __init__(self):
        self._event = Event()

    def cancel(self):
        self._event.set()

    def check(self):
        if self._event.is_set():
            raise CancelledError("Обработка отменена")


@dataclass(frozen=True)
class DrumEvent:
    time_seconds: float
    instrument: str
    midi_note: int
    velocity: int
    confidence: float | None = None
    source: str = "model"
    quantized_tick: int | None = None

    def __post_init__(self):
        if not math.isfinite(self.time_seconds) or self.time_seconds < 0:
            raise ValueError("Время события должно быть конечным и неотрицательным")
        if self.instrument not in DRUMS or self.midi_note != DRUMS[self.instrument][0]:
            raise ValueError("Неподдерживаемый инструмент или MIDI note")
        if not 1 <= self.velocity <= 127:
            raise ValueError("Velocity должен быть в диапазоне 1–127")
        if self.confidence is not None and not 0 <= self.confidence <= 1:
            raise ValueError("Активация должна быть в диапазоне 0–1")
        if self.quantized_tick is not None and self.quantized_tick < 0:
            raise ValueError("Квантованное время должно быть неотрицательным")

    def to_dict(self):
        return asdict(self)


@dataclass(frozen=True)
class MusicalGrid:
    bpm: float = 120.0
    beats: int = 4
    beat_type: int = 4
    offset_seconds: float = 0.0

    def __post_init__(self):
        if not math.isfinite(self.bpm) or not 20 <= self.bpm <= 400:
            raise ValueError("BPM должен быть в диапазоне 20–400")
        if not 1 <= self.beats <= 32 or self.beat_type not in (2, 4, 8, 16):
            raise ValueError("Неподдерживаемый музыкальный размер")
        if not math.isfinite(self.offset_seconds):
            raise ValueError("Смещение сетки должно быть конечным")

    def tick(self, seconds):
        # Absolute MIDI time remains nonnegative; negative grid offsets are allowed.
        return max(0, round(seconds * self.bpm * PPQ / 60))

    def seconds(self, tick):
        return tick * 60 / (self.bpm * PPQ)

    @property
    def measure_ticks(self):
        return self.beats * PPQ * 4 // self.beat_type
