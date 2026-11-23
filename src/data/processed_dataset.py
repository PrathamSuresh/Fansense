import numpy as np
import torch

from torch.utils.data import Dataset, DataLoader


class WiFallDataset(Dataset):

    def __init__(self, X_path, y_path):

        self.X = np.load(X_path)
        self.y = np.load(y_path)

        self.X = torch.tensor(
            self.X,
            dtype=torch.float32
        )

        self.y = torch.tensor(
            self.y,
            dtype=torch.long
        )

    def __len__(self):
        return len(self.X)

    def __getitem__(self, index):

        return self.X[index], self.y[index]


def create_dataloaders(data_dir, batch_size=32):

    from pathlib import Path

    data_dir = Path(data_dir)

    train_dataset = WiFallDataset(
        data_dir / "X_train.npy",
        data_dir / "y_train_encoded.npy"
    )

    val_dataset = WiFallDataset(
        data_dir / "X_val.npy",
        data_dir / "y_val_encoded.npy"
    )

    held_out_path = data_dir / "X_held_out_test.npy"
    held_out_label_path = data_dir / "y_held_out_test_encoded.npy"
    if not held_out_path.exists():
        held_out_path = data_dir / "X_test.npy"
    if not held_out_label_path.exists():
        held_out_label_path = data_dir / "y_test_encoded.npy"

    test_dataset = WiFallDataset(
        held_out_path,
        held_out_label_path
    )

    train_loader = DataLoader(
        train_dataset,
        batch_size=batch_size,
        shuffle=True
    )

    val_loader = DataLoader(
        val_dataset,
        batch_size=batch_size,
        shuffle=False
    )

    test_loader = DataLoader(
        test_dataset,
        batch_size=batch_size,
        shuffle=False
    )

    return train_loader, val_loader, test_loader