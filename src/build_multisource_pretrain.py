"""
Combine processed ESP_Fi_HAR and CSI_HAR splits into data/processed/Pretrain_MultiSource
for multi-chipset (ESP32 + Raspberry Pi 4 Nexmon) pretraining.
"""
import json
import shutil
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import numpy as np
import pandas as pd


def ensure_csihar_schema(csihar_dir: Path) -> None:
    """Ensure CSI_HAR also exposes X_held_out_test.npy / y_held_out_test_encoded.npy."""
    x_test = csihar_dir / "X_test.npy"
    y_test = csihar_dir / "y_test_encoded.npy"
    x_held = csihar_dir / "X_held_out_test.npy"
    y_held = csihar_dir / "y_held_out_test_encoded.npy"
    if x_test.exists() and not x_held.exists():
        shutil.copy2(x_test, x_held)
    if y_test.exists() and not y_held.exists():
        shutil.copy2(y_test, y_held)


def main():
    espfi_dir = PROJECT_ROOT / "data" / "processed" / "ESP_Fi_HAR"
    csihar_dir = PROJECT_ROOT / "data" / "processed" / "CSI_HAR"
    out_dir = PROJECT_ROOT / "data" / "processed" / "Pretrain_MultiSource"

    ensure_csihar_schema(csihar_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(42)

    for split in ("train", "val", "held_out_test"):
        x_esp = np.load(espfi_dir / f"X_{split}.npy")
        y_esp = np.load(espfi_dir / f"y_{split}_encoded.npy")

        x_csi = np.load(csihar_dir / f"X_{split}.npy")
        y_csi = np.load(csihar_dir / f"y_{split}_encoded.npy")

        X = np.concatenate([x_esp, x_csi], axis=0).astype(np.float32)
        y = np.concatenate([y_esp, y_csi], axis=0).astype(np.int64)
        sources = np.array(["ESP_Fi_HAR"] * len(y_esp) + ["CSI_HAR"] * len(y_csi))

        perm = rng.permutation(len(y))
        X, y, sources = X[perm], y[perm], sources[perm]

        np.save(out_dir / f"X_{split}.npy", X)
        np.save(out_dir / f"y_{split}_encoded.npy", y)
        pd.DataFrame({"source_dataset": sources, "encoded_label": y}).to_csv(
            out_dir / f"window_metadata_{split}.csv", index=False
        )

        print(
            f"{split:13s} | Total: {X.shape} (fall={y.mean():.3f}) | "
            f"ESP_Fi_HAR={len(y_esp)} + CSI_HAR={len(y_csi)}"
        )

    with open(out_dir / "label_map.json", "w", encoding="utf-8") as f:
        json.dump({"not_fall": 0, "fall": 1}, f, indent=2)

    print(f"Saved multi-source pretraining dataset to: {out_dir}")


if __name__ == "__main__":
    main()
