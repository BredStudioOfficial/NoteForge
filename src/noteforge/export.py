"""MIDI channel 10 and standards-based unpitched MusicXML export."""

import math
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

import mido

from noteforge.core import DRUMS, PPQ, MusicalGrid


def export_midi(events, path, grid: MusicalGrid, quantized=False, duration=0):
    midi = mido.MidiFile(type=1, ticks_per_beat=PPQ)
    meta = mido.MidiTrack()
    midi.tracks.append(meta)
    meta.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(grid.bpm)))
    meta.append(mido.MetaMessage(
        "time_signature", numerator=grid.beats, denominator=grid.beat_type,
    ))
    track = mido.MidiTrack()
    midi.tracks.append(track)
    messages = []
    by_pitch = defaultdict(list)
    for event in events:
        tick = event.quantized_tick if quantized else grid.tick(event.time_seconds)
        if tick is None:
            raise ValueError("У события нет квантованного времени")
        by_pitch[event.midi_note].append((tick, event))
    for pitch, hits in by_pitch.items():
        hits.sort(key=lambda hit: hit[0])
        for index, (tick, event) in enumerate(hits):
            length = max(1, round(PPQ * grid.bpm / 60 * 0.05))
            if index + 1 < len(hits) and hits[index + 1][0] > tick:
                length = min(length, hits[index + 1][0] - tick)
            messages.append((tick, 1, mido.Message(
                "note_on", channel=9, note=pitch, velocity=event.velocity,
            )))
            messages.append((tick + length, 0, mido.Message(
                "note_off", channel=9, note=pitch, velocity=0,
            )))
    previous = 0
    for tick, _, message in sorted(messages, key=lambda item: (item[0], item[1])):
        track.append(message.copy(time=tick - previous))
        previous = tick
    track.append(mido.MetaMessage("end_of_track", time=max(0, grid.tick(duration) - previous)))
    midi.save(str(path))


def _element(parent, tag, text=None, **attributes):
    result = ET.SubElement(parent, tag, {key: str(value) for key, value in attributes.items()})
    if text is not None:
        result.text = str(text)
    return result


TYPES = {1920: "whole", 960: "half", 480: "quarter", 240: "eighth", 120: "16th", 60: "32nd"}


def _note(parent, length, instrument=None, chord=False, velocity=None, grace=False):
    note = _element(parent, "note")
    if grace:
        _element(note, "grace", slash="yes")
    if chord:
        _element(note, "chord")
    if instrument:
        _, _, step, octave, cross = DRUMS[instrument]
        unpitched = _element(note, "unpitched")
        _element(unpitched, "display-step", step)
        _element(unpitched, "display-octave", octave)
    else:
        _element(note, "rest")
    if not grace:
        _element(note, "duration", length)
    if instrument:
        _element(note, "instrument", id=f"I-{instrument}")
    _element(note, "voice", 1)
    if length in TYPES:
        _element(note, "type", TYPES[length])
    if instrument:
        _element(note, "stem", "up")
        if cross:
            _element(note, "notehead", "x")
        if velocity is not None:
            note.set("dynamics", str(round(velocity / 127 * 100, 2)))
    return note


def _rests(measure, start, end):
    while start < end:
        # Split rests at quarter-note boundaries for readable bar structure.
        available = min(end - start, PPQ - start % PPQ)
        length = next((value for value in TYPES if value <= available), available)
        _note(measure, length)
        start += length


