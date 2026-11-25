# FanSense pipeline guide: how everything connects

This is the one document to read before you build, train or test a model in this repo. It walks the full path, from raw WiFall CSI files to a trained model and its final test numbers. For each step it gives the exact function to call, what goes in and what comes out.

> **Golden rule:** every model goes through the **same data, same splits, same training loop and same evaluation**. That's what makes the CNN vs LSTM vs CNN-LSTM comparison fair. You only ever write **a model file** and **a notebook**; everything else is shared.

---

## 1. The big picture

```mermaid
flowchart TD
    A["Raw WiFall CSI<br/>data/external_datasets/WiFall/ID0 … ID9"] -->|"python src/build_wifall_dataset.py"| B
    subgraph B["Preprocessing (src/preprocessing/ + src/data/load_wifall.py)"]
        B1["load raw recordings"] --> B2["decode CSI → amplitudes"] --> B3["clean: bad packets, missing values"] --> B4["segment into fixed windows"] --> B5["normalise (stats from TRAIN only)"]
    end
    B --> C["Processed arrays<br/>data/processed/WiFall/*.npy<br/>split by PARTICIPANT 6/2/2"]
    C -->|"create_dataloaders()"| D["train_loader · val_loader · test_loader<br/>x: (32, 100, 52) · y: (32,)"]
    D --> E["YOUR MODEL<br/>src/models/*.py<br/>(batch, 100, 52) → (batch, 5) logits"]
    E -->|"train_model()"| F["best checkpoint .pth<br/>+ training_history.csv"]
    F -->|"evaluate_model() — ONCE, on test"| G["metrics.csv · classification_report.csv<br/>confusion_matrix.png · predictions.csv"]
    G --> H["benchmark.py<br/>compares all models"]
```

| Stage | Code | Input | Output |
|---|---|---|---|
| 1. Build dataset | `src/build_wifall_dataset.py` (uses `src/data/load_wifall.py` + `src/preprocessing/*`) | raw ID0–ID9 folders | `.npy` arrays + metadata in `data/processed/WiFall/` |
| 2. Load batches | `src/data/processed_dataset.py` → `create_dataloaders()` | processed folder | 3 PyTorch DataLoaders |
| 3. Model | `src/models/cnn.py`, `lstm.py`, `cnn_lstm.py` | `(batch, 100, 52)` | `(batch, 5)` raw logits |
| 4. Train | `src/training/train_model.py` → `train_model()` | model + loaders + optimizer | best checkpoint + history CSV |
| 5. Test | `src/evaluation/evaluate_model.py` → `evaluate_model()` | model + test loader + checkpoint | metrics files |
| 6. Compare | `src/evaluation/benchmark.py` | all models' results | side-by-side comparison |

### Folder map
```
fansense/
├── data/                          ← NOT in git (too big). Each person builds it locally.
│   ├── external_datasets/WiFall/  ← raw ID0 … ID9 go here
│   └── processed/WiFall/          ← build script writes the .npy files here
├── src/
│   ├── build_wifall_dataset.py    ← stage 1 entry point
│   ├── data/
│   │   ├── load_wifall.py         ← reads raw recordings
│   │   └── processed_dataset.py   ← WiFallDataset + create_dataloaders()
│   ├── preprocessing/             ← decode_csi · clean_csi · segment · normalize · pipeline
│   ├── models/                    ← cnn.py · lstm.py · cnn_lstm.py
│   ├── training/train_model.py    ← shared training loop
│   └── evaluation/                ← evaluate_model.py · benchmark.py
├── notebooks/                     ← 01–06 pipeline demos · 07 CNN · 08 LSTM · 09 CNN-LSTM
├── checkpoints/<MODEL>/           ← best_model_<run>.pth   (in git, small)
├── results/<MODEL>/<run>/         ← training_history.csv + test outputs (in git)
├── docs/                          ← this guide, progress reports
└── tests/                         ← unit tests
```

---

## 2. Stage 1: raw data → processed dataset

**You run this once per machine.** You don't call the preprocessing functions yourself for training; the build script chains them.

1. Get the raw data: on Drive, `Fansense data hub → 02_External_Datasets → WiFall`, folders **ID0 … ID9** (one per participant).
2. Put them so that the path is exactly:
   ```
   data/external_datasets/WiFall/ID0
   …
   data/external_datasets/WiFall/ID9
   ```
   If unzipping adds an extra folder in between, move the ID folders up.
