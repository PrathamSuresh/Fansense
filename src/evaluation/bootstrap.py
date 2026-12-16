"""Bootstrap confidence intervals for fall-detection scores (used by notebook 30).

Test trials are resampled with replacement, separately within each person, so every
resample keeps the same number of trials per person. The same resampled trials are
used for every condition, which gives paired differences between conditions.
Scores of several seeds are averaged inside each resample, so the interval covers
both test-set and seed variation. New file; no existing code changes.
"""

import numpy as np
import pandas as pd

METRICS = ("fall_recall", "fall_precision", "fall_f1", "false_alarm_rate", "accuracy")


def _scores(y, pred):
    """y (n,), pred (..., n) -> dict of arrays (...)."""
    tp = ((pred == 1) & (y == 1)).sum(-1); fp = ((pred == 1) & (y == 0)).sum(-1)
    fn = ((pred == 0) & (y == 1)).sum(-1); tn = ((pred == 0) & (y == 0)).sum(-1)
    with np.errstate(invalid="ignore", divide="ignore"):
        rec = tp / (tp + fn); prec = np.where(tp + fp > 0, tp / (tp + fp), 0.0)
        f1 = np.where(tp > 0, 2 * tp / (2 * tp + fp + fn), 0.0)
        far = fp / (fp + tn); acc = (tp + tn) / (tp + fp + fn + tn)
    return dict(zip(METRICS, (rec, prec, f1, far, acc)))


def prediction_cube(preds):
    """preds (rows: recording_id, target, condition, seed, binary_label, pred) ->
    (trials DataFrame, conditions, seeds, array [condition, seed, trial])."""
    trials = (preds.drop_duplicates("recording_id")[["recording_id", "target", "activity", "fan_setting", "binary_label"]]
              .sort_values(["target", "recording_id"]).reset_index(drop=True))
    conds = list(dict.fromkeys(preds["condition"])); seeds = sorted(preds["seed"].unique())
    wide = preds.pivot_table(index="recording_id", columns=["condition", "seed"], values="pred").loc[trials["recording_id"]]
    cube = np.stack([np.stack([wide[(c, s)].to_numpy() for s in seeds]) for c in conds]).astype(int)
    return trials, conds, seeds, cube


def resample_indices(groups, n_boot=2000, seed=0):
    """(n_boot, n) indices, resampled with replacement within each group."""
    rng = np.random.default_rng(seed)
    groups = np.asarray(groups)
    parts = [rng.choice(np.flatnonzero(groups == g), size=(n_boot, (groups == g).sum())) for g in pd.unique(groups)]
    return np.concatenate(parts, axis=1)


def bootstrap(trials, conds, cube, n_boot=2000, seed=0, mask=None):
    """Point estimate (mean over seeds) and 95% interval for each condition, plus raw resamples."""
    keep = np.ones(len(trials), bool) if mask is None else np.asarray(mask)
    y = trials["binary_label"].to_numpy()[keep]; cube = cube[..., keep]
    idx = resample_indices(trials["target"].to_numpy()[keep], n_boot, seed)
    point = _scores(y, cube)                                   # [cond, seed]
    boot = _scores(y[idx], cube[:, :, idx])                    # [cond, seed, n_boot]
    boot = {m: np.nanmean(v, axis=1) for m, v in boot.items()}  # average seeds -> [cond, n_boot]
    rows = []
    for i, c in enumerate(conds):
        row = {"condition": c}
        for m in METRICS:
            row[m] = np.nanmean(point[m][i]); row[m + "_seed_sd"] = np.nanstd(point[m][i])
            row[m + "_ci"] = tuple(np.round(np.nanpercentile(boot[m][i], [2.5, 97.5]), 3))
        rows.append(row)
    return pd.DataFrame(rows).set_index("condition"), boot


def paired_difference(boot, conds, a, b, metric="fall_f1"):
    """Mean, 95% interval and share of resamples where condition a beats condition b."""
    d = boot[metric][conds.index(a)] - boot[metric][conds.index(b)]
    lo, hi = np.nanpercentile(d, [2.5, 97.5])
    return {"comparison": f"{a} - {b}", "metric": metric, "mean_difference": round(float(np.nanmean(d)), 3),
            "ci_low": round(float(lo), 3), "ci_high": round(float(hi), 3), "share_a_better": round(float((d > 0).mean()), 3)}
