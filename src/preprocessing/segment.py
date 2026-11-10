
import numpy as np


def segment_recording(data, window_size, stride):
    """
    Divide a CSI recording into overlapping windows.

    Parameters:
        data: CSI amplitude matrix (packets, 52)
        window_size: Number of packets per window
        stride: Number of packets to move between windows

    Returns:
        Array of shape (number_of_windows, window_size, 52)
    """

    if data.ndim != 2:
        raise ValueError("Expected a 2D CSI matrix.")

    if window_size <= 0 or stride <= 0:
        raise ValueError("Window size and stride must be positive.")

    if len(data) < window_size:
        return np.empty(
            (0, window_size, data.shape[1]),
            dtype=np.float32
        )

    windows = []

    for start in range(0, len(data) - window_size + 1, stride):

        end = start + window_size

        window = data[start:end]

        windows.append(window)

    return np.asarray(windows, dtype=np.float32)