3. From the repo root, with the venv active:
   ```
   git pull origin main
   python src/build_wifall_dataset.py
   ```
4. **Check the printout.** It must say:
   ```
   Found 10 participants.
   Zero participant overlap: verified
   Zero recording overlap: verified
   train: X=(2866, 100, 52), recordings=800, windows=2866
   val: X=(230, 100, 52), recordings=64, windows=230
   held_out_test: X=(231, 100, 52), recordings=64, windows=231
   ```

### What the build does, in order
| Step | File | What happens |
|---|---|---|
| Load | `src/data/load_wifall.py` | reads each participant's raw recordings |
| Decode | `src/preprocessing/decode_csi.py` | raw CSI → amplitude per subcarrier |
| Clean | `src/preprocessing/clean_csi.py` | drops bad packets, fixes missing values |
| Segment | `src/preprocessing/segment.py` | cuts each recording into fixed windows of **100 time steps × 52 subcarriers** |
| Split | build script | **by participant, 6 / 2 / 2**: no person (and so no recording) appears in more than one split |
| Normalise | `src/preprocessing/normalize.py` | mean/std computed **on training recordings only**, applied to all splits, saved to `normalization_stats.npz` |
| Chain | `src/preprocessing/pipeline.py` | runs the steps above in order |

### What it writes to `data/processed/WiFall/`
| File | Contents |
|---|---|
| `X_train.npy`, `X_val.npy`, `X_held_out_test.npy` | float32 windows, shape `(N, 100, 52)` |
| `y_train_encoded.npy`, `y_val_encoded.npy`, `y_held_out_test_encoded.npy` | integer labels `(N,)` |
| `label_map.json` | label name ↔ integer |
| `normalization_stats.npz` | training mean/std (needed again for any new data) |
| `recording_metadata.csv`, `participant_metadata.csv`, `class_distribution.csv` | which recording/person each window came from, class counts |

### Labels
| Label | Activity |
|---|---|
| 0 | **Fall** (the class that matters most) |
| 1 | Jump |
| 2 | Sit |
| 3 | Stand |
| 4 | Walk |

Falls are about **50% of windows** in every split, so the classes are imbalanced. Handle this with class weights (section 5).

> ⚠️ **Old data warning.** An older export splits by *recording* instead of person (2334 / 493 / 500 windows, files named `X_test.npy`). All 10 people appear in train and test there, so scores are inflated. **Never report results from it.** If your counts aren't 2866 / 230 / 231, rebuild.

---

## 3. Stage 2: DataLoaders

```python
from src.data.processed_dataset import create_dataloaders

train_loader, val_loader, test_loader = create_dataloaders(data_dir=DATA_DIR, batch_size=32)
x, y = next(iter(train_loader))
# x: torch.float32, shape (32, 100, 52)   → (batch, time, subcarriers)
# y: torch.long,    shape (32,)           → labels 0–4
```
- `data_dir` is the folder holding the `.npy` files (`ROOT / "data/processed/WiFall"`).
- The test loader reads `X_held_out_test.npy` / `y_held_out_test_encoded.npy`, falling back to `X_test.npy` / `y_test_encoded.npy` if those don't exist.
- **Keep `batch_size=32`** and don't change the splits, normalisation or seed. All of these affect comparability between models.

---

## 4. Stage 3: the model (the only part you write)

### The model contract
Every model file must follow this, so the shared training and evaluation code works with it unchanged:

```python
import torch
import torch.nn as nn

class MyModel(nn.Module):
    def __init__(self, in_channels: int = 52, num_classes: int = 5, dropout: float = 0.3, **kwargs):
        super().__init__()
        # layers here; every hyperparameter is an __init__ argument
        self._init_weights()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x arrives EXACTLY as the DataLoader gives it: (batch, 100, 52)
        # any permute/reshape happens HERE, never in shared code
        ...
        return logits          # (batch, 5), raw scores, NO softmax
```
Rules:
1. **Input:** `(batch, time, subcarriers)`. `Conv1d` wants `(batch, channels, time)`, so use `x.permute(0, 2, 1)` inside `forward`. An LSTM with `batch_first=True` takes `(batch, time, features)` as is.
2. **Output:** `(batch, 5)` raw logits. No softmax; `CrossEntropyLoss` applies it.
3. **Hyperparameters are `__init__` arguments**, so you can tune them from the notebook.
4. **Architecture only:** no training loop, no file paths, no Drive/Colab code.
5. Check it before training: `python -m src.models.<file>` should print `(32, 5)`.

