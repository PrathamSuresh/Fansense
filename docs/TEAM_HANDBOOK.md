# FanSense — Team Handbook (Model Development Phase)

> **Read this first if you're training CNN, LSTM or CNN-LSTM.**
> Everything except your model is already built. Your job: write one model file, train it in one notebook, save results, log the run, push to `main`.
>
> **29 Nov 2026: FanSense is now binary fall detection (fall vs not-fall).** Every model outputs 2 classes. Old 5-class checkpoints can't be reused. `PIPELINE_GUIDE.md` section 0 lists the exact notebook changes.

---

## ⚠️ Pratham: fill these in before sending (delete this box after)

| # | What | Value |
|---|------|-------|
| 1 | Shape of one input batch `x` | `x: (32, 100, 52)`, `y: (32,)` |
| 2 | Signature of `train_model(...)` | `train_model(model, train_loader, val_loader, optimizer, device, checkpoint_path, history_path, epochs=50, patience=7, class_weights=None)` → `(model, history)` |
| 3 | Signature of `evaluate_model(...)` | `evaluate_model(model, test_loader, device, checkpoint_path, output_dir)` → metrics dict |
| 4 | Loss used inside `train_model` | `nn.CrossEntropyLoss` → models must return **raw logits** |
| 5 | Does `train_model` accept class weights / a scheduler / early stopping? | class weights: yes · scheduler: no · early stopping: yes (`patience`) |
| 6 | Shared DataHub link | `https://drive.google.com/...` |
| 7 | Teammate names and who has which model | see Section 3 |

---

## 1. What FanSense is (30-second version)

FanSense detects **falls** using Wi-Fi signals instead of cameras or wearables.

- Two ESP32 boards: one sends Wi-Fi packets, the other records **CSI (Channel State Information)**: how the signal's amplitude changes across subcarriers over time.
- When a person moves, the CSI pattern changes. A neural network learns to tell a fall apart from everyday movement (walking, sitting, standing, jumping).
- Our research angle: **does it still work in Indian homes with a ceiling fan running?** (The fan also disturbs the signal.)

Right now we're training on the public **WiFall** dataset (collected on ESP32-S3, 10 participants). Later we'll test on our own ESP32 recordings with the fan on and off.

### The 2 classes

| Class | Label | WiFall activities |
|-------|-------|-------------------|
| Not fall | 0 | jump, sit, stand, walk |
| Fall | 1 | fall |

**Fall is the class that matters.** A model that misses falls is useless, and so is one that calls everything a fall. Always look at fall recall **and** fall precision.

---

## 2. What's already built (don't rebuild it)

```
Raw WiFall CSI  (data/external_datasets/WiFall/ID0 … ID9)
   │  python src/build_wifall_dataset.py   ← runs all of the steps below
   │  src/data/load_wifall.py          ← load raw recordings
   │  src/preprocessing/decode_csi.py  ← decode raw CSI into amplitudes
   │  src/preprocessing/clean_csi.py   ← drop bad recordings
   │  src/data/split_dataset.py        ← split BY PARTICIPANT (6 / 2 / 2 people)
   │  src/preprocessing/normalize.py   ← normalisation (train stats only)
   │  src/preprocessing/segment.py     ← cut recordings into 100 × 52 windows
   ▼
data/processed/WiFall/   (2866 / 230 / 231 windows, labels 0 not fall · 1 fall)
   │  src/data/processed_dataset.py → create_dataloaders()
   ▼
train_loader, val_loader, test_loader       ← identical for all 3 of you
   │
   ▼
YOUR MODEL  (src/models/cnn.py | lstm.py | cnn_lstm.py)   ← the only new part
   │
   ▼
src/training/train_model.py     → train_model()     (shared training loop)
src/evaluation/evaluate_model.py → evaluate_model() (shared metrics)
src/evaluation/benchmark.py     → compares all models side by side
   │
   ▼
Checkpoints → checkpoints/<MODEL>/best_model_<run>.pth
Results     → results/<MODEL>/<run>/
```

Because everyone uses the **same data, same splits, same training loop and same metrics**, the comparison between CNN, LSTM and CNN-LSTM is fair. That comparison is a core result of the project.

---

## 3. Who does what

| Person | Model | You edit ONLY these | Folder name |
|--------|-------|----------------------|-------------|
| Pratham | Pipeline, infra, benchmarking | everything shared | — |
| ________ | **CNN** | `src/models/cnn.py`, `notebooks/07_cnn_evaluate.ipynb` | `CNN` |
| ________ | **LSTM** | `src/models/lstm.py`, `notebooks/08_lstm_evaluate.ipynb` | `LSTM` |
| ________ | **CNN-LSTM** | `src/models/cnn_lstm.py`, `notebooks/09_cnn_lstm.evaluate.ipynb` | `CNN_LSTM` |

