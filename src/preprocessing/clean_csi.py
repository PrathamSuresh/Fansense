
import ast
import numpy as np
import pandas as pd


def validate_packet(csi_data):
    """
    Validate one raw CSI packet.

    Expected:
        104 finite numerical values.

    Returns:
        True if valid, False otherwise.
    """

    try:
        if isinstance(csi_data, str):
            csi_data = ast.literal_eval(csi_data)

        values = np.asarray(csi_data, dtype=np.float32)

        if values.ndim != 1 or len(values) != 104:
            return False

        if not np.all(np.isfinite(values)):
            return False

        return True

    except (ValueError, TypeError, SyntaxError):
        return False


def validate_recording(recording):
    """Validate all packets in one recording."""

    df = recording["data"]

    total_packets = len(df)

    valid_packets = sum(
        validate_packet(packet)
        for packet in df["data"]
    )

    invalid_packets = total_packets - valid_packets

    return {
        "participant_id": recording["participant_id"],
        "activity": recording["activity"],
        "recording_id": recording["recording_id"],
        "total_packets": total_packets,
        "valid_packets": valid_packets,
        "invalid_packets": invalid_packets,
        "valid": total_packets > 0 and invalid_packets == 0
    }


def validate_dataset(recordings):
    """Validate all recordings and return a summary DataFrame."""

    results = [
        validate_recording(recording)
        for recording in recordings
    ]

    return pd.DataFrame(results)