### Models that exist now
| File | Class (aliases) | Idea | Options |
|---|---|---|---|
| `cnn.py` | `WiFiCNN` (`CNNModel`) | Conv1d blocks over time → global avg pool → MLP | `channels`, `kernel_sizes`, `hidden_dim`, `dropout`, `input_norm`, `use_diff`, `augment` |
| `lstm.py` | see file | LSTM over time | (owned by the LSTM teammate) |
| `cnn_lstm.py` | `CNNLSTM` (`CNNLSTMModel`, `WiFiCNNLSTM`) | 2 Conv1d blocks (100 → 25 steps) → bidirectional LSTM → mean over time → linear | `conv_channels`, `kernel_sizes`, `lstm_hidden`, `lstm_layers`, `bidirectional`, `dropout`, `use_diff`, `augment` |

### Shared options that helped (copy them into new models)
- **`use_diff`** concatenates frame-to-frame differences (`torch.diff` over time) as extra channels, so the first layer gets `2 × 52` inputs. A person's static signal level cancels out, leaving the motion.
- **`augment`** adds random per-subcarrier gain (±10%), small Gaussian noise and a random time shift (±10 steps). It's **training mode only** (`if self.augment and self.training`), so validation and test are never augmented.

### Weight initialisation used
| Layer | Init |
|---|---|
| Conv1d (→ ReLU) | Kaiming normal (`fan_out`, relu), zero bias |
| BatchNorm | weight 1, bias 0 |
| Hidden Linear (→ ReLU) | Kaiming uniform, zero bias |
| LSTM input weights | Xavier uniform |
| LSTM recurrent weights | orthogonal |
| LSTM biases | zero, **forget-gate bias = 1** |
| Final Linear | Xavier uniform, zero bias (no class favoured at start) |

---

## 5. Stage 4: training

```python
train_model(model, train_loader, val_loader, optimizer, device,
            checkpoint_path, history_path,
            epochs=50, patience=7, class_weights=None)
→ returns (model, history)
```
What it does:
- Loss is `CrossEntropyLoss(weight=class_weights)`.
- Each epoch it trains, then validates. It prints and records `train_loss`, `train_accuracy`, `val_loss`, `val_accuracy`, `val_macro_f1` and `val_fall_recall`.
- It saves the **history CSV after every epoch** to `history_path`.
- It saves the **best checkpoint (lowest val loss)** to `checkpoint_path` as a `state_dict`.
- **Early stopping:** it stops after `patience` epochs without val-loss improvement.
- At the end it **reloads the best weights** into `model` and returns `(model, history)`. Note that it returns a tuple, not just `history`.
- It creates the parent folders for both paths itself.

### Class weights (always pass them)
```python
y_train = np.load(DATA_DIR / "y_train_encoded.npy")
counts = np.bincount(y_train, minlength=5)
class_weights = torch.tensor(len(y_train) / (5 * counts), dtype=torch.float32)
```

### Optimiser and settings used so far
`torch.optim.Adam(model.parameters(), lr=1e-3, weight_decay=1e-4)`, `epochs=50`, `patience=10`. Seed 42.

### How to pick your final run
- Judge on **validation macro-F1 and fall recall**, not accuracy and not test numbers.
- Give every run its own `RUN_NAME` so nothing is overwritten.
- The validation set is only 2 people, so numbers jump between epochs. Don't over-tune to small differences.

---

## 6. Stage 5: evaluation (test set, once)

```python
evaluate_model(model, test_loader, device, checkpoint_path, output_dir)
→ returns {"accuracy", "precision_macro", "recall_macro", "macro_f1", "fall_recall"}
```
- It loads the checkpoint itself (`weights_only=True`). `model` just has to be **built with the same settings** as that run.
- It writes these to `output_dir`: `metrics.csv`, `classification_report.csv`, `confusion_matrix.png` and `predictions.csv`.
- **Run it once, on your final model only.** Looking at test results and then changing the model makes the result meaningless.

---

## 7. Stage 6: benchmark
`src/evaluation/benchmark.py` compares all models side by side: accuracy, precision, recall, macro-F1, per-class scores, confusion matrices, fall recall and parameter count. It reads from `checkpoints/<MODEL>/` and `results/<MODEL>/`, so keep to those folder names (`CNN`, `LSTM`, `CNN_LSTM`).

---

## 8. Full notebook template (copy this to start any model)

