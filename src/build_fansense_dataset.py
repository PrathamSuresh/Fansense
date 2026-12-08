"""Prepare reviewed FanSense recordings for evaluation or participant-split training.

Evaluation uses an explicitly supplied existing training normalizer, even for a
one-person pilot. Training fits statistics only to the training participants.
"""

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd

from src.data.load_fansense import load_fansense
from src.data.split_dataset import split_recordings
from src.preprocessing.normalize import apply_normalizer, fit_normalizer, load_normalizer
from src.preprocessing.pipeline import process_recordings, segment_split


def build_dataset(raw_root=None, converted_root=None, output_dir=None, *,
                  mode="evaluation", normalizer=None, window_size=100, stride=50,
                  random_seed=42, check_only=False):
    raw_root = Path(raw_root or ROOT / "data/raw/FanSense").resolve()
    converted_root = Path(converted_root or ROOT / "data/processed/FanSense_packets").resolve()
    if mode not in {"evaluation", "training"}:
        raise ValueError("Mode must be evaluation or training")
    if window_size != 100 or not 1 <= stride <= window_size:
        raise ValueError("Existing models require 100-packet windows; stride must be 1..100")
    recordings, report = load_fansense(raw_root, converted_root)
    selection = {"included_recordings": len(recordings), "manifest_entries": len(report),
                 "excluded_by_reason": dict(Counter(row["reason"] for row in report if not row["included"]))}
    print(json.dumps(selection, indent=2))
    if check_only:
        return {"selection": selection, "report": report}
    if not recordings:
        raise ValueError("No approved activity recordings. Collect and review real trials first; dry runs cannot be used.")
    processed, validation = process_recordings(recordings)
    if len(processed) != len(recordings):
        raise ValueError("An approved export failed CSI validation")
    if mode == "evaluation":
        if normalizer is None:
            raise ValueError("Evaluation requires --normalizer from the model's training dataset; never fit it on pilot/test data")
        normalizer = Path(normalizer).resolve()
        mean, std = load_normalizer(normalizer)
        splits = {"evaluation": processed}
        participant_split = {row["participant_id"]: "evaluation" for row in processed}
    else:
        if normalizer is not None:
            raise ValueError("Training mode fits its training-participant normalizer; omit --normalizer")
        splits, participant_split = split_recordings(processed, random_seed=random_seed)
        for name, split in splits.items():
            if {row["binary_label"] for row in split} != {0, 1}:
                raise ValueError(f"Training experiment needs fall and non-fall recordings in {name}")
        mean, std = fit_normalizer(np.concatenate([row["amplitude"] for row in splits["train"]]))
    if (mean.shape != (52,) or std.shape != (52,) or not np.isfinite(mean).all()
            or not np.isfinite(std).all() or np.any(std <= 0)):
        raise ValueError("Normalizer must contain 52 finite means and positive standard deviations")
    arrays, metadata = {}, {}
    for name, split in splits.items():
        normalized = [{**row, "amplitude": apply_normalizer(row["amplitude"], mean, std)} for row in split]
        X, activities, rows = segment_split(normalized, window_size, stride)
        if not len(X) or not np.isfinite(X).all():
            raise ValueError(f"Split {name} has no finite model windows")
        y = np.asarray([int(activity == "fall") for activity in activities], dtype=np.int64)
        arrays[name], metadata[name] = (X, y), rows
    output_dir = Path(output_dir or ROOT / "data/processed" / f"FanSense_{mode}").resolve()
    for source in (raw_root, converted_root, ROOT / "data/processed/WiFall"):
        if output_dir.is_relative_to(source) or source.is_relative_to(output_dir):
            raise ValueError("Output must be separate from native recordings, packet exports and the WiFall dataset")
    if output_dir.exists() and any(output_dir.iterdir()):
        raise ValueError("Output directory is not empty; use a new run directory to preserve existing data")
    output_dir.mkdir(parents=True, exist_ok=True)
    recording_rows = []
    for name, (X, y) in arrays.items():
        np.save(output_dir / f"X_{name}.npy", X)
        np.save(output_dir / f"y_{name}_encoded.npy", y)
        pd.DataFrame(metadata[name]).to_csv(output_dir / f"window_metadata_{name}.csv", index=False)
        counts = Counter(row["recording_id"] for row in metadata[name])
        for recording in splits[name]:
            recording_rows.append({key: value for key, value in recording.items() if key != "amplitude"} |
                                  {"split": name, "window_count": counts[recording["recording_id"]]})
        print(f"{name}: X={X.shape}, fall={int((y == 1).sum())}, not_fall={int((y == 0).sum())}")
    np.savez(output_dir / "normalization_stats.npz", mean=mean, std=std)
    pd.DataFrame(recording_rows).to_csv(output_dir / "recording_metadata.csv", index=False)
    pd.DataFrame(report, columns=("recording_id", "included", "reason")).to_csv(output_dir / "selection_report.csv", index=False)
    config = {"source_dataset": "FanSense", "mode": mode, **selection,
              "raw_root": str(raw_root), "converted_root": str(converted_root),
              "manifest_sha256": hashlib.sha256((raw_root / "trial_manifest.csv").read_bytes()).hexdigest(),
              "window_size": window_size, "stride": stride, "random_seed": random_seed,
              "participant_split": participant_split,
              "normalization_source": str(normalizer) if normalizer else "FanSense training participants only",
              "normalizer_source_sha256": hashlib.sha256(normalizer.read_bytes()).hexdigest() if normalizer else None,
              "label_map": {"not_fall": 0, "fall": 1},
              "label_scope": "Reviewed trial activity inherited by windows; not event-onset annotations",
              "sampling_note": "Packet-count windows; timestamps retained in source CSVs, not resampled",
              "compatibility": "Decoder/shape compatible; exact WiFall physical ordering and transfer accuracy unverified"}
    (output_dir / "dataset_config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    (output_dir / "label_map.json").write_text(json.dumps(config["label_map"], indent=2), encoding="utf-8")
    print(f"Saved to {output_dir}")
    return {"output_dir": output_dir, "arrays": arrays, "metadata": metadata,
            "selection": selection, "mean": mean, "std": std, "validation": validation}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "data/raw/FanSense")
    parser.add_argument("--converted-root", type=Path, default=ROOT / "data/processed/FanSense_packets")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--mode", choices=("evaluation", "training"), default="evaluation")
    parser.add_argument("--normalizer", type=Path)
    parser.add_argument("--stride", type=int, default=50)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--check-only", action="store_true", help="Validate selection without writing arrays or requiring participants/normalizer")
    args = parser.parse_args()
    try:
        build_dataset(args.root, args.converted_root, args.output, mode=args.mode,
                      normalizer=args.normalizer, stride=args.stride,
                      random_seed=args.seed, check_only=args.check_only)
    except (ValueError, OSError, KeyError, TypeError, SyntaxError) as exc:
        parser.exit(1, f"Dataset not built: {exc}\n")


if __name__ == "__main__":
    main()
