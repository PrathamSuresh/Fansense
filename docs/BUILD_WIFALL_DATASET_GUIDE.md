# How `build_wifall_dataset.py` works

`src/build_wifall_dataset.py` turns the raw WiFall CSV recordings into the ready-to-train `.npy` files that every notebook loads. Everyone runs it once on their own machine, and again whenever the shared preprocessing code changes.

---

## 1. Quick start

**Before the first run:** put the raw WiFall folders (from Drive: `Fansense data hub → 02_External_Datasets → WiFall`) here:
```
data/external_datasets/WiFall/ID0
data/external_datasets/WiFall/ID1
…
data/external_datasets/WiFall/ID9
```
Each `ID` folder has one subfolder per activity (`fall`, `Jump`, `sit`, `stand`, `walk`) full of `.csv` recordings. If unzipping adds an extra folder in between, move the `ID` folders up.

**Run it** from the repo root (the `FanSense` folder), with the `.venv` active:
```
python src/build_wifall_dataset.py
```
It takes about a minute.

**Check the printout.** It must end with:
```
Zero participant overlap: verified
Zero recording overlap: verified
train: X=(2866, 100, 52), recordings=800, windows=2866, fall=1437, not_fall=1429
val: X=(230, 100, 52), recordings=64, windows=230, fall=116, not_fall=114
held_out_test: X=(231, 100, 52), recordings=64, windows=231, fall=121, not_fall=110
Saved processed WiFall data to: …\data\processed\WiFall
```
If your numbers are different, something is wrong (see section 7).

---

## 2. What happens, step by step

```
raw CSVs (ID0–ID9)
   │ 1. load        src/data/load_wifall.py
   │ 2. validate    src/preprocessing/clean_csi.py
   │ 3. decode      src/preprocessing/decode_csi.py
   │ 4. split       src/data/split_dataset.py        (by person: 6 / 2 / 2)
   │ 5. ID2 mode    limit_id2() in this script        (training only)
   │ 6. normalise   src/preprocessing/normalize.py   (stats from training only)
   │ 7. window      src/preprocessing/segment.py     (100 packets, stride 50)
   │ 8. label       to_binary_label() in this script (fall = 1, else 0)
   │ 9. check + save
   ▼
data/processed/WiFall/*.npy
```

| Step | What it does |
|---|---|
| 1. Load | Reads every `.csv` under each `ID` folder. Each file is one **recording** of one person doing one activity, about 250 packets (~3 s at ~83 packets/s). The activity comes from the folder name. |
| 2. Validate | Checks every packet has exactly 104 finite numbers. A recording with any bad packet is dropped whole. (In WiFall none are dropped.) |
| 3. Decode | Each packet's 104 numbers are 52 (real, imaginary) pairs, one per subcarrier. It keeps the **amplitude** `√(real² + imag²)`, giving a `(packets, 52)` matrix per recording. Phase is computed but not used. |
| 4. Split | Assigns **whole people** to train / val / test (6 / 2 / 2), so no person and no recording appears in two splits. Train = ID0, ID1, ID2, ID5, ID6, ID7 · Val = ID3, ID9 · Test = ID4, ID8. Fixed by `random_seed=42`. |
| 5. ID2 mode | Optionally shrinks or removes participant ID2 in **training only** (section 4). |
| 6. Normalise | Computes the mean and std of each of the 52 subcarriers over **training packets only**, then applies `(x − mean) / std` to all three splits. Using val/test data here would leak information. The stats are saved for later use on new data. |
| 7. Window | Cuts each recording into windows of **100 packets**, starting every **50 packets** (50% overlap). A 250-packet recording gives 3 windows. Windowing happens *after* splitting, so overlapping windows never end up in different splits. |
| 8. Label | Every window gets its recording's activity, mapped to binary: `fall` → **1**, `jump`/`sit`/`stand`/`walk` → **0**. |
| 9. Check + save | Asserts again that no person or recording is shared between splits, then writes the files below. |

---

## 3. What it writes

All into `data/processed/WiFall/` (or `WiFall_id2cap` / `WiFall_id2drop`, see section 4):

| File | Contents |
|---|---|
| `X_train.npy`, `X_val.npy`, `X_held_out_test.npy` | float32 windows, shape `(N, 100, 52)` = (windows, time, subcarriers) |
| `y_train_encoded.npy`, `y_val_encoded.npy`, `y_held_out_test_encoded.npy` | int labels, shape `(N,)`: 0 = not fall, 1 = fall |
| `label_map.json` | `{"not_fall": 0, "fall": 1}` |
| `normalization_stats.npz` | training `mean` and `std` (52 values each). Reuse these for any new data; never recompute them on new data. |
| `window_metadata_train.csv` (and `_val`, `_held_out_test`) | one row per window, in the same order as `X`/`y`: `participant_id`, `recording_id`, `activity` (the **original** 5-class activity) |
| `recording_metadata.csv` | one row per recording: split, participant, activity, binary label, window count |
| `participant_metadata.csv` | one row per person: which split they're in, how many recordings |
| `class_distribution.csv` | number of fall / not-fall windows per split |

`window_metadata_*.csv` is what lets you ask "which activities cause false alarms?" after a test run. Line it up with `predictions.csv`; the test loader isn't shuffled, so the order matches.

> You may also see old `X_test.npy` / `y_test_encoded.npy` files in the folder. They're from an older, leaky export. The data loader prefers the `X_held_out_test.npy` files, so they're ignored, but never use them.

---

## 4. ID2 modes (`--id2-mode`)

