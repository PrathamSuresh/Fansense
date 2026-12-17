"""Recording-level binary metrics shared by the experiment and demo exporter."""

import numpy as np
from sklearn.metrics import average_precision_score


def decisions(actual, predicted):
    actual, predicted = np.asarray(actual, dtype=bool), np.asarray(predicted, dtype=bool)
    tp = int((actual & predicted).sum())
    fp = int((~actual & predicted).sum())
    fn = int((actual & ~predicted).sum())
    tn = int((~actual & ~predicted).sum())
    recall, false_alarm = tp / (tp + fn), fp / (fp + tn)
    return dict(tp=tp, fp=fp, fn=fn, tn=tn, fall_recall=recall,
                false_alarm_rate=false_alarm, balanced_accuracy=(recall + 1 - false_alarm) / 2,
                accuracy=(tp + tn) / len(actual))


def evaluate(actual, scores, threshold):
    return decisions(actual, np.asarray(scores) >= threshold) | {
        'average_precision': float(average_precision_score(actual, scores)),
    }
