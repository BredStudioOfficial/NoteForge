import mido
import pytest

from noteforge.core import DrumEvent, MusicalGrid
from noteforge.export import export_midi


def test_midi_keeps_all_simultaneous_and_close_hits(tmp_path):
    events = [
        DrumEvent(0, "kick", 36, 100),
        DrumEvent(0, "hihat", 42, 60),
        DrumEvent(0.013, "kick", 36, 70),
        DrumEvent(3.77, "snare", 38, 90),
    ]
    path = tmp_path / "партия.mid"
    export_midi(events, path, MusicalGrid(90, 3, 4), duration=8)
    midi = mido.MidiFile(path)
    seconds = 0
    found = []
    for message in midi:
        seconds += message.time
        if message.type == "note_on":
            assert message.channel == 9
            found.append((seconds, message.note, message.velocity))
    assert len(found) == len(events)
    for actual, event in zip(found, events, strict=True):
        assert actual[0] == pytest.approx(event.time_seconds, abs=0.001)
        assert actual[1:] == (event.midi_note, event.velocity)
    assert seconds == pytest.approx(8, abs=0.001)
    signature = next(m for m in midi.tracks[0] if m.type == "time_signature")
    assert (signature.numerator, signature.denominator) == (3, 4)


def test_quantized_midi_requires_quantized_times(tmp_path):
    with pytest.raises(ValueError, match="квантованного"):
        export_midi([DrumEvent(1, "kick", 36, 100)], tmp_path / "x.mid", MusicalGrid(), True)
