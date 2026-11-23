from collections import Counter, defaultdict
import random


SPLIT_NAMES = ("train", "val", "held_out_test")


def _recording_key(recording):
    return (
        str(recording["participant_id"]),
        str(recording["recording_id"]),
    )


def split_recordings(recordings, val_fraction=0.15, test_fraction=0.15,
                     random_seed=42):
    """
    Split raw recordings by participant, never by window or individual recording.
    """
    if val_fraction < 0 or test_fraction < 0:
        raise ValueError("Split fractions must be non-negative.")
    if val_fraction + test_fraction >= 1:
        raise ValueError("val_fraction and test_fraction must sum to less than 1.")

    by_participant = defaultdict(list)
    for recording in recordings:
        by_participant[str(recording["participant_id"])].append(recording)

    participants = sorted(by_participant)
    if not participants:
        return {"train": [], "val": [], "held_out_test": []}, {}
    if len(participants) < 3:
        raise ValueError(
            "At least three participants are required for train, val, "
            "and held-out test splits."
        )

    # Deterministically group each participant by activity count, then allocate
    # across splits in a round-robin fashion. This also tends to preserve class
    # diversity while keeping every participant wholly in one split.
    participant_activity = {}
    for participant in participants:
        participant_activity[participant] = Counter(
            str(recording["activity"]).lower()
            for recording in by_participant[participant]
        )

    n_test = max(1, round(len(participants) * test_fraction))
    n_val = max(1, round(len(participants) * val_fraction))

    # Stable ordering: most common activity then participant ID.
    ordered = sorted(
        participants,
        key=lambda p: (
            tuple(sorted(participant_activity[p].items())),
            p,
        ),
    )
    random.Random(random_seed).shuffle(ordered)

    test_set = set(ordered[:n_test])
    val_set = set(ordered[n_test:n_test + n_val])

    splits = {"train": [], "val": [], "held_out_test": []}
    split_for_participant = {}
    for participant in participants:
        if participant in test_set:
            split_name = "held_out_test"
        elif participant in val_set:
            split_name = "val"
        else:
            split_name = "train"

        split_for_participant[participant] = split_name
        splits[split_name].extend(by_participant[participant])

    assert all(splits[name] for name in SPLIT_NAMES), (
        "Train, val, and held_out_test splits must all be non-empty."
    )

    participant_sets = {
        name: {
            str(recording["participant_id"])
            for recording in split_recordings
        }
        for name, split_recordings in splits.items()
    }
    assert not participant_sets["train"] & participant_sets["val"]
    assert not participant_sets["train"] & participant_sets["held_out_test"]
    assert not participant_sets["val"] & participant_sets["held_out_test"]

    recording_sets = {
        name: {
            _recording_key(recording)
            for recording in split_recordings
        }
        for name, split_recordings in splits.items()
    }
    assert not recording_sets["train"] & recording_sets["val"]
    assert not recording_sets["train"] & recording_sets["held_out_test"]
    assert not recording_sets["val"] & recording_sets["held_out_test"]

    all_keys = [
        key
        for split_recordings in splits.values()
        for key in (_recording_key(recording) for recording in split_recordings)
    ]
    assert len(all_keys) == len(set(all_keys)), "A recording was assigned twice."

    return splits, split_for_participant
