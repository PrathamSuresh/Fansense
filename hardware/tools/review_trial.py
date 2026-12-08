"""Record an operator's explicit activity review in the FanSense manifest."""

import argparse
import csv
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.data.load_fansense import read_manifest, trial_key, validate_trial


def review_trial(raw_root, converted_root, recording_id, status, note=""):
    if status not in {"approved", "rejected", "pending_review"}:
        raise ValueError("Unknown review status")
    raw_root = Path(raw_root)
    rows = read_manifest(raw_root)
    matches = [row for row in rows if row["recording_id"] == recording_id]
    if len(matches) != 1:
        raise ValueError(f"Expected one manifest entry for {recording_id}")
    row = matches[0]
    if status == "approved":
        validate_trial(row, raw_root, converted_root)
        if any(other is not row and other["review_status"] == "approved"
               and trial_key(other) == trial_key(row) for other in rows):
            raise ValueError("Another attempt is approved for this trial; reject it first")
    row["review_status"] = status
    if note:
        row["notes"] = (row["notes"] + " | Review: " + note).strip(" |")
    manifest = raw_root / "trial_manifest.csv"
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="",
                                         dir=raw_root, prefix=".review_", suffix=".tmp", delete=False) as stream:
            temporary = Path(stream.name)
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        os.replace(temporary, manifest)
    finally:
        if temporary and temporary.exists():
            temporary.unlink()
    return row


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "data/raw/FanSense")
    parser.add_argument("--converted-root", type=Path, default=ROOT / "data/processed/FanSense_packets")
    parser.add_argument("--recording-id", required=True)
    parser.add_argument("--status", choices=("approved", "rejected", "pending_review"), required=True)
    parser.add_argument("--note", default="")
    args = parser.parse_args()
    try:
        row = review_trial(args.root, args.converted_root, args.recording_id, args.status, args.note)
    except (ValueError, OSError, KeyError, TypeError, SyntaxError) as exc:
        parser.exit(1, f"Review not saved: {exc}\n")
    print(f'{row["recording_id"]}: {row["review_status"]}')
    print("Manifest updated. Native packets and capture-time JSON are unchanged.")


if __name__ == "__main__":
    main()
