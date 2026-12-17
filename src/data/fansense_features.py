"""Hand-made trial-level features for FanSense (used by notebook 31). New file.

One feature vector per 3 s trial: how much and how sharply the CSI changes (motion
trace from fansense_peak_windows.peak_centre's definition), where the peak is, how much
the signal level differs before vs after the peak and start vs end of the trial (a
fall ends lying down), the frequency content of the motion and how coherent it is
across subcarriers.

per_person_norm() re-scales every feature for each person using that person's own
reference trials (in notebook 31: their fan-off trials; labels are not used), so a
person whose CSI is generally stronger or weaker is put on the same scale as others.
"""

import numpy as np
import pandas as pd

FEATURE_NAMES = ["m_max", "m_mean", "m_std", "m_peak_ratio", "m_p90", "m_halfwidth", "m_peakpos",
                 "rawm_mean", "rawm_max", "lvl_abs", "lvl_norm", "pp_abs", "pp_p90", "corr_se",
                 "f_b1", "f_b2", "f_b3", "f_b4", "pc1", "sv0", "w_mean", "w_std", "m_above2med",
                 "amp_mean", "amp_std"]
META = ("recording_id", "participant_id", "activity", "fan_setting", "trial", "binary_label")


def motion_trace(a, smooth=15):
    z = (a - a.mean(0)) / (a.std(0) + 1e-6)
    m = np.abs(np.diff(z, axis=0)).mean(1)
    return np.convolve(m, np.ones(smooth) / smooth, mode="same"), z


def features(a):
    """a: (packets, 52) amplitude of one trial -> (25,) features (FEATURE_NAMES)."""
    a = a.astype(np.float64)
    m, z = motion_trace(a)
    raw_m = np.abs(np.diff(a, axis=0)).mean(1)
    pk, n = int(m.argmax()), len(m)
    med = np.median(m) + 1e-9
    half = m >= (m.max() + med) / 2
    s, e = a[:50], a[-50:]                                           # start vs end of the trial
    lvl = (e.mean(0) - s.mean(0)) / (np.sqrt((s.var(0) + e.var(0)) / 2) + 1e-6)
    b0, b1 = a[max(0, pk - 60):max(1, pk - 10)], a[min(n, pk + 10):min(n + 1, pk + 60)]   # before vs after peak
    if len(b0) < 5: b0 = a[:20]
    if len(b1) < 5: b1 = a[-20:]
    pp = (b1.mean(0) - b0.mean(0)) / (np.sqrt((b0.var(0) + b1.var(0)) / 2) + 1e-6)
    corr_se = np.corrcoef(s.mean(0), e.mean(0))[0, 1]
    f = np.abs(np.fft.rfft(m - m.mean())); f = f / (f.sum() + 1e-9)
    bands = [f[1:4].sum(), f[4:10].sum(), f[10:25].sum(), f[25:].sum()]
    sv = np.linalg.svd(z - z.mean(0), compute_uv=False)
    w = m[max(0, pk - 50):pk + 50]
    return np.array([
        m.max(), m.mean(), m.std(), m.max() / med, np.percentile(m, 90), half.sum(), pk / n,
        raw_m.mean(), raw_m.max(), np.abs(lvl).mean(), np.linalg.norm(lvl) / np.sqrt(len(lvl)),
        np.abs(pp).mean(), np.percentile(np.abs(pp), 90), corr_se, *bands, sv[0] ** 2 / (sv ** 2).sum(), sv[0],
        w.mean(), w.std(), (m > 2 * med).sum(), a.mean(), a.std(0).mean(),
    ])


def feature_table(recordings):
    """(X (n, 25), meta DataFrame) for a list of recordings from fansense_peak_windows.load_amplitudes."""
    X = np.stack([features(r["amplitude"]) for r in recordings])
    meta = pd.DataFrame([{k: r[k] for k in META} for r in recordings])
    return X, meta


def per_person_norm(X, meta, ref_mask):
    """Robust z-score of every feature per person, using only that person's rows where ref_mask is True."""
    Xn = X.copy()
    for p in meta["participant_id"].unique():
        rows = (meta["participant_id"] == p).to_numpy()
        ref = rows & np.asarray(ref_mask)
        Xn[rows] = (X[rows] - np.median(X[ref], 0)) / (X[ref].std(0) + 1e-9)
    return Xn
