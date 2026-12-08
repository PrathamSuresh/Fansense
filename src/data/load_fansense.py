"""Load reviewed FanSense trials using the raw manifest as the selection authority.

Converted packets mirror participant/activity/fan paths. Absolute export paths in
capture summaries are deliberately ignored so a dataset can move between PCs.
"""

import ast
import csv
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

from hardware.tools.convert_lltf import MAPPING, convert_packet


ACTIVITIES = {"fall", "jump", "sit", "stand", "walk"}
FANS = {"off", "low", "medium", "high"}
IDENTITY_FIELDS = ("recording_id", "participant_id", "activity", "fan_setting",
                   "session_id", "trial", "attempt", "binary_label")
REQUIRED_FIELDS = {*IDENTITY_FIELDS, "review_status", "quality_flags", "csv_path",
                   "summary_path", "packet_count", "notes"}


def contained_path(root, relative):
    root = Path(root).resolve()
    relative = Path(relative)
    if not relative.parts or relative.is_absolute() or ".." in relative.parts:
        raise ValueError(f"Expected a path relative to the dataset: {relative}")
    path = (root / relative).resolve()
    if not path.is_relative_to(root):
        raise ValueError(f"Path leaves the dataset: {relative}")
    return path


def read_manifest(raw_root):
    with (Path(raw_root) / "trial_manifest.csv").open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if not REQUIRED_FIELDS.issubset(reader.fieldnames or ()):
            raise ValueError("FanSense manifest is missing required recorder/review columns")
        rows = list(reader)
    ids = [row["recording_id"] for row in rows]
    if any(not value for value in ids) or len(set(ids)) != len(ids):
        raise ValueError("Manifest recording IDs must be nonempty and unique")
    return rows


def non_activity_reason(row, raw_root):
    if "logs" in {part.lower() for part in Path(raw_root).resolve().parts}:
        return "equipment_log_directory"
    session = row.get("session_id", "").lower()
    notes = row.get("notes", "").lower()
    if re.search(r"dry[ _-]?run|equipment|no[ _-]?subject|fixture", session):
        return "dry_run_or_equipment"
    if any(text in notes for text in ("dry run", "dry-run", "exclude from training",
                                      "equipment", "protocol fixture", "no participant")):
        return "dry_run_or_equipment"
    return None


def trial_key(row):
    return tuple(str(row[key]) for key in
                 ("participant_id", "activity", "fan_setting", "session_id", "trial"))


def validate_trial(row, raw_root, converted_root):
    """Verify capture evidence and actual native/export correspondence before use."""
    reason = non_activity_reason(row, raw_root)
    if reason:
        raise ValueError(reason)
    if row["activity"] not in ACTIVITIES or row["fan_setting"] not in FANS:
        raise ValueError("Unknown activity or fan setting")
    if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}", row["participant_id"]):
        raise ValueError("Invalid participant ID")
    if int(row["binary_label"]) != int(row["activity"] == "fall"):
        raise ValueError("Activity and binary label disagree")
    if int(row["trial"]) < 1 or int(row["attempt"]) < 1:
        raise ValueError("Trial and attempt numbers must be positive")
    expected = Path(row["participant_id"]) / row["activity"] / row["fan_setting"]
    relative = Path(row["csv_path"])
    summary_relative = Path(row["summary_path"])
    if (relative.parent != expected or relative.name != row["recording_id"] + ".csv"
            or summary_relative != relative.with_suffix(".json")):
        raise ValueError("Recording identity does not match participant/activity/fan paths")
    native_path = contained_path(raw_root, relative)
    summary_path = contained_path(raw_root, summary_relative)
    export_path = contained_path(converted_root, relative)
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    for key in IDENTITY_FIELDS:
        if str(summary.get(key)) != row[key]:
            raise ValueError(f"Manifest and capture summary disagree on {key}")
    if non_activity_reason({**row, "notes": summary.get("notes", "")}, raw_root):
        raise ValueError("Capture summary identifies a dry run or equipment check")
    purpose = summary.get("purpose", "activity")
    if purpose != "activity":
        raise ValueError("Capture purpose is not a labelled activity")
    if row["quality_flags"].strip() or summary.get("quality_flags") != []:
        raise ValueError("Capture quality flags must be clear in manifest and summary")
    if summary.get("shape_compatible_export_created") is not True:
        raise ValueError("Capture has no successful 52-subcarrier export")
    mapping = json.loads(export_path.with_suffix(".mapping.json").read_text(encoding="utf-8"))
    if mapping.get("mapping") != MAPPING or mapping.get("subcarriers") != 52:
        raise ValueError("Unknown subcarrier conversion provenance")
    native = pd.read_csv(native_path, dtype=str, keep_default_na=False)
    exported = pd.read_csv(export_path, dtype=str, keep_default_na=False)
    count = len(native)
    if count < 100 or count != len(exported) or count != int(row["packet_count"]) or count != summary["packet_count"]:
        raise ValueError("Packet counts disagree or recording has fewer than 100 packets")
    for original, converted in zip(native.to_dict("records"), exported.to_dict("records")):
        expected_packet = convert_packet(original)
        values = np.asarray(ast.literal_eval(converted["data"]), dtype=np.float32)
        if (int(converted["len"]) != 104 or values.shape != (104,)
                or not np.isfinite(values).all()
                or not np.array_equal(values, json.loads(expected_packet["data"]))
                or any(converted.get(key) != original.get(key) for key in ("id", "local_timestamp"))):
            raise ValueError("Converted packets do not match the native recording and mapping")
    return {key: row[key] for key in IDENTITY_FIELDS} | {
        "trial": int(row["trial"]), "attempt": int(row["attempt"]),
        "binary_label": int(row["binary_label"]), "source_dataset": "FanSense",
        "started_utc": summary.get("started_utc", ""), "notes": row["notes"],
        "csv_path": relative.as_posix(), "summary_path": summary_relative.as_posix(),
        "converted_csv": str(export_path), "data": exported,
    }


def load_fansense(raw_root, converted_root):
    """Return (recordings, selection report); invalid approved entries abort loading.

    Only manifest review_status=approved selects a trial. JSON review_status is
    the immutable capture-time snapshot and is not the later review authority.
    Two approved attempts for one logical trial are an error, never double data.
    """
    recordings, report, selected = [], [], set()
    for row in read_manifest(raw_root):
        reason = non_activity_reason(row, raw_root)
        if not reason and row["review_status"] != "approved":
            reason = "review_" + (row["review_status"] or "missing")
        if reason:
            report.append({"recording_id": row["recording_id"], "included": False, "reason": reason})
            continue
        try:
            recording = validate_trial(row, raw_root, converted_root)
            key = trial_key(row)
            if key in selected:
                raise ValueError("Multiple approved attempts for the same trial; reject the superseded attempt")
            selected.add(key)
            recordings.append(recording)
        except (ValueError, OSError, KeyError, TypeError, SyntaxError) as exc:
            raise ValueError(f'Approved trial {row["recording_id"]} is invalid: {exc}') from exc
        report.append({"recording_id": row["recording_id"], "included": True, "reason": "approved"})
    return recordings, report
