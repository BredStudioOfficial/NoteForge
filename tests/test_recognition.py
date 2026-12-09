from noteforge.core import DrumEvent
from noteforge.recognition import hybrid_events


def hit(seconds, instrument, note, confidence=0.9):
    return DrumEvent(seconds, instrument, note, 83, confidence=confidence)


def test_fusion_preserves_observations_and_rejects_duplicate_weak_and_class_conflicts():
    direct = [hit(1, "kick", 36), hit(2, "snare", 38)]
    separated = [hit(1.02, "kick", 36), hit(2.01, "tom", 48),
                 hit(3, "hihat", 42, 0.79), hit(4, "crash", 49), hit(4.01, "crash", 49)]
    result, report = hybrid_events(direct, separated)
    assert result == [*direct, separated[3]]
    assert all(any(e is original for original in direct + separated) for e in result)
    assert report["added"] == 1
    assert report["duplicate_candidates"] == 2
    assert report["ambiguous_class_candidates"] == 1
    assert report["weak_candidates"] == 1


def test_empty_separator_cannot_remove_any_direct_hit():
    direct = [hit(0, "kick", 36), hit(0, "snare", 38), hit(0.1, "snare", 38)]
    result, _ = hybrid_events(direct, [])
    assert result == direct
    assert hybrid_events([], [hit(0.1, "kick", 36)])[0][0].time_seconds == 0.1
