"""Personalised (few-shot) FanSense experiment, used by notebook 29.

Leave-one-person-out. For a target person:
  test        = target's trials with the fan on (low, medium, high): 75 trials, 15 falls
  calibration = target's fan-off trials (25 trials, 5 falls), used only in "personal"
  train       = other 3 people's trials 1-4 (all fan settings) [+ calibration]
  validation  = other 3 people's trial 5 (checkpoint choice; no target data used)
Calibration and test come from different recording blocks (different fan setting),
so a model cannot score well by recognising a block. Windows: one per trial,
centred on its most active moment (src/data/fansense_peak_windows.py); training
windows are also taken 10 and 20 packets either side.

Each window has its own per-subcarrier mean removed, so the model sees how the
signal changes, not its absolute level. Every activity x fan block was recorded in
one go, so the absolute level could identify the block rather than the movement.

Conditions (data x starting weights):
  cross_scratch / cross_wifall       : other people only
  personal_scratch / personal_wifall : other people + target's fan-off calibration trials
"scratch" = random weights, Adam lr 1e-3; "wifall" = WiFall CNN-LSTM binary_run1, lr 1e-4.
Everything else as WiFall CNN-LSTM binary_run1. New file; no existing code changes.
"""

from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader, TensorDataset

from src.data.fansense_peak_windows import peak_windows
from src.models.cnn_lstm import CNNLSTM
from src.training.train_model import train_model

CONDITIONS = ("cross_scratch", "cross_wifall", "personal_scratch", "personal_wifall")
TRAIN_OFFSETS = (-20, -10, 0, 10, 20)


def _centre(X):
    return X - X.mean(axis=1, keepdims=True)


def split(recordings, target, condition):
    others = [r for r in recordings if r["participant_id"] != target]
    mine = [r for r in recordings if r["participant_id"] == target]
    calibration = [r for r in mine if r["fan_setting"] == "off"]
    train = [r for r in others if r["trial"] <= 4] + (calibration if condition.startswith("personal") else [])
    val = [r for r in others if r["trial"] == 5]
    test = [r for r in mine if r["fan_setting"] != "off"]
    return train, val, test


def run(recordings, target, condition, root, run_name="fansense_personal_run1", seed=42,
        retrain=False, device="cpu"):
    """Train (or load) one model; return test metadata DataFrame with fall probabilities."""
    root = Path(root)
    train, val, test = split(recordings, target, condition)
    Xtr, ytr, _ = peak_windows(train, offsets=TRAIN_OFFSETS)
    Xva, yva, _ = peak_windows(val)
    Xte, yte, mte = peak_windows(test)
    Xtr, Xva, Xte = _centre(Xtr), _centre(Xva), _centre(Xte)
    sd = Xtr.reshape(-1, Xtr.shape[-1]).std(0) + 1e-6          # scale fitted on training windows only
    Xtr, Xva, Xte = Xtr / sd, Xva / sd, Xte / sd

    tag = f"{run_name}_{condition}_{target}"
    ckpt = root / "checkpoints/CNN_LSTM" / f"best_model_{tag}.pth"
    torch.manual_seed(seed); np.random.seed(seed)
    model = CNNLSTM(in_channels=52, num_classes=2, dropout=0.3, use_diff=True, augment=True).to(device)
    if retrain or not ckpt.exists():
        lr = 1e-3
        if condition.endswith("wifall"):
            model.load_state_dict(torch.load(root / "checkpoints/CNN_LSTM/best_model_binary_run1.pth",
                                             map_location=device, weights_only=True))
            lr = 1e-4
        train_loader = DataLoader(TensorDataset(torch.tensor(Xtr), torch.tensor(ytr)), batch_size=32, shuffle=True)
        val_loader = DataLoader(TensorDataset(torch.tensor(Xva), torch.tensor(yva)), batch_size=32)
        counts = np.bincount(ytr, minlength=2)
        weights = torch.tensor(len(ytr) / (2 * counts), dtype=torch.float32)
        model, _ = train_model(model, train_loader, val_loader,
                               torch.optim.Adam(model.parameters(), lr=lr, weight_decay=1e-4), device,
                               checkpoint_path=ckpt,
                               history_path=root / "results/CNN_LSTM" / run_name / "histories" / f"{tag}.csv",
                               epochs=50, patience=10, class_weights=weights)
    model.load_state_dict(torch.load(ckpt, map_location=device, weights_only=True))
    model.eval()
    with torch.no_grad():
        p = torch.softmax(model(torch.tensor(Xte, device=device)), dim=1)[:, 1].cpu().numpy()
    out = pd.DataFrame(mte).assign(target=target, condition=condition, p_fall=p, pred=(p >= 0.5).astype(int))
    return out
