# FanSense pipeline guide: how everything connects

This is the one document to read before you build, train or test a model in this repo. It walks the full path, from raw WiFall CSI files to a trained model and its final test numbers. For each step it gives the exact function to call, what goes in and what comes out.

> **Golden rule:** every model goes through the **same data, same splits, same training loop and same evaluation**. That's what makes the CNN vs LSTM vs CNN-LSTM comparison fair. You only ever write **a model file** and **a notebook**; everything else is shared.

> **29 Nov 2026: FanSense is now binary fall detection.** Labels are `0 = not fall`, `1 = fall`. Every model outputs `(batch, 2)`. Old 5-class checkpoints and results can't be reused; retrain. See section 0 for exactly what to change in your notebook.

---

## 0. Switching your notebook to binary (do this first)

1. `git pull origin main` (the shared code changed).
2. Rebuild the data: `python src/build_wifall_dataset.py`. It must print `fall=… not_fall=…` on each split line (see section 2).
3. In your notebook, change these lines:

| Old (5-class) | New (binary) |
|---|---|
| `num_classes=5` | `num_classes=2` |
| `np.bincount(y_train, minlength=5)` | `np.bincount(y_train, minlength=2)` |
| `len(y_train) / (5 * counts)` | `len(y_train) / (2 * counts)` |
| `labels=range(5)`, `target_names=["Fall","Jump","Sit","Stand","Walk"]` | `labels=[0, 1]`, `target_names=["Not fall", "Fall"]` |
| fall is label `0` | **fall is label `1`** |

4. Use a **new `RUN_NAME`** (the notebooks use `binary_run1`) so the old 5-class results aren't overwritten.

**All of this is already done in the notebooks on `main`** (`07_cnn_evaluate.ipynb`, `08_lstm_evaluate.ipynb`, `09_cnn_lstm.evaluate.ipynb`): 2 classes, `RUN_NAME = "binary_run1"` (and `BEST_RUN` in 07 and 09). `08` reads the number of classes from `label_map.json` and now saves to `checkpoints/LSTM/best_model_<run>.pth` and `results/LSTM/<run>/`, like the other two. So after steps 1–2, just run your notebook. The table is for anyone writing a new notebook.

If you forget step 3, `minlength=5` makes three class counts zero and the class weights become infinite, so the loss goes to `inf`/`nan`.

---

## 1. The big picture

```mermaid
flowchart TD
    A["Raw WiFall CSI<br/>data/external_datasets/WiFall/ID0 … ID9"] -->|"python src/build_wifall_dataset.py"| B
    subgraph B["Preprocessing (src/preprocessing/ + src/data/load_wifall.py)"]
        B1["load raw recordings"] --> B2["validate + decode CSI → amplitudes"] --> B3["split by PARTICIPANT 6/2/2"] --> B4["normalise (stats from TRAIN only)"] --> B5["cut into 100-packet windows"] --> B6["label: fall 1 / not fall 0"]
    end
    B --> C["Processed arrays<br/>data/processed/WiFall/*.npy<br/>split by PARTICIPANT 6/2/2<br/>labels: 0 not fall · 1 fall"]
    C -->|"create_dataloaders()"| D["train_loader · val_loader · test_loader<br/>x: (32, 100, 52) · y: (32,)"]
    D --> E["YOUR MODEL<br/>src/models/*.py<br/>(batch, 100, 52) → (batch, 2) logits"]
    E -->|"train_model()"| F["best checkpoint .pth<br/>+ training_history.csv"]
    F -->|"evaluate_model() — ONCE, on test"| G["metrics.csv · classification_report.csv<br/>confusion_matrix.png · predictions.csv"]
    G --> H["benchmark.py<br/>compares all models"]
```

| Stage | Code | Input | Output |
|---|---|---|---|
| 1. Build dataset | `src/build_wifall_dataset.py` (uses `src/data/load_wifall.py` + `src/preprocessing/*`) | raw ID0–ID9 folders | `.npy` arrays + metadata in `data/processed/WiFall/` |
| 2. Load batches | `src/data/processed_dataset.py` → `create_dataloaders()` | processed folder | 3 PyTorch DataLoaders |
| 3. Model | `src/models/cnn.py`, `lstm.py`, `cnn_lstm.py` | `(batch, 100, 52)` | `(batch, 2)` raw logits |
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

