import numpy as np

from src.preprocessing.clean_csi import validate_recording
from src.preprocessing.decode_csi import decode_recording
from src.preprocessing.segment import segment_recording

CONTEXT_FIELDS = ("fan_setting", "session_id", "trial", "attempt", "binary_label",
                  "source_dataset", "started_utc", "notes", "csv_path", "summary_path",
                  "converted_csv")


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
            **{key: recording[key] for key in CONTEXT_FIELDS if key in recording},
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
        for index, window in enumerate(recording_windows):
            windows.append(window)
            labels.append(recording["activity"])
            metadata.append({
                **{key: recording[key] for key in CONTEXT_FIELDS if key in recording},
                **({"window_start_packet": index * stride,
                    "window_end_packet_exclusive": index * stride + window_size}
                   if recording.get("source_dataset") == "FanSense" else {}),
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
