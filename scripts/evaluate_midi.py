"""Evaluate a real pipeline result against a licensed, locally supplied reference MIDI."""

import argparse
import json
from pathlib import Path

import mido

from noteforge.core import DRUMS, DrumEvent
from noteforge.evaluation import evaluate

# Factual class correspondence from Magenta's 8-hit drum_data_map.
PITCH_GROUPS = {
    "kick": (36,), "snare": (38, 40, 37, 39), "tom": (48, 50, 45, 47, 43, 58, 64),
    "hihat": (46, 26, 42, 22, 44, 54, 70), "ride": (51, 59),
    "ride_bell_cowbell": (53, 56), "crash": (49, 55, 57, 52), "clave": (75,),
}


def reference_events(path):
    mapping = {
        pitch: instrument for instrument, pitches in PITCH_GROUPS.items() for pitch in pitches
    }
    events, unsupported = [], []
    seconds = 0
    for message in mido.MidiFile(path):
        seconds += message.time
        if message.type != "note_on" or not message.velocity:
            continue
        instrument = mapping.get(message.note)
        if instrument is None:
            unsupported.append({"time_seconds": seconds, "midi_note": message.note})
            continue
        events.append(DrumEvent(
            seconds, instrument, DRUMS[instrument][0], message.velocity, source="reference",
        ))
    return events, unsupported


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("result", type=Path)
    parser.add_argument("reference", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = json.loads(args.result.read_text(encoding="utf-8"))
    predicted = [DrumEvent(**event) for event in result["original_events"]]
    reference, unsupported = reference_events(args.reference)
    metrics = evaluate(reference, predicted)
    metrics.update(
        reference_count=len(reference), predicted_count=len(predicted),
        unsupported_reference_events=unsupported,
        inference_seconds=result["inference_seconds"],
        duration_seconds=result["duration_seconds"],
        real_time_factor=result["inference_seconds"] / result["duration_seconds"],
        class_mapping_source="https://github.com/magenta/magenta/blob/main/"
        "magenta/models/onsets_frames_transcription/drum_mappings.py",
        warning="One sample is not a representative accuracy benchmark; grouped classes are used.",
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )
    print(json.dumps(metrics, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
