import xml.etree.ElementTree as ET

import pytest

from noteforge.core import DRUMS, PPQ, DrumEvent, MusicalGrid
from noteforge.export import export_musicxml


@pytest.mark.parametrize("beats,beat_type", [(4, 4), (3, 4), (6, 8), (7, 8)])
def test_complete_measures_and_every_event_exported(tmp_path, beats, beat_type):
    grid = MusicalGrid(120, beats, beat_type)
    events = [DrumEvent(index * 0.17, name, data[0], 95)
              for index, (name, data) in enumerate(DRUMS.items())]
    events += [DrumEvent(0, "snare", 38, 80), DrumEvent(8, "kick", 36, 70)]
    path = tmp_path / "Ноты.musicxml"
    export_musicxml(events, path, grid, duration=12, title="Тест & музыка")
    score = ET.parse(path)
    found = score.findall(".//part/measure/note/unpitched/..")
    assert len(found) == len(events)
    ids = {item.attrib["id"] for item in score.findall(".//score-instrument")}
    assert all(note.find("instrument").attrib["id"] in ids for note in found)
    for measure in score.findall(".//part/measure"):
        lengths = [int(n.findtext("duration")) for n in measure.findall("note")
                   if n.find("chord") is None and n.find("grace") is None]
        assert sum(lengths) == beats * PPQ * 4 // beat_type
    assert score.findtext(".//clef/sign") == "percussion"
    assert score.findtext(".//work-title") == "Тест & музыка"
    assert score.find(".//notehead[.='x']") is not None


def test_silence_still_has_complete_score(tmp_path):
    path = tmp_path / "empty.musicxml"
    export_musicxml([], path, MusicalGrid(), duration=10)
    score = ET.parse(path)
    assert len(score.findall(".//part/measure")) == 5
    assert not score.findall(".//unpitched")


def test_quantized_same_instrument_collision_is_visible_as_grace_not_lost(tmp_path):
    events = [DrumEvent(1.37, "snare", 38, 90, quantized_tick=720),
              DrumEvent(1.51, "snare", 38, 80, quantized_tick=720)]
    path = tmp_path / "collision.musicxml"
    export_musicxml(events, path, MusicalGrid(60), duration=4)
    score = ET.parse(path)
    assert len(score.findall(".//unpitched")) == 2
    assert len(score.findall(".//grace")) == 1
    measure = score.find(".//part/measure")
    duration = sum(int(note.findtext("duration")) for note in measure.findall("note")
                   if note.find("grace") is None and note.find("chord") is None)
    assert duration == 1920
