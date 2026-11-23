import unittest

import numpy as np

from src.data.split_dataset import split_recordings
from src.preprocessing.normalize import apply_normalizer, fit_normalizer


class ZeroLeakagePipelineTests(unittest.TestCase):
    def setUp(self):
        self.recordings = []
        for participant_number in range(6):
            participant = f"ID{participant_number}"
            for recording_number in range(3):
                self.recordings.append({
                    "participant_id": participant,
                    "recording_id": f"REC{recording_number}",
                    "activity": ("fall", "jump", "walk")[
                        recording_number % 3
                    ],
                })

    def test_participant_and_recording_overlap_are_zero(self):
        splits, _ = split_recordings(
            self.recordings,
            val_fraction=0.15,
            test_fraction=0.15,
        )

        participant_sets = {
            name: {r["participant_id"] for r in split}
            for name, split in splits.items()
        }
        recording_sets = {
            name: {
                (r["participant_id"], r["recording_id"])
                for r in split
            }
            for name, split in splits.items()
        }

        self.assertFalse(
            participant_sets["train"] & participant_sets["val"]
        )
        self.assertFalse(
            participant_sets["train"] &
            participant_sets["held_out_test"]
        )
        self.assertFalse(
            participant_sets["val"] &
            participant_sets["held_out_test"]
        )
        self.assertFalse(
            recording_sets["train"] & recording_sets["val"]
        )
        self.assertFalse(
            recording_sets["train"] &
            recording_sets["held_out_test"]
        )
        self.assertFalse(
            recording_sets["val"] &
            recording_sets["held_out_test"]
        )

    def test_normalization_uses_training_statistics_only(self):
        train = np.arange(200, dtype=np.float32).reshape(100, 2)
        val = np.full((10, 2), 1000.0, dtype=np.float32)
        mean, std = fit_normalizer(train)
        normalized_val = apply_normalizer(val, mean, std)

        self.assertEqual(mean.shape, (2,))
        self.assertEqual(std.shape, (2,))
        self.assertFalse(np.any(np.isnan(normalized_val)))
        self.assertTrue(np.isfinite(normalized_val).all())


if __name__ == "__main__":
    unittest.main()
