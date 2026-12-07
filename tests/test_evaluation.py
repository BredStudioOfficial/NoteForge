import pytest

from noteforge.core import DrumEvent
from noteforge.evaluation import evaluate


def event(time, instrument="kick"):
    return DrumEvent(time, instrument, 36 if instrument == "kick" else 38, 100)


def test_duplicate_predictions_and_wrong_class_do_not_inflate_accuracy():
    score = evaluate([event(1), event(2)], [event(1.02), event(1.03), event(2, "snare")])
    assert (score["tp"], score["fp"], score["fn"]) == (1, 2, 1)
    assert score["precision"] == pytest.approx(1 / 3)
    assert score["recall"] == 0.5


def test_sorted_matching_reaches_maximum_cardinality_at_boundaries():
    score = evaluate([event(1), event(1.06)], [event(1.05), event(1.11)])
    assert score["tp"] == 2
    assert score["f1"] == 1
