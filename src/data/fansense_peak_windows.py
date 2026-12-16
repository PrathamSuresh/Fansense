"""One window per FanSense trial, centred on the trial's most active moment.

Used by notebook 29. A 3 s fall trial cut into fixed windows gives 4-5 windows that
are all labelled "fall", although most show standing or lying still. Here each trial
gives windows of the usual 100 packets (as WiFall) centred on where the CSI changes
most, so a fall window contains the fall. New file; no existing code changes.
"""

import pickle
from pathlib import Path

import numpy as np

KEEP = ("recording_id", "participant_id", "activity", "fan_setting", "trial", "binary_label", "amplitude")


def load_amplitudes(root, cache=None):
    """Return list of dicts (KEEP fields) for all approved FanSense trials; cached after the first call."""
    root = Path(root)
    cache = Path(cache or root / "data/processed/FanSense_amplitude/recordings.pkl")
    if cache.exists():
        return pickle.loads(cache.read_bytes())
    from src.data.load_fansense import load_fansense
    from src.preprocessing.pipeline import process_recordings
    recs, _ = load_fansense(root / "data/raw/FanSense", root / "data/processed/FanSense_packets")
    proc, _ = process_recordings(recs)
    rows = [{k: r[k] for k in KEEP} for r in proc]
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_bytes(pickle.dumps(rows))
    return rows


def peak_centre(amplitude, smooth=15):
    """Packet index where the CSI changes most (mean |difference| over subcarriers, smoothed)."""
    z = (amplitude - amplitude.mean(0)) / (amplitude.std(0) + 1e-6)
    motion = np.abs(np.diff(z, axis=0)).mean(1)
    motion = np.convolve(motion, np.ones(smooth) / smooth, mode="same")
    return int(motion.argmax()) + 1


def peak_windows(recordings, offsets=(0,), size=100):
    """Windows (N, size, 52), labels (N,) and metadata rows, one per recording and offset."""
    X, y, meta = [], [], []
    for r in recordings:
        a = r["amplitude"]
        c = peak_centre(a)
        for off in offsets:
            start = int(np.clip(c - size // 2 + off, 0, len(a) - size))
            X.append(a[start:start + size]); y.append(int(r["activity"] == "fall"))
            meta.append({k: r[k] for k in KEEP if k != "amplitude"} | {"peak": c, "offset": off, "start": start})
    return np.asarray(X, dtype=np.float32), np.asarray(y, dtype=np.int64), meta
