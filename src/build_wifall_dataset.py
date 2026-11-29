import json
from collections import Counter
from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import numpy as np
import pandas as pd

from src.data.load_wifall import load_wifall
from src.data.split_dataset import SPLIT_NAMES, split_recordings
from src.preprocessing.normalize import apply_normalizer, fit_normalizer
from src.preprocessing.pipeline import process_recordings, segment_split


# FanSense is a binary task: fall vs not-fall.
# Fall is the positive class (1). Jump, sit, stand and walk all become not_fall (0).
FALL_ACTIVITY = "fall"
BINARY_LABEL_MAP = {"not_fall": 0, "fall": 1}


# Participant ID2 has 640 of the 928 WiFall recordings (everyone else has 32).
# id2_mode controls how much of ID2 goes into TRAINING (val/test never change):
#   "all"  - keep every ID2 recording (default, original behaviour)
#   "cap"  - keep a random 32: 16 fall + 4 of each other activity, like everyone else
#   "drop" - remove ID2 from training entirely
ID2_MODES = ("all", "cap", "drop")
ID2_PARTICIPANT = "ID2"
ID2_CAP_PER_ACTIVITY = {"fall": 16, "jump": 4, "sit": 4, "stand": 4, "walk": 4}


def limit_id2(train_recordings, id2_mode, random_seed=42):
    """Apply id2_mode to the training recordings only."""
    if id2_mode not in ID2_MODES:
        raise ValueError(f"id2_mode must be one of {ID2_MODES}, got {id2_mode!r}")
    if id2_mode == "all":
        return train_recordings

    others = [r for r in train_recordings
              if str(r["participant_id"]) != ID2_PARTICIPANT]
    if id2_mode == "drop":
        return others

    id2 = [r for r in train_recordings
           if str(r["participant_id"]) == ID2_PARTICIPANT]
    rng = np.random.default_rng(random_seed)
    kept = []
    for activity, n_keep in ID2_CAP_PER_ACTIVITY.items():
        pool = sorted(
            (r for r in id2 if str(r["activity"]).lower() == activity),
            key=lambda r: str(r["recording_id"]),
        )
        picks = rng.choice(len(pool), size=min(n_keep, len(pool)), replace=False)
        kept.extend(pool[i] for i in sorted(picks))
    return others + kept


def to_binary_label(activity):
    """Map an original WiFall activity name to 'fall' or 'not_fall'."""
    return "fall" if str(activity).lower() == FALL_ACTIVITY else "not_fall"