Everyone works directly on the **`main`** branch (no separate branches). That's why the "only edit your own files" rule matters.

### 🚫 Do NOT modify (shared infrastructure)

```
src/data/
src/preprocessing/
src/build_wifall_dataset.py
src/training/train_model.py
src/evaluation/evaluate_model.py
src/evaluation/benchmark.py
notebooks/01_ … 06_ …
```

If something in there is broken or you need a feature (e.g. a learning-rate scheduler), **message Pratham**. Don't patch it yourself, or the three models stop being comparable.

---

## 4. What each model should do (starting ideas, not rules)

The input is a window of CSI: **100 time steps × 52 subcarriers**. Think of it as a short multi-channel signal.

**CNN: local patterns.** `Conv1d` over time (subcarriers as input channels), 2–4 conv blocks (Conv → BatchNorm → ReLU → MaxPool), then global average pooling → Dropout → Linear(2). A 2D-CNN treating the window as an image is a valid variant to try.
You tune: number of layers, filters, kernel size, pooling, dropout.

**LSTM: how the signal evolves over time.** Input as `(batch, time, features)` with `batch_first=True`. 1–2 layers, hidden size 64–128. Use the last hidden state (or mean over time) → Dropout → Linear(2). Try bidirectional.
You tune: hidden size, layers, bidirectional, dropout, sequence handling.

**CNN-LSTM: both.** A few Conv1d blocks to extract local features (keep the time axis, pool lightly), then permute to `(batch, time', channels)` → LSTM → Linear(2).
You tune: how much the CNN downsamples, conv depth, LSTM size.

**Options that helped earlier:** `use_diff=True` (frame-to-frame differences as extra input channels) and `augment=True` (training-only gain/noise/time-shift). Re-check them on binary.

**Start small.** WiFall has only 10 participants, so big models will overfit. Get a tiny model training end-to-end first, then grow it.

---

## 5. The model contract (every model file must follow this)

So that `train_model()`, `evaluate_model()` and `benchmark.py` work with all three models without changes:

```python
# src/models/cnn.py   (same pattern for lstm.py / cnn_lstm.py)
import torch
import torch.nn as nn


class CNNModel(nn.Module):          # LSTMModel / CNNLSTMModel in the other files
    def __init__(self, in_channels: int = 52, num_classes: int = 2, dropout: float = 0.3, **kwargs):
        super().__init__()
        # define layers here

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x: (batch, 100, 52) = (batch, time, subcarriers)
        # If your layer needs another layout, reshape INSIDE forward
        # e.g. Conv1d wants (batch, channels, time) → x = x.permute(0, 2, 1)
        ...
        return logits               # (batch, 2), raw scores, NO softmax. Column 1 = fall.
```

Rules:
1. **Input:** the batch exactly as the DataLoader gives it. Reshape inside `forward`, never in the shared data code.
2. **Output:** `(batch, 2)` raw logits. No softmax (the loss does that). Don't switch to a single output + BCE.
3. **Hyperparameters go in `__init__` arguments**, not hard-coded, so you can tune from the notebook.
4. **No training code in the model file.** Only the architecture.
5. **No file paths, no Drive, no Colab code in the model file.**

---

## 6. Colab setup (optional, one time per person)

