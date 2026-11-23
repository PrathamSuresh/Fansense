import numpy as np

from src.preprocessing.clean_csi import validate_recording
from src.preprocessing.decode_csi import decode_recording
from src.preprocessing.segment import segment_recording


def process_recordings(recordings):
    """Validate, decode, and return processed recording dictionaries."""
    processed = []
    validation = []

    for recording in recordings:
        result = validate_recording(recording)
        validation.append(result)
        if not result["valid"]:
            continue

        amplitude, _ = decode_recording(recording["data"])
        processed.append({
            "participant_id": str(recording["participant_id"]),
            "activity": str(recording["activity"]).lower(),
            "recording_id": str(recording["recording_id"]),
            "amplitude": amplitude,
        })

    return processed, validation


def segment_split(normalized_recordings, window_size=100, stride=50):
    """Segment windows after split assignment and attach recording metadata."""
    windows = []
    labels = []
    metadata = []

    for recording in normalized_recordings:
        recording_windows = segment_recording(
            recording["amplitude"], window_size, stride
        )
        for window in recording_windows:
            windows.append(window)
            labels.append(recording["activity"])
            metadata.append({
                "participant_id": recording["participant_id"],
                "recording_id": recording["recording_id"],
                "activity": recording["activity"],
            })

    if not windows:
        return (
            np.empty((0, window_size, 52), dtype=np.float32),
            np.empty((0,), dtype="<U32"),
            [],
        )

    return (
        np.asarray(windows, dtype=np.float32),
        np.asarray(labels),
        metadata,
    )
