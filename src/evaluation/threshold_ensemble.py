"""Decision-threshold tuning and probability ensembles for trained FanSense models.

Everything is chosen on the VALIDATION set; the test set is scored once at the end.
No model is retrained here: we only change how the fall probability is turned into
a decision (threshold) or average the probabilities of several models (ensemble).
"""

import itertools

import numpy as np
import torch


def predict_fall_proba(model, X, device, batch_size=64):
    """P(fall) for every window in X (numpy array, (N, 100, 52))."""
    model = model.to(device).eval()
    out = []
    with torch.no_grad():
        for i in range(0, len(X), batch_size):
            xb = torch.as_tensor(X[i:i + batch_size], dtype=torch.float32, device=device)
            out.append(torch.softmax(model(xb), dim=1)[:, 1].cpu().numpy())
    return np.concatenate(out)


def metrics_at(y_true, p_fall, threshold=0.5):
    """Binary metrics when "fall" means p_fall >= threshold."""
    y_true = np.asarray(y_true).astype(int)
    y_pred = (np.asarray(p_fall) >= threshold).astype(int)
    tp = int(((y_pred == 1) & (y_true == 1)).sum())
    fn = int(((y_pred == 0) & (y_true == 1)).sum())
    fp = int(((y_pred == 1) & (y_true == 0)).sum())
    tn = int(((y_pred == 0) & (y_true == 0)).sum())
    recall = tp / max(tp + fn, 1)
    precision = tp / max(tp + fp, 1)
    f1 = 2 * precision * recall / max(precision + recall, 1e-12)
    return {
        "threshold": float(threshold),
        "accuracy": (tp + tn) / len(y_true),
        "fall_recall": recall,
        "fall_precision": precision,
        "fall_f1": f1,
        "false_alarm_rate": fp / max(fp + tn, 1),
        "falls_caught": f"{tp}/{tp + fn}",
        "false_alarms": f"{fp}/{fp + tn}",
    }


THRESHOLDS = np.round(np.arange(0.20, 0.81, 0.05), 2)


def pick_threshold(y_val, p_val, objective="accuracy", thresholds=THRESHOLDS):
    """Threshold with the best validation `objective`; ties go to the one closest to 0.5."""
    scored = [(metrics_at(y_val, p_val, t)[objective], -abs(t - 0.5), t) for t in thresholds]
    return max(scored)[2]


def best_ensemble(y_val, probs_val, objective="accuracy", weight_step=0.1, thresholds=THRESHOLDS):
    """Search ensemble weights (summing to 1) and threshold on validation.

    probs_val: dict name -> P(fall) on validation. Returns (weights dict, threshold, val score).
    Ties prefer equal weights and a threshold near 0.5 (the simplest choice).
    """
    names = list(probs_val)
    steps = np.round(np.arange(0, 1 + 1e-9, weight_step), 2)
    best = None
    for w in itertools.product(steps, repeat=len(names)):
        if abs(sum(w) - 1) > 1e-6:
            continue
        p = sum(wi * probs_val[n] for wi, n in zip(w, names))
        for t in thresholds:
            score = metrics_at(y_val, p, t)[objective]
            key = (score, -np.std(w), -abs(t - 0.5))
            if best is None or key > best[0]:
                best = (key, dict(zip(names, map(float, w))), float(t))
    return best[1], best[2], best[0][0]


def combine(probs, weights):
    return sum(weights[n] * probs[n] for n in weights)
