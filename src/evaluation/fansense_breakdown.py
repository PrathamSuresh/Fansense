"""Score fall detection on FanSense windows, overall and broken down.

Used by notebooks 26-28. Works on any binary model (0 = not fall, 1 = fall).
New file: does not change how any existing notebook or src function behaves.
"""

import numpy as np
import pandas as pd
import torch


@torch.no_grad()
def predict(model, X, device, batch_size=64):
    """Return (predicted labels, fall probabilities) for windows X (N, 100, 52)."""
    model.eval()
    probs = []
    for i in range(0, len(X), batch_size):
        xb = torch.as_tensor(X[i:i + batch_size], dtype=torch.float32, device=device)
        probs.append(torch.softmax(model(xb), dim=1)[:, 1].cpu().numpy())
    p_fall = np.concatenate(probs)
    return (p_fall >= 0.5).astype(int), p_fall


def scores(y, pred):
    """Fall recall, precision, F1, false alarm rate and accuracy."""
    y, pred = np.asarray(y), np.asarray(pred)
    tp = int(((y == 1) & (pred == 1)).sum()); fn = int(((y == 1) & (pred == 0)).sum())
    fp = int(((y == 0) & (pred == 1)).sum()); tn = int(((y == 0) & (pred == 0)).sum())
    recall = tp / (tp + fn) if tp + fn else np.nan
    precision = tp / (tp + fp) if tp + fp else np.nan
    f1 = 2 * precision * recall / (precision + recall) if tp else 0.0
    far = fp / (fp + tn) if fp + tn else np.nan
    return {"windows": len(y), "falls": tp + fn, "fall_recall": recall, "fall_precision": precision,
            "fall_f1": f1, "false_alarm_rate": far, "accuracy": (tp + tn) / len(y)}


def breakdown(y, pred, meta):
    """Table of scores: overall, by person and by fan setting (meta = window metadata)."""
    rows = [{"group": "overall", "value": "all", **scores(y, pred)}]
    for col in ("participant_id", "fan_setting"):
        order = ["off", "low", "medium", "high"] if col == "fan_setting" else sorted(meta[col].unique())
        for v in order:
            m = (meta[col] == v).to_numpy()
            if m.any():
                rows.append({"group": col, "value": v, **scores(y[m], pred[m])})
    return pd.DataFrame(rows).round(3)


def flagged_by_activity(pred, meta):
    """Share of each activity's windows predicted as fall (which activities cause false alarms)."""
    return (pd.Series(pred, index=meta.index).groupby(meta["activity"]).mean()
            .reindex(["fall", "jump", "sit", "stand", "walk"]).round(3).rename("predicted_fall_share"))