### Why this exists
Participant **ID2 recorded 640 of the 928 recordings**; everyone else recorded 32. ID2 is in the training split, so about **80% of training data is one person**. ID2's falls were also recorded on a different day (13 Nov) from most of their other activities (12 Nov), so a model can learn "this day's room = fall" instead of the falling movement. That shortcut doesn't work on new people.

**Result so far:** we tested `cap` with the CNN-LSTM on 29 Nov and it **didn't help** (fewer false alarms but many more missed falls, and the same sit-vs-fall confusion). So everyone uses the default, `all`. See `docs/EXPERIMENT_LOG.md`, CL4.

### The three modes

| Command | ID2 in training | Train windows | Saves to |
|---|---|---|---|
| `python src/build_wifall_dataset.py` | all 640 recordings (default) | 2866 | `data/processed/WiFall` |
| `python src/build_wifall_dataset.py --id2-mode cap` | a random **32**: 16 fall + 4 jump + 4 sit + 4 stand + 4 walk, the same mix as everyone else | 702 | `data/processed/WiFall_id2cap` |
| `python src/build_wifall_dataset.py --id2-mode drop` | none | 587 | `data/processed/WiFall_id2drop` |

- **Val and test are identical in every mode** (230 / 231 windows, same people), because ID2 is only in training. That's what makes results from different modes comparable.
- The `cap` pick is random but fixed by `random_seed=42`, so everyone gets the same 32 recordings.
- `cap` and `drop` write to **their own folders**, so the default data is never overwritten.
- Normalisation stats are recomputed from whichever training set the mode produces.

### Using a mode in a notebook
Point `DATA_DIR` at the matching folder and use a new run name:
```python
DATA_DIR = ROOT / "data/processed/WiFall_id2cap"
RUN_NAME = "binary_id2cap"     # and BEST_RUN = "binary_id2cap" in the test cell
```

**Rule:** when comparing CNN vs LSTM vs CNN-LSTM, all three must use the **same mode**. Only compare modes against each other using the same model.

### How it works in the code
1. The command-line option is read at the bottom of the script (`argparse`, choices `all` / `cap` / `drop`, default `all`).
2. It's passed to `build_dataset(..., id2_mode=...)`.
3. Right after the split, `limit_id2(splits["train"], id2_mode, random_seed)` returns the filtered training recordings:
   - `all` → returns them unchanged
   - `drop` → everyone except ID2
   - `cap` → everyone except ID2, plus `ID2_CAP_PER_ACTIVITY = {"fall": 16, "jump": 4, "sit": 4, "stand": 4, "walk": 4}` recordings picked at random per activity

It works on **whole recordings**, before windowing, so a recording's windows always stay together.

Note: `participant_metadata.csv` still lists all of ID2's recordings; `recording_metadata.csv` shows what was actually kept.

---

## 5. Calling it from Python

```python
from src.build_wifall_dataset import build_dataset

result = build_dataset(
    dataset_dir=None,      # default: data/external_datasets/WiFall
    output_dir=None,       # default: data/processed/WiFall
    window_size=100,       # packets per window
    stride=50,             # packets between window starts
    val_fraction=0.15,     # → 2 of 10 people
    test_fraction=0.15,    # → 2 of 10 people
    random_seed=42,
    id2_mode="all",        # "all" | "cap" | "drop"
)
# result keys: output_dir, splits, arrays, mean, std, label_map, validation
```
From Python, `output_dir` is **not** changed automatically for `cap` / `drop`. Pass your own folder, or you'll overwrite the default data.

Don't change `window_size`, `stride`, the fractions or the seed for team results: every model must be trained on identical data.

---

## 6. Things in the code worth knowing

| Name | Where | What |
|---|---|---|
| `BINARY_LABEL_MAP` | this script | `{"not_fall": 0, "fall": 1}` |
| `to_binary_label(activity)` | this script | `"fall"` → `"fall"`, anything else → `"not_fall"` |
| `ID2_MODES`, `ID2_CAP_PER_ACTIVITY`, `limit_id2()` | this script | the ID2 option (section 4) |
| `split_recordings()` | `src/data/split_dataset.py` | person-level split, with overlap asserts |
| `fit_normalizer()` / `apply_normalizer()` | `src/preprocessing/normalize.py` | train-only z-score |
| `segment_recording()` | `src/preprocessing/segment.py` | sliding windows |
| `create_dataloaders(data_dir)` | `src/data/processed_dataset.py` | loads the output folder into PyTorch loaders |

---

## 7. Troubleshooting

| Problem | Fix |
|---|---|
| `FileNotFoundError: Raw WiFall dataset not found` | The `ID0`–`ID9` folders aren't at `data/external_datasets/WiFall/`. Check for an extra folder level after unzipping. |
| `Found 0 participants` / `No WiFall recordings were loaded` | Same as above: the script only looks for folders whose names start with `ID`. |
| Counts aren't 2866 / 230 / 231 (default mode) | Missing or extra raw files, or old code. Run `git pull origin main`, check that all 10 `ID` folders are complete, and rebuild. |
| No `fall=` / `not_fall=` in the printout | Old 5-class code. `git pull origin main` and rebuild. |
| `error: argument --id2-mode: invalid choice` | Use exactly `all`, `cap` or `drop` (lowercase). |
| Notebook still shows 2866 training windows after building `cap` | `DATA_DIR` still points at `data/processed/WiFall`. Change it to `WiFall_id2cap`. |
| Notebook `data ok: False` | Check `DATA_DIR`. For default data it's `ROOT / "data/processed/WiFall"`. |