The full explanation of the build script (every step, every output file, the `--id2-mode` option, troubleshooting) is in **`docs/BUILD_WIFALL_DATASET_GUIDE.md`**. Short version below.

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
   It takes about a minute.
4. **Check the printout.** It must say:
   ```
   Found 10 participants.
   id2_mode=all: training recordings = 800
   Zero participant overlap: verified
   Zero recording overlap: verified
   train: X=(2866, 100, 52), recordings=800, windows=2866, fall=1437, not_fall=1429
   val: X=(230, 100, 52), recordings=64, windows=230, fall=116, not_fall=114
   held_out_test: X=(231, 100, 52), recordings=64, windows=231, fall=121, not_fall=110
   ```
   Train is ID0, ID1, ID2, ID5, ID6, ID7. Val is ID3, ID9. Test is ID4, ID8.

### What the build does, in order
| Step | File | What happens |
|---|---|---|
| Load | `src/data/load_wifall.py` | reads each participant's raw recordings |
| Decode | `src/preprocessing/decode_csi.py` | raw CSI → amplitude per subcarrier |
| Clean | `src/preprocessing/clean_csi.py` | drops recordings with bad packets |
| Split | `src/data/split_dataset.py` | **by participant, 6 / 2 / 2**: no person (and so no recording) appears in more than one split |
| Normalise | `src/preprocessing/normalize.py` | mean/std computed **on training recordings only**, applied to all splits, saved to `normalization_stats.npz` |
| Segment | `src/preprocessing/segment.py` | cuts each recording into windows of **100 time steps × 52 subcarriers**, stride 50 |
| Label | build script | `fall` → 1, everything else → 0 |
| Chain | `src/preprocessing/pipeline.py` | runs the steps above in order |

### What it writes to `data/processed/WiFall/`
| File | Contents |
|---|---|
| `X_train.npy`, `X_val.npy`, `X_held_out_test.npy` | float32 windows, shape `(N, 100, 52)` |
| `y_train_encoded.npy`, `y_val_encoded.npy`, `y_held_out_test_encoded.npy` | integer labels `(N,)`: 0 not fall, 1 fall |
| `label_map.json` | `{"not_fall": 0, "fall": 1}` |
| `window_metadata_<split>.csv` | one row per window, same order as `X`/`y`: participant, recording, **original activity** (fall/jump/sit/stand/walk) |
| `normalization_stats.npz` | training mean/std (needed again for any new data) |
| `recording_metadata.csv`, `participant_metadata.csv`, `class_distribution.csv` | which recording/person each split holds, class counts |

### Labels
| Label | Class | WiFall activities |
|---|---|---|
| 0 | Not fall | jump, sit, stand, walk |
| 1 | **Fall** (the positive class) | fall |

Falls are about **50% of windows** in every split, so the classes are balanced. Still pass class weights (section 5); they come out near 1.0 and keep things correct if the balance changes.

Use `window_metadata_<split>.csv` to see **which activities cause false alarms** (e.g. "most false falls are jumps").

> **Participant ID2.** ID2 has 640 of the 928 recordings (everyone else has 32), so it's about 80% of the training data, and its falls were recorded on a different day from most of its other activities. The build script has `--id2-mode all | cap | drop` to limit ID2 in training. We tested `cap` on the CNN-LSTM (29 Nov): it **didn't help** (see `docs/EXPERIMENT_LOG.md`, CL4), so everyone uses the default, `all`. Details: `docs/BUILD_WIFALL_DATASET_GUIDE.md`.

> ⚠️ **Old data warning.** An older export splits by *recording* instead of person (2334 / 493 / 500 windows, files named `X_test.npy`) and has 5-class labels. **Never use it.** If your counts aren't 2866 / 230 / 231 with a `fall=` count printed, rebuild.

---

## 3. Stage 2: DataLoaders

```python
from src.data.processed_dataset import create_dataloaders

train_loader, val_loader, test_loader = create_dataloaders(data_dir=DATA_DIR, batch_size=32)
x, y = next(iter(train_loader))
# x: torch.float32, shape (32, 100, 52)   → (batch, time, subcarriers)
# y: torch.long,    shape (32,)           → labels 0 (not fall) / 1 (fall)
```
- `data_dir` is the folder holding the `.npy` files (`ROOT / "data/processed/WiFall"`).
- The test loader reads `X_held_out_test.npy` / `y_held_out_test_encoded.npy`, falling back to `X_test.npy` / `y_test_encoded.npy` if those don't exist (that fallback is the old export, so if it kicks in, rebuild).
- **Keep `batch_size=32`** and don't change the splits, normalisation or seed. All of these affect comparability between models.

