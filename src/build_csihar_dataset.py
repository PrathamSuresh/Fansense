"""
Build binary fall-detection windows (N, 100, 52) from Moshiri et al.'s CSI-HAR dataset.
Maps: fall -> 1 (fall), all other 6 activities -> 0 (not fall).
Uses strict participant-disjoint splitting (users 1 & 2 -> train, user 3 -> val/test)
and training-split Z-score normalization to prevent data leakage.
"""
import glob
import os
import re
from pathlib import Path
import numpy as np

RAW_DIR = Path(os.path.expanduser("~/Desktop/CSI-HAR-Dataset-main/Dataset"))
OUT_DIR = Path("data/processed/CSI_HAR")
WINDOW_SIZE = 100
STRIDE = 50  # 50% overlap at 200 Hz (~0.5s windows)

ACTIVITIES = ["bend", "fall", "lie down", "run", "sitdown", "standup", "walk"]


def segment_recording(csi: np.ndarray, label: int, window_size: int = WINDOW_SIZE, stride: int = STRIDE):
    X, y = [], []
    T = csi.shape[0]
    if T < window_size:
        return X, y
    for start in range(0, T - window_size + 1, stride):
        X.append(csi[start : start + window_size])
        y.append(label)
    return X, y


def main():
    if not RAW_DIR.exists():
        raise FileNotFoundError(f"Dataset directory not found: {RAW_DIR}")

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    train_X, train_y = [], []
    u3_X, u3_y = [], []
    file_counts = {act: 0 for act in ACTIVITIES}

    pattern = re.compile(r"user_(\d+)_sample_(\d+)_(.+)_A\.csv$")

    for act in ACTIVITIES:
        act_dir = RAW_DIR / act
        files = sorted(glob.glob(str(act_dir / "user_*_A.csv")))
        label = 1 if act == "fall" else 0

        for fpath in files:
            fname = os.path.basename(fpath)
            m = pattern.match(fname)
            if not m:
                continue
            user_id = int(m.group(1))
            csi = np.loadtxt(fpath, delimiter=",", dtype=np.float32)
            if csi.ndim != 2 or csi.shape[1] != 52:
                raise ValueError(f"Unexpected shape {csi.shape} in {fpath}")

            win_X, win_y = segment_recording(csi, label)
            file_counts[act] += 1

            if user_id in (1, 2):
                train_X.extend(win_X)
                train_y.extend(win_y)
            else:
                u3_X.extend(win_X)
                u3_y.extend(win_y)

    train_X = np.asarray(train_X, dtype=np.float32)
    train_y = np.asarray(train_y, dtype=np.int64)
    u3_X = np.asarray(u3_X, dtype=np.float32)
    u3_y = np.asarray(u3_y, dtype=np.int64)

    # Split held-out user_3 deterministically 50/50 into val and test (stratified by label)
    rng = np.random.default_rng(42)
    val_idx, test_idx = [], []
    for cls in (0, 1):
        cls_indices = np.where(u3_y == cls)[0]
        rng.shuffle(cls_indices)
        mid = len(cls_indices) // 2
        val_idx.extend(cls_indices[:mid])
        test_idx.extend(cls_indices[mid:])

    val_X, val_y = u3_X[val_idx], u3_y[val_idx]
    test_X, test_y = u3_X[test_idx], u3_y[test_idx]

    # Z-score normalize using training split statistics only
    mean = train_X.mean(axis=(0, 1), keepdims=True)
    std = train_X.std(axis=(0, 1), keepdims=True) + 1e-8

    train_X = (train_X - mean) / std
    val_X = (val_X - mean) / std
    test_X = (test_X - mean) / std

    np.save(OUT_DIR / "X_train.npy", train_X)
    np.save(OUT_DIR / "y_train_encoded.npy", train_y)
    np.save(OUT_DIR / "X_val.npy", val_X)
    np.save(OUT_DIR / "y_val_encoded.npy", val_y)
    np.save(OUT_DIR / "X_test.npy", test_X)
    np.save(OUT_DIR / "y_test_encoded.npy", test_y)
    np.savez(OUT_DIR / "norm_stats.npz", mean=mean, std=std)

    print("Recordings processed per activity:", file_counts)
    print(f"Train: {train_X.shape} | Fall ratio: {train_y.mean():.3f}")
    print(f"Val:   {val_X.shape} | Fall ratio: {val_y.mean():.3f}")
    print(f"Test:  {test_X.shape} | Fall ratio: {test_y.mean():.3f}")
    print(f"Saved processed CSI-HAR dataset to {OUT_DIR.resolve()}")


if __name__ == "__main__":
    main()
