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


def save_normalizer(output_path, mean, std):
    """Save train-fitted normalization parameters."""
    np.savez(output_path, mean=np.asarray(mean, dtype=np.float32),
             std=np.asarray(std, dtype=np.float32))


def load_normalizer(input_path):
    """Load normalization parameters for validation or held-out test use."""
    with np.load(input_path) as stats:
        return (
            np.asarray(stats["mean"], dtype=np.float32),
            np.asarray(stats["std"], dtype=np.float32),
        )