---

## 4. Stage 3: the model (the only part you write)

### The model contract
Every model file must follow this, so the shared training and evaluation code works with it unchanged:

```python
import torch
import torch.nn as nn

class MyModel(nn.Module):
    def __init__(self, in_channels: int = 52, num_classes: int = 2, dropout: float = 0.3, **kwargs):
        super().__init__()
        # layers here; every hyperparameter is an __init__ argument
        self._init_weights()

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x arrives EXACTLY as the DataLoader gives it: (batch, 100, 52)
        # any permute/reshape happens HERE, never in shared code
        ...
        return logits          # (batch, 2), raw scores, NO softmax
```
Rules:
1. **Input:** `(batch, time, subcarriers)`. `Conv1d` wants `(batch, channels, time)`, so use `x.permute(0, 2, 1)` inside `forward`. An LSTM with `batch_first=True` takes `(batch, time, features)` as is.
2. **Output:** `(batch, 2)` raw logits (column 0 = not fall, column 1 = fall). No softmax; `CrossEntropyLoss` applies it. Keep 2 outputs + `CrossEntropyLoss`; don't switch to 1 output + `BCEWithLogitsLoss`, because the shared training and evaluation code expects 2 columns.
3. **Hyperparameters are `__init__` arguments**, so you can tune them from the notebook.
4. **Architecture only:** no training loop, no file paths, no Drive/Colab code.
5. Check it before training: `python -m src.models.<file>` should print `(32, 2)`.

### Models that exist now
| File | Class (aliases) | Idea | Options |
|---|---|---|---|
| `cnn.py` | `WiFiCNN` (`CNNModel`) | Conv1d blocks over time → global avg pool → MLP | `channels`, `kernel_sizes`, `hidden_dim`, `dropout`, `input_norm`, `use_diff`, `augment` |
| `lstm.py` | `WiFiLSTM` | two per-window normalisations concatenated (104 features) → Linear(64) → 2-layer bidirectional LSTM (hidden 96) → attention + mean + max pooling → MLP. Has its own built-in training-only augmentation | `input_size` (not `in_channels`), `hidden_size`, `num_layers`, `num_classes`, `dropout` |
| `cnn_lstm.py` | `CNNLSTM` (`CNNLSTMModel`, `WiFiCNNLSTM`) | 2 Conv1d blocks (100 → 25 steps) → bidirectional LSTM → mean over time → linear | `conv_channels`, `kernel_sizes`, `lstm_hidden`, `lstm_layers`, `bidirectional`, `dropout`, `use_diff`, `augment` |

All three now default to `num_classes=2`.

### Shared options that helped (copy them into new models)
- **`use_diff`** concatenates frame-to-frame differences (`torch.diff` over time) as extra channels, so the first layer gets `2 × 52` inputs. A person's static signal level cancels out, leaving the motion.
- **`augment`** adds random per-subcarrier gain (±10%), small Gaussian noise and a random time shift (±10 steps). It's **training mode only** (`if self.augment and self.training`), so validation and test are never augmented.

These were found on the 5-class task; re-check them on binary.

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
- Each epoch it trains, then validates. It prints and records `train_loss`, `train_accuracy`, `val_loss`, `val_accuracy`, `val_macro_f1`, `val_fall_recall` and `val_fall_precision` (fall = label 1).
- It saves the **history CSV after every epoch** to `history_path`.
- It saves the **best checkpoint (lowest val loss)** to `checkpoint_path` as a `state_dict`.
- **Early stopping:** it stops after `patience` epochs without val-loss improvement.
- At the end it **reloads the best weights** into `model` and returns `(model, history)`. Note that it returns a tuple, not just `history`.
- It creates the parent folders for both paths itself.

### Class weights (always pass them)
```python
y_train = np.load(DATA_DIR / "y_train_encoded.npy")
counts = np.bincount(y_train, minlength=2)
class_weights = torch.tensor(len(y_train) / (2 * counts), dtype=torch.float32)
# ≈ tensor([1.00, 1.00]) with the current split
```

