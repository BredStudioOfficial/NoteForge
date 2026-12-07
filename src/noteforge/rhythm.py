"""A constant-tempo grid and explicitly separate quantized events."""

from dataclasses import replace

import numpy as np

from noteforge.core import PPQ, MusicalGrid


def estimate_tempo(activations):
    """Autocorrelation of model onset activity; estimates, never invents hits."""
    curve = np.max(activations, axis=1).astype(np.float64)
    if len(curve) < 200 or float(curve.max(initial=0)) < 0.05:
        return None
    curve -= curve.mean()
    spectrum = np.fft.rfft(curve, n=2 * len(curve))
    correlation = np.fft.irfft(spectrum * spectrum.conj())[:len(curve)]
    lower, upper = 30, min(101, len(curve) - 1)  # 60–200 BPM at 100 Hz
    values = correlation[lower:upper]
    peaks = np.flatnonzero((values[1:-1] > values[:-2]) & (values[1:-1] >= values[2:])) + 1
    if not len(peaks):
        return None
    lag = int(peaks[np.argmax(correlation[lower:upper][peaks])] + lower)
    return round(6000 / lag, 2)


def quantize(events, grid: MusicalGrid, subdivision=16):
    if subdivision not in (4, 8, 16, 32, None):
        raise ValueError("Квантование: 4, 8, 16, 32 либо отключено")
    if subdivision is None:
        return [replace(event, quantized_tick=None) for event in events]
    step = PPQ * 4 // subdivision
    offset = grid.offset_seconds * grid.bpm * PPQ / 60
    result = []
    for event in events:
        original = event.time_seconds * grid.bpm * PPQ / 60
        tick = max(0, round(round((original - offset) / step) * step + offset))
        result.append(replace(event, quantized_tick=tick))
    return result
