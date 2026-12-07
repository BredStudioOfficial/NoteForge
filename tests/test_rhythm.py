import pytest

from noteforge.core import DrumEvent, MusicalGrid
from noteforge.rhythm import quantize


@pytest.mark.parametrize("subdivision", [4, 8, 16, 32, None])
def test_quantization_preserves_original_times_and_objects(subdivision):
    original = DrumEvent(1.234, "snare", 38, 90, 0.8)
    result = quantize([original], MusicalGrid(120, offset_seconds=0.1), subdivision)[0]
    assert original.quantized_tick is None
    assert result.time_seconds == original.time_seconds
    assert result.velocity == original.velocity
    if subdivision is None:
        assert result.quantized_tick is None
    else:
        assert result.quantized_tick >= 0


@pytest.mark.parametrize("bpm", [0, -1, float("nan"), float("inf")])
def test_invalid_tempo_is_rejected(bpm):
    with pytest.raises(ValueError):
        MusicalGrid(bpm)