### Optimiser and settings used so far
`torch.optim.Adam(model.parameters(), lr=1e-3, weight_decay=1e-4)`, `epochs=50`, `patience=10`. Seed 42.

### How to pick your final run
- Judge on **validation fall recall, fall precision and fall F1**, not accuracy and not test numbers. A model that always says "fall" gets about 50% accuracy and 100% fall recall, so always look at fall precision too.
- Give every run its own `RUN_NAME` so nothing is overwritten.
- The validation set is only 2 people, so numbers jump between epochs. Don't over-tune to small differences.

---

## 6. Stage 5: evaluation (test set, once)

```python
evaluate_model(model, test_loader, device, checkpoint_path, output_dir)
→ returns {"accuracy", "precision_macro", "recall_macro", "macro_f1",
           "fall_recall", "fall_precision", "fall_f1", "false_alarm_rate"}
```
- `false_alarm_rate` = share of real not-fall windows predicted as Fall.
- It loads the checkpoint itself (`weights_only=True`). `model` just has to be **built with the same settings** as that run.
- It writes these to `output_dir`: `metrics.csv`, `classification_report.csv`, `confusion_matrix.png` (2 × 2) and `predictions.csv`.
- **Run it once, on your final model only.** Looking at test results and then changing the model makes the result meaningless.

---

## 7. Stage 6: benchmark
`src/evaluation/benchmark.py` is meant to compare all models side by side (accuracy, precision, recall, macro-F1, fall recall). **It doesn't work with the current folder layout yet:** it looks for `results/<MODEL>/metrics.csv`, but every run now saves to `results/<MODEL>/<run>/metrics.csv`. Until it's fixed, compare runs using the summary table in `docs/EXPERIMENT_LOG.md`. Keep the model folder names `CNN`, `LSTM`, `CNN_LSTM`.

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
print("data ok:", (DATA_DIR / "X_held_out_test.npy").exists())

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
counts = np.bincount(y_train, minlength=2)
class_weights = torch.tensor(len(y_train) / (2 * counts), dtype=torch.float32)
print("counts (not fall, fall):", counts, "weights:", class_weights)

model = Model(in_channels=x.shape[-1], num_classes=2, dropout=0.3,
              use_diff=True, augment=True).to(device)    # ← your settings
print("out:", model(x.to(device)).shape, "params:", sum(p.numel() for p in model.parameters()))  # (32, 2)
```

**Cell 3: train**
```python
RUN_NAME = "binary_run1"                                 # new name for every run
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
ax[1].plot(h.epoch, h.val_fall_recall, label="fall recall"); ax[1].plot(h.epoch, h.val_fall_precision, label="fall precision"); ax[1].legend(); ax[1].set_title("Val metrics")
plt.show()
b = h.loc[h.val_loss.idxmin()]
print(f"Best epoch {int(b.epoch)} | fall recall {b.val_fall_recall:.3f} | fall precision {b.val_fall_precision:.3f}")
```

**Cell 5: diagnostic on validation (what is it getting wrong?)**
```python
import pandas as pd
from sklearn.metrics import confusion_matrix, classification_report
model.eval(); P, T = [], []
with torch.no_grad():
    for X, yb in val_loader:
        P += model(X.to(device)).argmax(1).cpu().tolist(); T += yb.tolist()
print("val pred counts (not fall, fall):", np.bincount(P, minlength=2))
print(confusion_matrix(T, P, labels=[0, 1]))
print(classification_report(T, P, labels=[0, 1], target_names=["Not fall", "Fall"], zero_division=0))

# Which activities trigger false alarms / which falls are missed? (val_loader is not shuffled)
meta = pd.read_csv(DATA_DIR / "window_metadata_val.csv")
meta["pred"] = P
print(meta.groupby("activity")["pred"].mean().rename("share predicted Fall"))
```

**Cell 6: final test, run ONCE (not with Run All)**
```python
from src.evaluation.evaluate_model import evaluate_model
BEST_RUN = "binary_run1"                                 # your chosen run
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
model = Model(in_channels=52, num_classes=2, dropout=0.3, use_diff=True, augment=True)  # same settings as training
model.load_state_dict(torch.load(CKPT_DIR / "best_model_<run>.pth", map_location="cpu", weights_only=True))
model.eval()                                    # turns OFF dropout and augmentation