Change only the three lines marked `# ←`.

**Cell 1: paths, seed, device**
```python
import sys, os, random, numpy as np, torch
from pathlib import Path

ROOT = Path.cwd()
while not (ROOT / "src").exists():
    ROOT = ROOT.parent
os.chdir(ROOT); sys.path.insert(0, str(ROOT))

MODEL_NAME = "CNN_LSTM"                                  # ← CNN / LSTM / CNN_LSTM
DATA_DIR = ROOT / "data/processed/WiFall"
CKPT_DIR = ROOT / "checkpoints" / MODEL_NAME
RES_DIR  = ROOT / "results" / MODEL_NAME
print("data ok:", (DATA_DIR / "X_train.npy").exists())

SEED = 42
random.seed(SEED); np.random.seed(SEED); torch.manual_seed(SEED)
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print("Device:", device)
```

**Cell 2: data, class weights, model**
```python
%load_ext autoreload
%autoreload 2
from src.data.processed_dataset import create_dataloaders
from src.training.train_model import train_model
from src.models.cnn_lstm import CNNLSTM as Model         # ← your model class

train_loader, val_loader, test_loader = create_dataloaders(data_dir=DATA_DIR, batch_size=32)
x, y = next(iter(train_loader))
print("windows:", len(train_loader.dataset), len(val_loader.dataset), len(test_loader.dataset))  # 2866 230 231

y_train = np.load(DATA_DIR / "y_train_encoded.npy")
counts = np.bincount(y_train, minlength=5)
class_weights = torch.tensor(len(y_train) / (5 * counts), dtype=torch.float32)

model = Model(in_channels=x.shape[-1], num_classes=5, dropout=0.3,
              use_diff=True, augment=True).to(device)    # ← your settings
print("out:", model(x.to(device)).shape, "params:", sum(p.numel() for p in model.parameters()))
```

**Cell 3: train**
```python
RUN_NAME = "run1_baseline"                               # new name for every run
optimizer = torch.optim.Adam(model.parameters(), lr=1e-3, weight_decay=1e-4)
model, history = train_model(model, train_loader, val_loader, optimizer, device,
                             checkpoint_path=CKPT_DIR / f"best_model_{RUN_NAME}.pth",
                             history_path=RES_DIR / RUN_NAME / "training_history.csv",
                             epochs=50, patience=10, class_weights=class_weights)
```

**Cell 4: plot**
```python
import pandas as pd, matplotlib.pyplot as plt
h = pd.DataFrame(history)
fig, ax = plt.subplots(1, 2, figsize=(12, 4))
ax[0].plot(h.epoch, h.train_loss, label="train"); ax[0].plot(h.epoch, h.val_loss, label="val"); ax[0].legend(); ax[0].set_title("Loss")
ax[1].plot(h.epoch, h.val_macro_f1, label="val F1"); ax[1].plot(h.epoch, h.val_fall_recall, label="fall recall"); ax[1].legend(); ax[1].set_title("Val metrics")
plt.show()
b = h.loc[h.val_loss.idxmin()]
print(f"Best epoch {int(b.epoch)} | val F1 {b.val_macro_f1:.3f} | fall recall {b.val_fall_recall:.3f}")
```

**Cell 5: diagnostic on validation (what is it getting wrong?)**
```python
from sklearn.metrics import confusion_matrix, classification_report
model.eval(); P, T = [], []
with torch.no_grad():
    for X, yb in val_loader:
        P += model(X.to(device)).argmax(1).cpu().tolist(); T += yb.tolist()
print("val pred counts:", np.bincount(P, minlength=5))
print(confusion_matrix(T, P, labels=range(5)))
print(classification_report(T, P, labels=range(5),
      target_names=["Fall", "Jump", "Sit", "Stand", "Walk"], zero_division=0))
```

**Cell 6: final test, run ONCE (not with Run All)**
```python
from src.evaluation.evaluate_model import evaluate_model
BEST_RUN = "run1_baseline"                               # your chosen run
# `model` must be built with that run's settings (re-run Cell 2 with them if needed)
metrics = evaluate_model(model, test_loader, device,
                         checkpoint_path=CKPT_DIR / f"best_model_{BEST_RUN}.pth",
                         output_dir=RES_DIR / BEST_RUN)
```