def export_musicxml(events, path, grid: MusicalGrid, duration=0, title="Барабанная партия"):
    """One voice with simultaneous hits as chords; never discard colliding events."""
    score = ET.Element("score-partwise", version="4.0")
    _element(_element(score, "work"), "work-title", title)
    identification = _element(score, "identification")
    _element(identification, "creator", "Bred Studio", type="software")
    defaults = _element(score, "defaults")
    scaling = _element(defaults, "scaling")
    _element(scaling, "millimeters", 7)
    _element(scaling, "tenths", 40)
    layout = _element(defaults, "page-layout")
    _element(layout, "page-height", 1697)
    _element(layout, "page-width", 1200)
    margins = _element(layout, "page-margins", type="both")
    for side in ("left", "right", "top", "bottom"):
        _element(margins, f"{side}-margin", 80)
    part_list = _element(score, "part-list")
    score_part = _element(part_list, "score-part", id="P1")
    _element(score_part, "part-name", "Ударная установка")
    for instrument, (pitch, label, *_rest) in DRUMS.items():
        score_instrument = _element(score_part, "score-instrument", id=f"I-{instrument}")
        _element(score_instrument, "instrument-name", label)
    for instrument, (pitch, *_rest) in DRUMS.items():
        midi_instrument = _element(score_part, "midi-instrument", id=f"I-{instrument}")
        _element(midi_instrument, "midi-channel", 10)
        _element(midi_instrument, "midi-unpitched", pitch + 1)
    part = _element(score, "part", id="P1")
    groups = defaultdict(list)
    for event in events:
        tick = event.quantized_tick
        if tick is None:
            tick = grid.tick(event.time_seconds)
        groups[tick].append(event)
    total = max(grid.tick(duration), max(groups, default=0) + 1)
    measure_count = max(1, math.ceil(total / grid.measure_ticks))
    by_measure = defaultdict(list)
    for tick in sorted(groups):
        by_measure[tick // grid.measure_ticks].append(tick)
    for number in range(measure_count):
        measure = _element(part, "measure", number=number + 1)
        if number == 0:
            attributes = _element(measure, "attributes")
            _element(attributes, "divisions", PPQ)
            time = _element(attributes, "time")
            _element(time, "beats", grid.beats)
            _element(time, "beat-type", grid.beat_type)
            _element(_element(attributes, "clef"), "sign", "percussion")
            direction = _element(measure, "direction", placement="above")
            metronome = _element(_element(direction, "direction-type"), "metronome")
            _element(metronome, "beat-unit", "quarter")
            _element(metronome, "per-minute", grid.bpm)
            _element(direction, "sound", tempo=str(grid.bpm))
        start = number * grid.measure_ticks
        end = start + grid.measure_ticks
        cursor = start
        ticks = by_measure[number]
        previous_length = 0
        for index, tick in enumerate(ticks):
            _rests(measure, cursor, tick)
            next_tick = ticks[index + 1] if index + 1 < len(ticks) else end
            available = min(PPQ - tick % PPQ, next_tick - tick, end - tick)
            length = next((value for value in TYPES if value <= available), available)
            same_pitch = defaultdict(list)
            for event in groups[tick]:
                same_pitch[event.midi_note].append(event)
            main_events = []
            for hits in same_pitch.values():
                hits.sort(key=lambda event: event.time_seconds)
                for event in hits[:-1]:
                    _note(measure, 120, event.instrument, velocity=event.velocity, grace=True)
                main_events.append(hits[-1])
            for chord_index, event in enumerate(main_events):
                note = _note(measure, length, event.instrument, chord_index > 0, event.velocity)
                if chord_index == 0 and length in (120, 240):
                    left = (
                        index > 0 and ticks[index - 1] // PPQ == tick // PPQ
                        and tick - ticks[index - 1] == previous_length
                        and previous_length in (120, 240)
                    )
                    right = (
                        index + 1 < len(ticks) and next_tick // PPQ == tick // PPQ
                        and next_tick - tick == length
                    )
                    if left or right:
                        value = "continue" if left and right else ("end" if left else "begin")
                        _element(note, "beam", value, number=1)
                    if length == 120:
                        left2 = left and previous_length == 120
                        right2 = right and next_tick - tick == 120
                        if left2 or right2:
                            value = (
                                "continue" if left2 and right2 else ("end" if left2 else "begin")
                            )
                            _element(note, "beam", value, number=2)
            cursor = tick + length
            previous_length = length
        _rests(measure, cursor, end)
    ET.indent(score)
    ET.ElementTree(score).write(Path(path), encoding="utf-8", xml_declaration=True)