Most of the team runs locally in **VS Code with a `.venv`** (see the README's Getting Started: clone, `pip install -r requirements.txt`, build the data, open your notebook). These models train in a few minutes on a laptop CPU. Use the Colab setup below only if you'd rather not run things locally.

### Before you start
- Get added to the GitHub repo `PrathamSuresh/Fansense` (it's private) as a collaborator.
- Make a **GitHub Personal Access Token** (GitHub → Settings → Developer settings → Fine-grained tokens, access to the Fansense repo, Contents: Read and write).
- In Colab, open the 🔑 **Secrets** panel (left sidebar) → add `GITHUB_TOKEN` = your token → enable notebook access.
  **Never paste the token into a cell or commit it.**
- Make sure the shared **"Fansense data hub"** folder is in your *My Drive*. If it only shows under *Shared with me*, right-click → **Organize → Add shortcut → My Drive**.

### Recommended: clone the repo into your own Drive

Clone into **your own Drive** (not `/content`, and not the shared DataHub). `/content` is wiped when the runtime disconnects, so you'd lose uncommitted code.

Open any new Colab notebook and run once:

```python
from google.colab import drive, userdata
drive.mount('/content/drive')

token = userdata.get('GITHUB_TOKEN')
%cd /content/drive/MyDrive
!mkdir -p FanSense_dev
%cd FanSense_dev
!git clone https://{token}@github.com/PrathamSuresh/Fansense.git
%cd Fansense

!git config user.name  "Your Name"
!git config user.email "your-github-email@example.com"
!git config core.fileMode false
```

Then build the dataset once inside the clone: copy `Fansense data hub → 02_External_Datasets → WiFall` (folders ID0–ID9) to `data/external_datasets/WiFall/` and run `!python src/build_wifall_dataset.py`. Check it prints 2866 / 230 / 231 windows with `fall=` and `not_fall=` counts.

Now, in Google Drive, go to `MyDrive/FanSense_dev/Fansense/notebooks/` and open **your** notebook (`07_…`, `08_…` or `09_…`) with Colab. Edits you save there go straight into your clone, so git sees them.

> ⚠️ The folder is `Fansense` (lowercase s) because that's the repo name in the clone URL. Linux paths are case-sensitive, so `/FanSense` ≠ `/Fansense`.

---

## 7. What goes in your training notebook

The notebooks `07`, `08` and `09` on `main` are already set up; normally you just run yours. The full, tested template is in **`PIPELINE_GUIDE.md` section 8** (it works locally). The short version below is the **Colab** variant, replacing `CNN` / `cnn` with your model:

### Cell 1: Paths, imports, seed
```python
from google.colab import drive
drive.mount('/content/drive')

import sys, os, random, numpy as np, torch
from pathlib import Path

ROOT = Path("/content/drive/MyDrive/FanSense_dev/Fansense")
os.chdir(ROOT); sys.path.insert(0, str(ROOT))

MODEL_NAME = "CNN"                             # "LSTM" / "CNN_LSTM"
DATA_DIR = ROOT / "data/processed/WiFall"
CKPT_DIR = ROOT / "checkpoints" / MODEL_NAME
RES_DIR  = ROOT / "results" / MODEL_NAME

%pip install -q -r requirements.txt
%load_ext autoreload
%autoreload 2

SEED = 42
random.seed(SEED); np.random.seed(SEED); torch.manual_seed(SEED)
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print("Device:", device, "| data ok:", (DATA_DIR / "X_held_out_test.npy").exists())
```

### Cell 2: Shared data + class weights (do not change batch logic)
```python
from src.data.processed_dataset import create_dataloaders

train_loader, val_loader, test_loader = create_dataloaders(data_dir=DATA_DIR, batch_size=32)
x, y = next(iter(train_loader))
print("x:", x.shape, "y:", y.shape)            # (32, 100, 52) (32,)

y_train = np.load(DATA_DIR / "y_train_encoded.npy")
counts = np.bincount(y_train, minlength=2)
class_weights = torch.tensor(len(y_train) / (2 * counts), dtype=torch.float32)
```

### Cell 3: Build your model
```python
from src.models.cnn import CNNModel

model = CNNModel(in_channels=x.shape[-1], num_classes=2, dropout=0.3).to(device)

with torch.no_grad():                         # sanity check before training
    out = model(x.to(device))
print("output:", out.shape)                    # must be (32, 2)
print("params:", sum(p.numel() for p in model.parameters()))
```

### Cell 4: Optimizer + train (shared engine)
```python
from src.training.train_model import train_model

RUN_NAME = "binary_run1"                       # new name for every run
optimizer = torch.optim.Adam(model.parameters(), lr=1e-3, weight_decay=1e-4)

model, history = train_model(
    model, train_loader, val_loader, optimizer, device,
    checkpoint_path=CKPT_DIR / f"best_model_{RUN_NAME}.pth",
    history_path=RES_DIR / RUN_NAME / "training_history.csv",
    epochs=50, patience=10, class_weights=class_weights,
)
```

### Cell 5: Evaluate on the test set (once, at the end)
```python
from src.evaluation.evaluate_model import evaluate_model

BEST_RUN = "binary_run1"
results = evaluate_model(model, test_loader, device,
                         checkpoint_path=CKPT_DIR / f"best_model_{BEST_RUN}.pth",
                         output_dir=RES_DIR / BEST_RUN)
```

### Cell 6: Experiment log (markdown cell)
Keep a table of every run you tried, so we can write the report later:

| Run | Architecture change | LR | Dropout | Epochs | Val fall recall | Val fall precision | Notes |
|-----|---------------------|----|---------|--------|-----------------|--------------------|-------|

---

## 8. Experiment rules (so our comparison is valid)

1. **Tune on validation only.** Look at the test set **once**, with your final model. If you tune on test, the results are meaningless.
2. **Same seed (42), same DataLoaders, same `train_model`.** Change only your architecture and hyperparameters.
3. **Judge models by fall recall and fall precision (or fall F1)**, not accuracy. About half the windows are falls, so always predicting "fall" already gets ~50% accuracy and 100% recall.
4. **Give every run its own `RUN_NAME`.** Never overwrite another model's folder.
5. If your model hits ~100% train accuracy but poor val, it's overfitting: add dropout, cut layers, add weight decay. Don't add more layers.

### What we report at the end (`evaluate_model` + `benchmark.py`)
**Fall recall** · **Fall precision** · **False alarm rate** · Fall F1 · Macro F1 · Accuracy · 2 × 2 confusion matrix · parameter count.

---

## 9. Daily git workflow (everyone on `main`)

In a terminal in the `FanSense` folder (in Colab, put `!` in front of each command):
```
git pull origin main                       # always first: get everyone's latest work
git status                                 # check what changed
git add src/models/cnn.py notebooks/07_cnn_evaluate.ipynb checkpoints/CNN results/CNN docs/EXPERIMENT_LOG.md
git commit -m "CNN binary_run1: fall recall 0.xx, fall precision 0.xx"
git push origin main
```
If `git push` is **rejected**, someone pushed before you: run `git pull origin main`, then `git push origin main` again.

After every run, add an entry to **`docs/EXPERIMENT_LOG.md`** (template at the bottom of that file) and commit it with your results.

Tips:
- **Only `git add` your own files.** Never `git add .`: it can pick up cache files or other people's notebooks.
- Small checkpoints (`checkpoints/<MODEL>/*.pth`, under 1 MB) and `results/` **are** committed. Never commit `data/`.
- Before committing a notebook, do *Edit → Clear all outputs* if it's huge (big outputs make GitHub diffs unreadable).
- If `git pull` gives a conflict on a file you don't own, run `git checkout origin/main -- <that file>` and tell Pratham.
- Colab doesn't auto-sync. Nothing reaches GitHub until you `push`, and you don't get updates until you `pull`.

---

## 10. Troubleshooting

| Problem | Fix |
|---------|-----|
| `data ok: False` | Dataset not built in your clone. Copy WiFall ID0–ID9 and run `python src/build_wifall_dataset.py` |
| `ModuleNotFoundError: src` | `ROOT` wrong, or the `sys.path.insert` cell wasn't run |
| Loss is `inf` / `nan` from epoch 1 | Class weights still use `minlength=5`. Use `minlength=2` and `2 * counts` |
| `Target 2 is out of bounds` | Old 5-class data. Rebuild the dataset |
| `size mismatch ... [5, …] vs [2, …]` loading a checkpoint | Old 5-class checkpoint. Retrain with `num_classes=2` |
| Folder not found | It's `Fansense`, not `FanSense` |
| Shape mismatch in first layer | Print `x.shape`; reshape/permute inside `forward` |
| Model edits not taking effect | Run the autoreload cell, or Runtime → Restart session |
| `git push` asks for a password | Token missing or expired. Re-run the clone with `userdata.get('GITHUB_TOKEN')`, or `!git remote set-url origin https://{token}@github.com/PrathamSuresh/Fansense.git` |
| CUDA out of memory | Smaller model, or ask Pratham before changing batch size (it affects comparability) |
| Colab disconnected mid-training | The best checkpoint on Drive is safe. Re-run cells 1–3 and continue |

---

## 11. Using ChatGPT / Claude / Gemini for help

Paste the contents of **`LLM_CONTEXT.md`** at the start of the chat. It tells the AI the project setup and the rules above, so it writes code that plugs into our pipeline instead of building a new one from scratch.

---

## 12. What comes after this phase

1. All three models retrain on binary (CNN-LSTM done; CNN and LSTM in progress). The ID2 question is settled: keep all data (`docs/EXPERIMENT_LOG.md`, CL4).
2. Reduce false alarms from sitting down (e.g. longer windows), then leave-one-person-out evaluation (train on 9 people, test on 1, ×10) → pick the best architecture.
3. Ceiling-fan experiments (`05_fan_interference.ipynb`): fan off vs low / medium / high.
4. Cross-room / unseen-participant tests (`06_cross_room_testing.ipynb`).
5. Collect our own CSI with the two ESP32 boards, then fine-tune and test on it.
6. Streamlit dashboard with live fall alerts.

Your model choices now directly decide what we deploy in steps 3–6, so log every run in `docs/EXPERIMENT_LOG.md`.
