import json
import os
import re
import sys
from collections import Counter
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import numpy as np
import pandas as pd
import scipy.io as sio

from src.preprocessing.normalize import apply_normalizer, fit_normalizer
from src.preprocessing.segment import segment_recording

BINARY_LABEL_MAP = {"not_fall": 0, "fall": 1}
ACTIVITY_ID_TO_NAME = {
    1: "run",
    2: "fall",
    3: "walk",
    4: "turn",
    5: "jump",
    6: "squat",
    7: "arm_wave",
}
FILENAME_RE = re.compile(r"^(\d+)-(\d+)-(\d+)-(\d+)\.mat$")


def find_espfi_root(explicit_dir=None):
    if explicit_dir is not None:
        p = Path(explicit_dir)
        if p.exists():
            return p
        raise FileNotFoundError(f"ESP-Fi directory not found: {p}")

    candidates = [
        PROJECT_ROOT / "data" / "external_datasets" / "ESP_Fi_HAR",
        Path.home() / "Downloads" / "FANSENSE DLG" / "ESP-Fi-HAR-main",
    ]
    for c in candidates:
        if c.exists():
            return c

    for base in [PROJECT_ROOT.parent, Path.home() / "Downloads", Path.home() / "Desktop"]:
        if not base.exists():
            continue
        for dirpath, dirnames, _ in os.walk(base):
            if Path(dirpath).name == "ESP-Fi-HAR-main":
                return Path(dirpath)
            if dirpath.count(os.sep) - str(base).count(os.sep) >= 4:
                dirnames[:] = []

    raise FileNotFoundError("Could not locate ESP-Fi-HAR-main automatically; pass --dataset-dir.")


def load_espfi_recordings(espfi_root: Path, modal: str = "CSIamp"):
    recordings = []
    mat_files = sorted(espfi_root.rglob("*.mat"))

    for mat_path in mat_files:
        m = FILENAME_RE.match(mat_path.name)
        if m:
            scenario_id, participant_id, activity_id, trial_id = map(int, m.groups())
            activity_name = ACTIVITY_ID_TO_NAME.get(activity_id, f"act_{activity_id}")
        else:
            scenario_id = 0
            participant_id = 0
            activity_name = mat_path.parent.name.lower()
            trial_id = 0

        try:
            mat = sio.loadmat(str(mat_path))
        except Exception as exc:
            print(f"Skipping unreadable file {mat_path}: {exc}")
            continue

        if modal not in mat:
            keys = [k for k in mat.keys() if not k.startswith("__")]
            if not keys:
                continue
            arr = mat[keys[0]]
        else:
            arr = mat[modal]

        arr = np.asarray(arr, dtype=np.float32)
        if arr.ndim == 3 and arr.shape[0] == 1:
            arr = arr[0]
        if arr.shape == (52, 950):
            arr = arr.T
        if arr.ndim != 2 or arr.shape[1] != 52 or not np.all(np.isfinite(arr)):
            print(f"Skipping invalid array shape/values {arr.shape} in {mat_path}")
            continue

        rel_parts = mat_path.parts
        source_split = "train_amp" if "train_amp" in rel_parts else ("test_amp" if "test_amp" in rel_parts else "unknown")

        recordings.append({
            "participant_id": f"P{participant_id}",
            "scenario_id": f"S{scenario_id}",
            "trial_id": trial_id,
            "source_split": source_split,
            "recording_id": mat_path.stem,
            "activity": activity_name,
            "amplitude": arr,
        })

    return recordings


def split_by_participant(recordings, val_count=1, test_count=2, seed=42):
    participants = sorted({r["participant_id"] for r in recordings})
    if len(participants) < val_count + test_count + 1:
        raise ValueError(f"Not enough participants ({len(participants)}) for split.")

    rng = np.random.default_rng(seed)
    shuffled = list(participants)
    rng.shuffle(shuffled)

    test_pids = set(shuffled[:test_count])
    val_pids = set(shuffled[test_count:test_count + val_count])
    train_pids = set(shuffled[test_count + val_count:])

    splits = {
        "train": [r for r in recordings if r["participant_id"] in train_pids],
        "val": [r for r in recordings if r["participant_id"] in val_pids],
        "held_out_test": [r for r in recordings if r["participant_id"] in test_pids],
    }
    participant_split = {}
    for p in participants:
        if p in train_pids:
            participant_split[p] = "train"
        elif p in val_pids:
            participant_split[p] = "val"
        else:
            participant_split[p] = "held_out_test"

    return splits, participant_split


def segment_recordings_with_meta(recordings, window_size=100, stride=50):
    windows = []
    labels = []
    metadata = []

    for rec in recordings:
        win_arr = segment_recording(rec["amplitude"], window_size=window_size, stride=stride)
        bin_label = "fall" if rec["activity"] == "fall" else "not_fall"
        for w in win_arr:
            windows.append(w)
            labels.append(bin_label)
            metadata.append({
                "participant_id": rec["participant_id"],
                "recording_id": rec["recording_id"],
                "activity": rec["activity"],
                "scenario_id": rec["scenario_id"],
                "source_split": rec["source_split"],
            })

    if not windows:
        return np.empty((0, window_size, 52), dtype=np.float32), np.empty((0,), dtype="<U16"), []

    return np.asarray(windows, dtype=np.float32), np.asarray(labels), metadata


