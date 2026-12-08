"""Synthetic protocol fixtures only; no participant data or accuracy claims."""

import csv
import io
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from hardware.tools.record_trials import FIRMWARE_HEADER, initialize, save_trial
from hardware.tools.review_trial import review_trial
from src.build_fansense_dataset import build_dataset
from src.data.load_fansense import load_fansense
from src.preprocessing.pipeline import process_recordings


class FanSenseDatasetTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.base = Path(self.temporary.name)
        self.raw = self.base / "raw"
        self.exports = self.base / "converted"
        self.manifest = initialize(self.raw)

    def tearDown(self):
        self.temporary.cleanup()

    def trial(self, participant="ID0", activity="sit", fan="off", session="pilot01", count=200, trial=1, scale=10):
        events = []
        for index in range(count):
            fields = dict.fromkeys(FIRMWARE_HEADER, "0")
            fields.update(type="CSI_DATA", id=str(index), local_timestamp=str(10000 + index * 10000),
                          len="128", data=str([scale + index % 4, -1] * 64))
            stream = io.StringIO()
            csv.writer(stream).writerow([fields[key] for key in FIRMWARE_HEADER])
            events.append((index / 100, "2026-12-08T00:00:00+00:00", stream.getvalue().strip(), FIRMWARE_HEADER))
        metadata = dict(participant_id=participant, activity=activity, fan_setting=fan,
                        session_id=session, trial=trial, binary_label=int(activity == "fall"),
                        started_utc="2026-12-08T00:00:00+00:00", requested_seconds=2,
                        notes="Simulated input for unit tests only")
        return save_trial(self.raw, self.manifest, events, metadata, 2, 80, converted_root=self.exports)

    def edit_manifest(self, recording_id, **updates):
        with self.manifest.open(newline="", encoding="utf-8") as stream:
            reader = csv.DictReader(stream)
            columns, rows = reader.fieldnames, list(reader)
        for row in rows:
            if row["recording_id"] == recording_id:
                row.update(updates)
        with self.manifest.open("w", newline="", encoding="utf-8") as stream:
            writer = csv.DictWriter(stream, fieldnames=columns)
            writer.writeheader()
            writer.writerows(rows)

    def approve(self, summary):
        return review_trial(self.raw, self.exports, summary["recording_id"], "approved")

    def test_selects_only_reviewed_activity_trials_and_keeps_fan_metadata(self):
        accepted = self.trial()
        self.approve(accepted)
        self.trial(activity="walk")  # Pending review.
        rejected = self.trial(activity="jump")
        review_trial(self.raw, self.exports, rejected["recording_id"], "rejected", "Wrong movement")
        dry_run = self.trial(activity="stand", session="dryrun01")
        self.edit_manifest(dry_run["recording_id"], review_status="approved")
        records, report = load_fansense(self.raw, self.exports)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["fan_setting"], "off")
        self.assertEqual(records[0]["source_dataset"], "FanSense")
        self.assertEqual(len(report), 4)
        self.assertEqual({r["reason"] for r in report},
                         {"approved", "review_pending_review", "review_rejected", "dry_run_or_equipment"})
        # Review status lives in manifest, not an overwritten acquisition snapshot.
        summary = json.loads((self.raw / accepted["summary_path"]).read_text())
        self.assertEqual(summary["review_status"], "pending_review")

    def test_cannot_approve_dry_runs_or_bad_captures(self):
        dry_run = self.trial(session="equipment_no_subject")
        low_rate = self.trial(activity="fall", count=1)
        for summary in (dry_run, low_rate):
            with self.assertRaises(ValueError):
                self.approve(summary)
        self.edit_manifest(low_rate["recording_id"], review_status="approved")
        with self.assertRaisesRegex(ValueError, "quality flags"):
            load_fansense(self.raw, self.exports)

    def test_conflicting_approved_attempts_are_never_double_counted(self):
        first = self.trial()
        second = self.trial()
        self.approve(first)
        with self.assertRaisesRegex(ValueError, "Another attempt"):
            self.approve(second)
        self.edit_manifest(second["recording_id"], review_status="approved")
        with self.assertRaisesRegex(ValueError, "Multiple approved attempts"):
            load_fansense(self.raw, self.exports)
        review_trial(self.raw, self.exports, first["recording_id"], "rejected")
        self.assertEqual(len(load_fansense(self.raw, self.exports)[0]), 1)

    def test_checks_actual_export_and_does_not_trust_success_flag(self):
        summary = self.trial()
        self.approve(summary)
        path = self.exports / summary["csv_path"]
        frame = pd.read_csv(path)
        frame.loc[0, "data"] = str([999] * 104)
        frame.to_csv(path, index=False)
        with self.assertRaisesRegex(ValueError, "do not match"):
            load_fansense(self.raw, self.exports)

    def test_same_trial_at_different_fan_settings_keeps_both_conditions(self):
        for fan in ("off", "high"):
            self.approve(self.trial(fan=fan))
        records, _ = load_fansense(self.raw, self.exports)
        self.assertEqual({r["fan_setting"] for r in records}, {"off", "high"})
        self.assertEqual(len(records), 2)

    def test_named_participant_round_trip(self):
        plan = self.raw / "collection_plan.json"
        contents = json.loads(plan.read_text())
        contents["participants"] = ["Prady", "Kowshik", "Pratham", "Vaseem"]
        plan.write_text(json.dumps(contents))
        initialize(self.raw)
        summary = self.trial(participant="Prady", activity="fall")
        self.approve(summary)
        records, _ = load_fansense(self.raw, self.exports)
        self.assertEqual(records[0]["participant_id"], "Prady")
        self.assertTrue(records[0]["csv_path"].startswith("Prady/fall/off/"))

    def test_missing_export_aborts_approved_selection(self):
        summary = self.trial()
        self.approve(summary)
        (self.exports / summary["csv_path"]).unlink()
        with self.assertRaisesRegex(ValueError, "Approved trial"):
            load_fansense(self.raw, self.exports)

    def test_summary_and_paths_must_match_manifest_identity(self):
        summary = self.trial()
        self.approve(summary)
        self.edit_manifest(summary["recording_id"], csv_path="../escape.csv")
        with self.assertRaisesRegex(ValueError, "paths"):
            load_fansense(self.raw, self.exports)
        self.edit_manifest(summary["recording_id"], csv_path=summary["csv_path"], binary_label="1")
        with self.assertRaisesRegex(ValueError, "binary label"):
            load_fansense(self.raw, self.exports)

    def test_exports_can_move_between_computers_and_unknown_maps_fail(self):
        summary = self.trial()
        self.approve(summary)
        path = self.raw / summary["summary_path"]
        payload = json.loads(path.read_text())
        payload["converted_csv"] = "Z:/another_computer/not_here.csv"
        path.write_text(json.dumps(payload))
        self.assertEqual(len(load_fansense(self.raw, self.exports)[0]), 1)
        mapping_path = (self.exports / summary["csv_path"]).with_suffix(".mapping.json")
        mapping_path.write_text(json.dumps({"mapping": "unknown", "subcarriers": 52}))
        with self.assertRaisesRegex(ValueError, "provenance"):
            load_fansense(self.raw, self.exports)

    def test_one_person_evaluation_uses_supplied_training_statistics(self):
        summary = self.trial(activity="fall", fan="high")
        self.approve(summary)
        normalizer = self.base / "training_stats.npz"
        mean, std = np.full(52, 100, dtype=np.float32), np.full(52, 2, dtype=np.float32)
        np.savez(normalizer, mean=mean, std=std)
        out = self.base / "evaluation"
        result = build_dataset(self.raw, self.exports, out, normalizer=normalizer)
        X, y = result["arrays"]["evaluation"]
        self.assertEqual(X.shape, (3, 100, 52))
        self.assertEqual(y.tolist(), [1, 1, 1])
        self.assertTrue((X < 0).all())
        np.testing.assert_array_equal(result["mean"], mean)
        metadata = pd.read_csv(out / "window_metadata_evaluation.csv")
        self.assertEqual(metadata["fan_setting"].tolist(), ["high"] * 3)
        self.assertEqual(metadata["window_start_packet"].tolist(), [0, 50, 100])
        self.assertTrue((metadata["session_id"] == "pilot01").all())
        self.assertTrue((metadata["participant_id"] == "ID0").all())
        config = json.loads((out / "dataset_config.json").read_text())
        self.assertEqual(config["mode"], "evaluation")
        with self.assertRaisesRegex(ValueError, "not empty"):
            build_dataset(self.raw, self.exports, out, normalizer=normalizer)

    def test_training_splits_people_and_fits_training_only(self):
        for index in range(4):
            for activity in ("sit", "fall"):
                self.approve(self.trial(participant=f"ID{index}", activity=activity,
                                        fan="low", scale=10 + index * 20))
        result = build_dataset(self.raw, self.exports, self.base / "training", mode="training")
        people = {name: {r["participant_id"] for r in rows} for name, rows in result["metadata"].items()}
        self.assertFalse(people["train"] & people["val"])
        self.assertFalse(people["train"] & people["held_out_test"])
        self.assertFalse(people["val"] & people["held_out_test"])
        for name, (X, y) in result["arrays"].items():
            self.assertEqual(X.shape[1:], (100, 52))
            self.assertEqual(set(y), {0, 1})
        records, _ = load_fansense(self.raw, self.exports)
        decoded, _ = process_recordings(records)
        training_packets = np.concatenate([r["amplitude"] for r in decoded if r["participant_id"] in people["train"]])
        np.testing.assert_allclose(result["mean"], training_packets.mean(axis=0))
        np.testing.assert_allclose(result["std"], training_packets.std(axis=0))

    def test_empty_manifest_check_does_not_invent_data_or_write_output(self):
        out = self.base / "not_created"
        result = build_dataset(self.raw, self.exports, out, check_only=True)
        self.assertEqual(result["selection"]["included_recordings"], 0)
        self.assertFalse(out.exists())
        with self.assertRaisesRegex(ValueError, "No approved"):
            build_dataset(self.raw, self.exports, out)
        self.assertFalse(out.exists())

    def test_missing_or_invalid_normalizer_does_not_fit_evaluation_data(self):
        self.approve(self.trial())
        with self.assertRaisesRegex(ValueError, "requires --normalizer"):
            build_dataset(self.raw, self.exports, self.base / "out")
        stats = self.base / "bad_stats.npz"
        np.savez(stats, mean=np.zeros(52), std=np.zeros(52))
        with self.assertRaisesRegex(ValueError, "positive standard"):
            build_dataset(self.raw, self.exports, self.base / "out", normalizer=stats)


if __name__ == "__main__":
    unittest.main()