> **Coming back the next day?** Select the kernel, then run Cells 1 and 2 only (with the chosen run's settings) and go straight to Cell 6. Don't use **Run All**: it would retrain and overwrite the checkpoint if `RUN_NAME` is unchanged.

---

## 9. Using a trained model on new data (inference)

### On windows that are already processed
```python
model = Model(in_channels=52, num_classes=5, dropout=0.3, use_diff=True, augment=True)  # same settings as training
model.load_state_dict(torch.load(CKPT_DIR / "best_model_<run>.pth", map_location="cpu", weights_only=True))
model.eval()                                    # turns OFF dropout and augmentation

window = torch.tensor(x_window, dtype=torch.float32).unsqueeze(0)   # (1, 100, 52)
with torch.no_grad():
    probs = torch.softmax(model(window), dim=1)[0]
label = int(probs.argmax())                     # 0 Fall · 1 Jump · 2 Sit · 3 Stand · 4 Walk
print(label, float(probs[label]))               # prediction + confidence
```

### On new raw CSI (e.g. our own ESP32 recordings with the fan)
New data must go through **exactly the same preprocessing** as training, or the model sees numbers on a different scale:
1. Decode, clean and segment with the same `src/preprocessing` steps (see `pipeline.py`), into windows of **100 × 52**.
2. Normalise with the **saved training statistics** in `data/processed/WiFall/normalization_stats.npz`. **Never** recompute the mean/std on the new data.
3. Feed the windows to the model as above.

---

## 10. Rules and conventions

| Rule | Why |
|---|---|
| Same data (2866 / 230 / 231), batch 32, seed 42, same `train_model` / `evaluate_model` | fair comparison |
| Tune on **validation only**; test set **once** at the end | otherwise test numbers are meaningless |
| Judge on **macro-F1 + fall recall** | classes are imbalanced, and missing a fall is the worst error |
| New `RUN_NAME` per experiment, and log each run in a markdown table in your notebook | nothing gets overwritten, and the report writes itself |
| Don't edit shared code (`src/data`, `src/preprocessing`, `train_model`, `evaluate_model`, `benchmark`) in your branch; ask Pratham | keeps all models comparable |
| **Git:** commit model files, notebooks, `checkpoints/`, `results/`, `docs/`. **Never** commit `data/` (raw IDs, `.npy`). Never `git add .`; add files by name and check `git status` first | data is ~70 MB+ and lives on Drive |
| Always `git pull origin main` before you start | shared code changes |

---

## 11. Troubleshooting (things we actually hit)

| Symptom | Cause → fix |
|---|---|
| `data ok: False` / `FileNotFoundError ... X_train.npy` | `DATA_DIR` wrong, or data not built. It should be `ROOT / "data/processed/WiFall"`. Run the build script. |
| `SyntaxWarning: "\d" is an invalid escape sequence` | A Windows path with `\` in a string. Use forward slashes: `"data/processed/WiFall"`. |
| Window counts aren't 2866 / 230 / 231 | Old recording-split export. Rebuild with `build_wifall_dataset.py`. |
| Build script finds nothing | Raw data in the wrong place. ID0–ID9 must sit directly in `data/external_datasets/WiFall/`. |
| **Run All** stops partway | A cell above errored. Fix or delete it; leftover check cells are a common cause. |
| Notebook says **Select Kernel** / names not defined | New session. Pick the `.venv` kernel, then re-run Cells 1–2. |
| `TypeError: train_model() got an unexpected keyword 'class_weights'` | Old shared code. `git pull origin main`. |
| `ModuleNotFoundError: src` | Cell 1 not run (it sets `ROOT` and `sys.path`). |
| Shape mismatch in first layer | Print `x.shape`. Permute inside `forward`. With `use_diff`, the first layer gets `2 × 52` channels. |
| Validation predicts almost everything as one class (e.g. Stand) | The model learned per-person signal levels. Try `use_diff=True`, `augment=True`. |
| Colab stuck on "Allocating runtime" | Free GPU unavailable. Switch the runtime to CPU; these models train in seconds to minutes on CPU. |
| Opening a `.pth` shows garbage text | Normal, it's binary. Close it without saving; load it with `torch.load`. |

---

## 12. Current results and status
See `docs/progress_cnn_cnnlstm.md` for every run, the final test numbers per model, and what we learned.

**Known limitation:** validation and test are 2 people each, so metrics are noisy (fall recall swung from 0.76–0.90 on validation down to 0.44–0.55 on test). The planned next step is **leave-one-person-out** evaluation: train on 9 people, test on 1, repeat 10 times, and report mean ± std.
