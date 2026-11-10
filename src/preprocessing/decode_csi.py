import ast
import numpy as np


def decode_csi_packet(csi_data):
    """
    Decode one raw CSI packet into amplitude and phase.

    Expected input:
        104 interleaved real and imaginary values.

    Returns:
        amplitude: Array of shape (52,)
        phase:     Array of shape (52,)
    """

    # Convert string representation into a Python list
    if isinstance(csi_data, str):
        csi_data = ast.literal_eval(csi_data)

    # Convert to a NumPy array
    values = np.asarray(csi_data, dtype=np.float32)

    # Validate the input
    if values.ndim != 1 or len(values) != 104:
        raise ValueError(
            f"Expected 104 CSI values, received shape {values.shape}"
        )

    # Separate real and imaginary components
    iq_pairs = values.reshape(52, 2)

    real = iq_pairs[:, 0]
    imaginary = iq_pairs[:, 1]

    # Calculate amplitude and phase
    amplitude = np.hypot(real, imaginary)
    phase = np.arctan2(imaginary, real)

    return amplitude, phase


def decode_recording(recording_df):
    """
    Decode every CSI packet in one recording.

    Returns:
        amplitude_matrix: (packets, 52)
        phase_matrix:     (packets, 52)
    """

    amplitudes = []
    phases = []

    for csi_data in recording_df["data"]:

        amplitude, phase = decode_csi_packet(csi_data)

        amplitudes.append(amplitude)
        phases.append(phase)

    return (
        np.asarray(amplitudes, dtype=np.float32),
        np.asarray(phases, dtype=np.float32)
    )