def build_espfi_dataset(
    dataset_dir=None,
    output_dir=None,
    window_size=100,
    stride=50,
    random_seed=42,
):
    if output_dir is None:
        output_dir = PROJECT_ROOT / "data" / "processed" / "ESP_Fi_HAR"
    output_dir = Path(output_dir)

    espfi_root = find_espfi_root(dataset_dir)
    recordings = load_espfi_recordings(espfi_root)
    if not recordings:
        raise ValueError(f"No valid ESP-Fi .mat recordings loaded from {espfi_root}")

    splits, participant_split = split_by_participant(recordings, val_count=1, test_count=2, seed=random_seed)

    for split_name, recs in splits.items():
        if not recs:
            raise ValueError(f"Split '{split_name}' has 0 recordings.")

    p_sets = {s: {r["participant_id"] for r in recs} for s, recs in splits.items()}
    assert not (p_sets["train"] & p_sets["val"])
    assert not (p_sets["train"] & p_sets["held_out_test"])
    assert not (p_sets["val"] & p_sets["held_out_test"])

    train_packets = np.concatenate([r["amplitude"] for r in splits["train"]], axis=0)
    mean, std = fit_normalizer(train_packets)

    output_dir.mkdir(parents=True, exist_ok=True)
    file_map = {
        "train": ("X_train.npy", "y_train_encoded.npy"),
        "val": ("X_val.npy", "y_val_encoded.npy"),
        "held_out_test": ("X_held_out_test.npy", "y_held_out_test_encoded.npy"),
    }

    split_arrays = {}
    split_meta = {}
    recording_rows = []
    class_rows = []

    for split_name in ("train", "val", "held_out_test"):
        norm_recs = [
            {**r, "amplitude": apply_normalizer(r["amplitude"], mean, std)}
            for r in splits[split_name]
        ]
        X, raw_bin_y, meta = segment_recordings_with_meta(norm_recs, window_size=window_size, stride=stride)
        y = np.asarray([BINARY_LABEL_MAP[lbl] for lbl in raw_bin_y], dtype=np.int64)
        if len(X) == 0:
            raise ValueError(f"Split '{split_name}' produced 0 windows.")

        split_arrays[split_name] = (X, y)
        split_meta[split_name] = meta

        x_file, y_file = file_map[split_name]
        np.save(output_dir / x_file, X)
        np.save(output_dir / y_file, y)
        pd.DataFrame(meta).to_csv(output_dir / f"window_metadata_{split_name}.csv", index=False)

        win_counts = Counter((m["participant_id"], m["recording_id"]) for m in meta)
        for r in splits[split_name]:
            recording_rows.append({
                "recording_id": r["recording_id"],
                "participant_id": r["participant_id"],
                "activity": r["activity"],
                "label": "fall" if r["activity"] == "fall" else "not_fall",
                "window_count": win_counts[(r["participant_id"], r["recording_id"])],
                "split": split_name,
            })

        y_counts = Counter(y.tolist())
        for enc_lbl, lbl_name in ((0, "not_fall"), (1, "fall")):
            class_rows.append({
                "split": split_name,
                "label": lbl_name,
                "encoded_label": enc_lbl,
                "window_count": y_counts.get(enc_lbl, 0),
            })

    participant_rows = []
    for pid in sorted({r["participant_id"] for r in recordings}):
        p_recs = [r for r in recordings if r["participant_id"] == pid]
        participant_rows.append({
            "participant_id": pid,
            "participant_split": participant_split[pid],
            "recording_count": len(p_recs),
            "labels": ",".join(sorted({r["activity"] for r in p_recs})),
        })

    np.savez(output_dir / "normalization_stats.npz", mean=mean, std=std)
    with open(output_dir / "label_map.json", "w", encoding="utf-8") as f:
        json.dump(BINARY_LABEL_MAP, f, indent=2)

    pd.DataFrame(recording_rows).to_csv(output_dir / "recording_metadata.csv", index=False)
    pd.DataFrame(participant_rows).to_csv(output_dir / "participant_metadata.csv", index=False)
    pd.DataFrame(class_rows).to_csv(output_dir / "class_distribution.csv", index=False)

    print("Zero participant overlap: verified")
    for split_name in ("train", "val", "held_out_test"):
        X, y = split_arrays[split_name]
        print(
            f"{split_name}: X={X.shape}, recordings={len(splits[split_name])}, "
            f"windows={len(y)}, fall={int((y == 1).sum())}, not_fall={int((y == 0).sum())}"
        )
    print(f"Saved processed ESP-Fi HAR data to: {output_dir}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Build processed ESP-Fi HAR dataset for binary fall detection.")
    parser.add_argument("--dataset-dir", type=str, default=None)
    parser.add_argument("--output-dir", type=str, default=None)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    build_espfi_dataset(
        dataset_dir=args.dataset_dir,
        output_dir=args.output_dir,
        random_seed=args.seed,
    )