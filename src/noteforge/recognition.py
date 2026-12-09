"""Conservative fusion of actual model events; never synthesize missing hits."""

from bisect import bisect_left, bisect_right

DEFAULT_RECOGNITION_PATH = "separated"
DEFAULT_SELECTION_EVIDENCE = "docs/benchmarks/2026-12-09-alpha2-paths.json"


def hybrid_events(direct, separated, tolerance=0.03, minimum_activation=0.8):
    if not 0 < tolerance <= 0.1 or not 0 <= minimum_activation <= 1:
        raise ValueError("Некорректные параметры объединения событий")
    direct = sorted(direct, key=lambda e: (e.time_seconds, e.midi_note))
    times = [event.time_seconds for event in direct]
    result = list(direct)
    last_added = {}
    added, duplicates, conflicts, weak = 0, 0, 0, 0
    for event in sorted(separated, key=lambda e: (e.time_seconds, e.midi_note)):
        left = bisect_left(times, event.time_seconds - tolerance - 1e-9)
        right = bisect_right(times, event.time_seconds + tolerance + 1e-9)
        nearby = direct[left:right]
        if any(candidate.instrument == event.instrument for candidate in nearby):
            duplicates += 1
        elif nearby:
            # An unmatched simultaneous class disagreement is ambiguous. Keep
            # the direct observations, rather than invent a correction/chord.
            conflicts += 1
        elif event.confidence is None or event.confidence < minimum_activation:
            weak += 1
        elif (event.time_seconds - last_added.get(event.instrument, float("-inf"))
              <= tolerance + 1e-9):
            duplicates += 1
        else:
            result.append(event)
            last_added[event.instrument] = event.time_seconds
            added += 1
    return sorted(result, key=lambda e: (e.time_seconds, e.midi_note)), {
        "policy": "retain-direct-add-separated-high-activation-without-nearby-conflict",
        "matching_seconds": tolerance, "minimum_addition_activation": minimum_activation,
        "direct_count": len(direct), "separated_count": len(separated),
        "added": added, "duplicate_candidates": duplicates,
        "ambiguous_class_candidates": conflicts, "weak_candidates": weak,
    }