window = torch.tensor(x_window, dtype=torch.float32).unsqueeze(0)   # (1, 100, 52)
with torch.no_grad():
    p_fall = float(torch.softmax(model(window), dim=1)[0, 1])
is_fall = p_fall >= 0.5                         # threshold can be tuned on validation
print(is_fall, p_fall)
```
For a fall alarm you can trade false alarms for missed falls by moving the threshold. Choose it on **validation**, never on test.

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
| Judge on **fall recall + fall precision (or fall F1)** and report the false alarm rate | missing a fall is the worst error, but a model that always says "fall" is useless too |
| New `RUN_NAME` per experiment, and log each run in a markdown table in your notebook | nothing gets overwritten, and the report writes itself |
| Don't edit shared code (`src/data`, `src/preprocessing`, `train_model`, `evaluate_model`, `benchmark`) without asking Pratham | keeps all models comparable |
| **Git:** commit model files, notebooks, `checkpoints/`, `results/`, `docs/`. **Never** commit `data/` (raw IDs, `.npy`). Never `git add .`; add files by name and check `git status` first | data is ~150 MB+ and lives on Drive |
| Always `git pull origin main` before you start | shared code changes |

---

## 11. Troubleshooting (things we actually hit)

| Symptom | Cause → fix |
|---|---|
| `data ok: False` / `FileNotFoundError ... X_train.npy` | `DATA_DIR` wrong, or data not built. It should be `ROOT / "data/processed/WiFall"`. Run the build script. |
| Loss is `inf` or `nan` from the first epoch | Class weights still use `minlength=5`. Use `minlength=2` and `2 * counts`. |
| `IndexError: Target 2 is out of bounds` / labels 2–4 appear | Old 5-class data. Rebuild with `build_wifall_dataset.py`. |
| `size mismatch for ... weight: [5, …] vs [2, …]` when loading a checkpoint | That's an old 5-class checkpoint. Retrain with `num_classes=2`. |
| Fall recall 1.0 but fall precision ~0.5 | The model predicts Fall for everything. Check class weights; try `use_diff` / `augment`. |
| `SyntaxWarning: "\d" is an invalid escape sequence` | A Windows path with `\` in a string. Use forward slashes: `"data/processed/WiFall"`. |
| Window counts aren't 2866 / 230 / 231 | Old recording-split export. Rebuild with `build_wifall_dataset.py`. |
| Build script finds nothing | Raw data in the wrong place. ID0–ID9 must sit directly in `data/external_datasets/WiFall/`. |
| **Run All** stops partway | A cell above errored. Fix or delete it; leftover check cells are a common cause. |
| Notebook says **Select Kernel** / names not defined | New session. Pick the `.venv` kernel, then re-run Cells 1–2. |
| `TypeError: train_model() got an unexpected keyword 'class_weights'` | Old shared code. `git pull origin main`. |
| `ModuleNotFoundError: src` | Cell 1 not run (it sets `ROOT` and `sys.path`). |
| Shape mismatch in first layer | Print `x.shape`. Permute inside `forward`. With `use_diff`, the first layer gets `2 × 52` channels. |
| Colab stuck on "Allocating runtime" | Free GPU unavailable. Switch the runtime to CPU; these models train in seconds to minutes on CPU. |
| Opening a `.pth` shows garbage text | Normal, it's binary. Close it without saving; load it with `torch.load`. |

---

## 12. Current results and status
Every run, per model, with settings, numbers and conclusions, is in **`docs/EXPERIMENT_LOG.md`**. In short (29 Nov 2026):
- **CNN-LSTM binary (`binary_run1`):** fall recall 0.92 · fall precision 0.73 · fall F1 0.81 · false alarm rate 0.38 on the 2 test people. Most false alarms come from **sitting down** (67% of sit windows flagged as fall).
- **CNN and LSTM binary:** pending.
- **ID2 cap experiment:** didn't help, so all data is kept.
- The 5-class results (CNN macro-F1 0.34, CNN-LSTM 0.38, LSTM 0.24) are kept for the report in the log and in `docs/progress_cnn_cnnlstm.md`.

**Known limitation:** validation and test are 2 people each, so metrics are noisy (5-class fall recall swung from 0.76–0.90 on validation down to 0.44–0.55 on test). The planned next step is **leave-one-person-out** evaluation: train on 9 people, test on 1, repeat 10 times, and report mean ± std.
