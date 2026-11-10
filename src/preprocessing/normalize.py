import numpy as np


def fit_normalizer(training_data):
    """
    Calculate mean and standard deviation using training data only.

    Expected shape:
        (total_packets, 52)

    Returns:
        mean and standard deviation for each subcarrier.
    """

    mean = np.mean(training_data, axis=0)
    std = np.std(training_data, axis=0)

    # Prevent division by zero
    std[std == 0] = 1.0

    return mean, std


def apply_normalizer(data, mean, std):
    """
    Apply training-set normalization statistics to data.
    """

    normalized_data = (data - mean) / std

    return normalized_data.astype(np.float32)
