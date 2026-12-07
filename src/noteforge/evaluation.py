"""One-to-one onset matching within a class; no reference event can match twice."""

from collections import defaultdict


def evaluate(reference, predicted, tolerance=0.05):
    if not 0 < tolerance <= 1:
        raise ValueError("Допуск времени должен быть положительным и не больше секунды")
    expected, actual = defaultdict(list), defaultdict(list)
    for event in reference:
        expected[event.instrument].append(event.time_seconds)
    for event in predicted:
        actual[event.instrument].append(event.time_seconds)
    true_positives = 0
    offsets = []
    classes = {}
    for instrument in sorted(set(expected) | set(actual)):
        truth, found = sorted(expected[instrument]), sorted(actual[instrument])
        left, right, matched = 0, 0, 0
        while left < len(truth) and right < len(found):
            difference = found[right] - truth[left]
            if difference < -tolerance - 1e-9:
                right += 1
            elif difference > tolerance + 1e-9:
                left += 1
            else:
                offsets.append(abs(difference))
                matched += 1
                left += 1
                right += 1
        true_positives += matched
        classes[instrument] = {
            "tp": matched, "fp": len(found) - matched, "fn": len(truth) - matched,
        }
    false_positives = len(predicted) - true_positives
    false_negatives = len(reference) - true_positives
    precision = true_positives / len(predicted) if predicted else (0 if reference else 1)
    recall = true_positives / len(reference) if reference else (0 if predicted else 1)
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0
    return {
        "tolerance_seconds": tolerance, "tp": true_positives,
        "fp": false_positives, "fn": false_negatives,
        "precision": precision, "recall": recall, "f1": f1,
        "mean_absolute_time_error_seconds": sum(offsets) / len(offsets) if offsets else None,
        "classes": classes,
    }