def build_dataset(
    dataset_dir=None,
    output_dir=None,
    window_size=100,
    stride=50,
    val_fraction=0.15,
    test_fraction=0.15,
    random_seed=42,
    id2_mode="all",
):
    project_root = Path(__file__).resolve().parents[1]
    if dataset_dir is None:
        dataset_dir = project_root / "data" / "external_datasets" / "WiFall"
    if output_dir is None:
        output_dir = project_root / "data" / "processed" / "WiFall"

    dataset_dir = Path(dataset_dir)
    output_dir = Path(output_dir)
    if not dataset_dir.exists():
        raise FileNotFoundError(
            f"Raw WiFall dataset not found: {dataset_dir}"
        )

    recordings = load_wifall(dataset_dir)
    if not recordings:
        raise ValueError("No WiFall recordings were loaded.")

    processed, validation = process_recordings(recordings)
    if not processed:
        raise ValueError("No valid WiFall recordings remain after validation.")

    splits, participant_split = split_recordings(
        processed,
        val_fraction=val_fraction,
        test_fraction=test_fraction,
        random_seed=random_seed,
    )
    # Only training changes; val and held_out_test keep the same people.
    splits["train"] = limit_id2(splits["train"], id2_mode, random_seed)
    print(f"id2_mode={id2_mode}: training recordings = {len(splits['train'])}")

    train_packets = np.concatenate(
        [recording["amplitude"] for recording in splits["train"]],
        axis=0,
    )
    mean, std = fit_normalizer(train_packets)

    normalized = {}
    split_arrays = {}
    split_metadata = {}
    label_maps = {}

    label_map = dict(BINARY_LABEL_MAP)

    for split_name in SPLIT_NAMES:
        normalized[split_name] = [
            {
                **recording,
                "amplitude": apply_normalizer(
                    recording["amplitude"], mean, std
                ),
            }
            for recording in splits[split_name]
        ]
        X, raw_y, metadata = segment_split(
            normalized[split_name],
            window_size=window_size,
            stride=stride,
        )
        y = np.asarray(
            [label_map[to_binary_label(label)] for label in raw_y],
            dtype=np.int64,
        )
        split_arrays[split_name] = (X, y)
        split_metadata[split_name] = metadata

        if len(X) == 0:
            raise ValueError(
                f"Split '{split_name}' produced no windows."
            )

    # Participant and recording overlap assertions also cover saved metadata.
    participant_sets = {
        name: {
            str(recording["participant_id"])
            for recording in splits[name]
        }
        for name in SPLIT_NAMES
    }
    assert not participant_sets["train"] & participant_sets["val"]
    assert not participant_sets["train"] & participant_sets["held_out_test"]
    assert not participant_sets["val"] & participant_sets["held_out_test"]

    recording_sets = {
        name: {
            (str(recording["participant_id"]), str(recording["recording_id"]))
            for recording in splits[name]
        }
        for name in SPLIT_NAMES
    }
    assert not recording_sets["train"] & recording_sets["val"]
    assert not recording_sets["train"] & recording_sets["held_out_test"]
    assert not recording_sets["val"] & recording_sets["held_out_test"]

    output_dir.mkdir(parents=True, exist_ok=True)

    file_names = {
        "train": ("X_train.npy", "y_train_encoded.npy"),
        "val": ("X_val.npy", "y_val_encoded.npy"),
        "held_out_test": (
            "X_held_out_test.npy",
            "y_held_out_test_encoded.npy",
        ),
    }
    for split_name in SPLIT_NAMES:
        X, y = split_arrays[split_name]
        X_name, y_name = file_names[split_name]
        np.save(output_dir / X_name, X)
        np.save(output_dir / y_name, y)
        # One row per window, in the same order as X/y. Keeps the original
        # activity and participant, for per-activity false-alarm analysis and
        # leave-one-person-out evaluation.
        pd.DataFrame(split_metadata[split_name]).to_csv(
            output_dir / f"window_metadata_{split_name}.csv", index=False
        )

    np.savez(output_dir / "normalization_stats.npz", mean=mean, std=std)
    with open(output_dir / "label_map.json", "w", encoding="utf-8") as handle:
        json.dump(label_map, handle, indent=2)

    recording_rows = []
    participant_rows = []
    class_rows = []

    window_counts = {
        split_name: Counter(
            (
                str(row["participant_id"]),
                str(row["recording_id"]),
            )
            for row in split_metadata[split_name]
        )
        for split_name in SPLIT_NAMES
    }

    for split_name in SPLIT_NAMES:
        for recording in splits[split_name]:
            key = (
                str(recording["participant_id"]),
                str(recording["recording_id"]),
            )
            recording_rows.append({
                "recording_id": recording["recording_id"],
                "participant_id": recording["participant_id"],
                "activity": recording["activity"],
                "label": to_binary_label(recording["activity"]),
                "window_count": window_counts[split_name][key],
                "split": split_name,
            })

        X, y = split_arrays[split_name]
        counts = Counter(y.tolist())
        for encoded_label, label in sorted(
            (index, label) for label, index in label_map.items()
        ):
            class_rows.append({
                "split": split_name,
                "label": label,
                "encoded_label": encoded_label,
                "window_count": counts.get(encoded_label, 0),
            })

    for participant in sorted({
        str(recording["participant_id"]) for recording in processed
    }):
        participant_recordings = [
            recording for recording in processed
            if str(recording["participant_id"]) == participant
        ]
        participant_rows.append({
            "participant_id": participant,
            "participant_split": participant_split[participant],
            "recording_count": len(participant_recordings),
            "labels": ",".join(sorted({
                str(recording["activity"])
                for recording in participant_recordings
            })),
        })

    pd.DataFrame(recording_rows).to_csv(
        output_dir / "recording_metadata.csv", index=False
    )
    pd.DataFrame(participant_rows).to_csv(
        output_dir / "participant_metadata.csv", index=False
    )
    pd.DataFrame(class_rows).to_csv(
        output_dir / "class_distribution.csv", index=False
    )

    print("Zero participant overlap: verified")
    print("Zero recording overlap: verified")
    for split_name in SPLIT_NAMES:
        X, y = split_arrays[split_name]
        print(
            f"{split_name}: X={X.shape}, "
            f"recordings={len(splits[split_name])}, "
            f"windows={len(y)}, "
            f"fall={int((y == 1).sum())}, not_fall={int((y == 0).sum())}"
        )
    print(f"Saved processed WiFall data to: {output_dir}")

    return {
        "output_dir": output_dir,
        "splits": splits,
        "arrays": split_arrays,
        "mean": mean,
        "std": std,
        "label_map": label_map,
        "validation": validation,
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Build the processed WiFall dataset.")
    parser.add_argument(
        "--id2-mode", choices=ID2_MODES, default="all",
        help="How much of participant ID2 to keep in training (default: all).",
    )
    args = parser.parse_args()

    # Non-default modes go to their own folder so the shared data is never overwritten.
    out = None
    if args.id2_mode != "all":
        out = PROJECT_ROOT / "data" / "processed" / f"WiFall_id2{args.id2_mode}"
    build_dataset(output_dir=out, id2_mode=args.id2_mode)
