# FanSense: Wi-Fi CSI Fall Detection under Ceiling-Fan Interference

[![Code licence: MIT](https://img.shields.io/badge/Code-MIT-green.svg)](LICENSE)
[![Data licence: CC BY-NC 4.0](https://img.shields.io/badge/Data-CC%20BY--NC%204.0-lightgrey.svg)](LICENSE-DATA.md)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.x-ee4c2c.svg)](https://pytorch.org/)
[![Hardware: ESP32-S3](https://img.shields.io/badge/Hardware-ESP32--S3-e7352c.svg)](hardware/README.md)
[![Firmware: ESP-IDF 5.5.6](https://img.shields.io/badge/Firmware-ESP--IDF%205.5.6-orange.svg)](hardware/README.md)
[![Main dataset: WiFall](https://img.shields.io/badge/Benchmark-WiFall-purple.svg)](https://huggingface.co/datasets/RS2002/WiFall)

> **FanSense** detects falls **without cameras or wearables**, from the way a person's movement changes
> the Wi-Fi signal between a home router and a small ESP32-S3 board. We benchmark five deep-learning models
> on the public WiFall dataset, then build **our own hardware and dataset** to test the question most
> Indian homes raise: **does a running ceiling fan break Wi-Fi fall detection?**

**Pratham S · Kowshik M · Pradhyumna KA · Muhammed Vaseem Pallikal**
Department of Computer Science and Engineering (Data Science), **B.M.S. College of Engineering, Bengaluru**

> **New to the repository?**
> - [`docs/PIPELINE_GUIDE.md`](docs/PIPELINE_GUIDE.md): how data, models and notebooks connect.
> - [`docs/EXPERIMENT_LOG.md`](docs/EXPERIMENT_LOG.md): every training run, its settings, numbers and conclusion.
> - [`hardware/README.md`](hardware/README.md): build and flash the ESP32-S3, record labelled trials.
> - [`docs/TEAM_HANDBOOK.md`](docs/TEAM_HANDBOOK.md): team workflow and rules for new runs.
> - **Review dashboard:** double-click [`Launch_FanSense_Review.cmd`](Launch_FanSense_Review.cmd) (offline, no setup).

---

## Highlights

| | Result |
|---|---|
| **WiFall benchmark** (2 unseen people) | Best ensemble: fall F1 **0.846**, fall recall 0.860, false alarm rate **0.191**, accuracy 0.835 |
| **Own hardware** | ESP32-S3 + home router, ~100 CSI packets/s, 52 subcarriers in WiFall's format |
| **Own dataset** | **400 recordings**: 4 people × 5 activities × 4 fan settings × 5 trials, every capture audited (checksums, packet counts, single router source) |
| **WiFall models in our room** | Do **not** transfer: zero-shot fall recall 0.00–0.14 |
| **Our data, new person, fan-off calibration** (notebook 31) | Fall F1 **0.78** [95% CI 0.70–0.85], recall 0.79, false alarm rate **0.06** (3 seeds, 4 people in turn) |
| **Our data, new person, no labels** (fan-off scaling only) | Fall F1 **0.60** [0.50–0.68], recall 0.59, false alarm rate 0.11 (was 0.43 without it) |
| **Ceiling-fan effect** | With calibration, falls caught: **0.93 at fan low** vs **0.75 at medium** and **0.70 at high** |
| **Review dashboard** | Offline page with every recording, its CSI, model scores and all evaluations ([`review/dashboard`](review/dashboard/index.html)) |

All numbers come from files in [`results/`](results/) and are explained in [`docs/EXPERIMENT_LOG.md`](docs/EXPERIMENT_LOG.md).

---

## How it works

```
┌──────────────────┐    ┌──────────────────────┐    ┌──────────────────────┐    ┌──────────────────────┐
│  2.4 GHz ROUTER  │    │  ESP32-S3 RECEIVER   │    │  PREPROCESSING       │    │  DEEP LEARNING       │
│                  │───►│                      │───►│                      │───►│                      │
│ Wi-Fi traffic    │    │ CSI of every packet  │    │ decode → amplitude   │    │ CNN / LSTM / CNN-LSTM│
│ ~100 packets/s   │    │ (L-LTF, 52 subcarr.) │    │ clean → z-score      │    │ ResNet-18 / CSI-BERT2│
│                  │    │ → USB serial → CSV   │    │ 100-packet windows   │    │ → fall / not fall    │
└──────────────────┘    └──────────────────────┘    └──────────────────────┘    └──────────────────────┘
          ▲                                                                                │
          │  a person moving (or a ceiling fan turning) between them changes the signal    ▼
          └─────────────────────────────────────────────────────────────────────  0 = not fall, 1 = fall
```

1. **Signal.** The router sends packets; the ESP32-S3 measures the **Channel State Information (CSI)**,
   the amplitude and phase of each of 52 subcarriers, for every packet (~100 per second).
2. **Capture.** Firmware (C, ESP-IDF) prints each CSI row over USB; a Python recorder saves timed,
   labelled trials and checks each one (packet rate, gaps, malformed rows, router identity).
3. **Preprocessing.** Rows are decoded to amplitudes, cleaned, normalised with training statistics only, and
   cut into **100-packet windows** (~1 s), the same format as WiFall.
4. **Models.** Binary classifiers (0 = not fall, 1 = fall) trained with participant-wise splits: no person is
   ever in both training and testing.

---

## Models

| Architecture | What it does | Origin |
|---|---|---|
| CNN | 1-D convolutions over time, 52 subcarriers as channels | ours |
| LSTM | Bidirectional LSTM with attention pooling | ours |
| CNN-LSTM | Convolutions shorten the window, a BiLSTM models time | ours |
| ResNet-18 | Window as a 1-channel image (time × subcarriers) | our implementation of the WiFall authors' backbone [5] |
| CSI-BERT2 | Transformer encoder pretrained on Wi-Fi CSI, new fall head | weights and code by Zhao et al. [4], Apache 2.0 |

**Metrics.** Fall recall (missing a fall is the worst error), fall precision, **false alarm rate** (share of
non-falls flagged as a fall), fall F1 and accuracy. Checkpoints are chosen on validation loss; the test set is
scored once per run.

---

## Phase 1 · WiFall benchmark

[WiFall](https://huggingface.co/datasets/RS2002/WiFall) [1]: 10 people, 928 recordings, 5 activities mapped to
fall / not fall. Split by person: 6 train (2866 windows) · 2 validation (230) · 2 test (231), ~50% falls.

```bash
python src/build_wifall_dataset.py      # leak-free build: no person or recording in two splits
```

**Results on the 2 unseen test people (231 windows):**

| Model | Run | Fall recall | Fall precision | Fall F1 | False alarm rate | Accuracy |
|---|---|---:|---:|---:|---:|---:|
| **Ensemble** (CSI-BERT2 + LSTM + LSTM multi-source TL, threshold 0.60) | threshold_ensemble_run1 | 0.860 | **0.832** | **0.846** | **0.191** | **0.835** |
| CSI-BERT2 (pretrained) | binary_run1 | 0.876 | 0.779 | 0.825 | 0.273 | 0.805 |
| CSI-BERT2 (improved recipe, nb 24) | improved_run1 | 0.818 | 0.728 | 0.770 | 0.336 | 0.745 |
| **CNN-LSTM** | binary_run1 | **0.917** | 0.725 | 0.810 | 0.382 | 0.775 |
| CNN-LSTM | tl_multisource_to_wifall_run1 | 0.843 | 0.750 | 0.794 | 0.309 | 0.771 |
| CNN-LSTM | tl_espfi_to_wifall_run1 | 0.868 | 0.719 | 0.787 | 0.373 | 0.753 |
| CNN-LSTM | binary_id2cap | 0.727 | 0.727 | 0.727 | 0.300 | 0.714 |
| LSTM | tl_multisource_to_wifall_run1 | 0.868 | 0.745 | 0.802 | 0.327 | 0.775 |
| LSTM | binary_run1 | 0.876 | 0.731 | 0.797 | 0.355 | 0.766 |
| LSTM | tl_espfi_to_wifall_run1 | 0.785 | 0.725 | 0.754 | 0.327 | 0.732 |
| CNN | binary_run1 | 0.893 | 0.711 | 0.791 | 0.400 | 0.753 |
| CNN | tl_multisource_to_wifall_run1 | 0.818 | 0.717 | 0.764 | 0.355 | 0.736 |
| CNN | tl_espfi_to_wifall_run2 | **0.917** | 0.634 | 0.750 | 0.582 | 0.680 |
| CNN | tl_espfi_to_wifall_run1 | 0.884 | 0.626 | 0.733 | 0.582 | 0.662 |
| ResNet-18 | binary_run1 | 0.802 | 0.729 | 0.764 | 0.327 | 0.740 |

- The validation-chosen **ensemble** beats every single model on F1, precision and false alarms
  (thresholds of single models chosen on validation did not carry over to test).
- **Pretrained CSI-BERT2** gives the best single-model balance; the small **CNN-LSTM** catches the most falls.
- **ResNet-18** (11.2M parameters) overfits after 3 epochs with only 6 training people.
- **Sitting down** causes most false alarms for every model.
- Caveats: 2 test people, one seed per run; CSI-BERT2's encoder was pretrained on data that includes WiFall.

## Phase 2 · Transfer learning from other Wi-Fi datasets

Each model is pretrained on public CSI datasets (labels mapped to fall / not fall, split by person), then
fine-tuned on WiFall.

| Route | Pretraining data | Pretrain notebooks | Fine-tune notebooks |
|---|---|---|---|
| A | ESP-Fi HAR [2] (ESP32) | `10` CNN, `11` LSTM, `12` CNN-LSTM | `13`, `14`, `15` |
| B | ESP-Fi HAR + CSI-HAR [3] (ESP32 + Raspberry Pi) | `16`, `17`, `18` | `19`, `20`, `21` |

Multi-source pretraining (B) lowers false alarms for every model (0.31–0.35) for a small loss in recall;
ESP-Fi-only pretraining (A) did not beat the baselines.

## Phase 3 · Own hardware and dataset (ESP32-S3)

| | |
|---|---|
| Receiver | 1 × ESP32-S3 over USB (CH343, 921600 baud) |
| Transmitter | 2.4 GHz home router, pinned by BSSID in the firmware |
| Firmware | ESP-IDF 5.5.6, adapted from Espressif ESP-CSI `csi_recv_router` (Apache 2.0) |
| Rate | ~100 CSI packets/s, L-LTF converted to WiFall's 52-subcarrier format |
| Recorder | `hardware/tools/record_trials.py`: countdown, 3 s trial, automatic quality checks, retry on failure |
| Dataset | 4 people × {fall, jump, sit, stand, walk} × fan {off, low, medium, high} × 5 trials = **400 recordings** (120,124 packets) |
| Audit | every recording checked: packet counts native = export = manifest, single router source, SHA256 inventory |

Setup, flashing and recording: [`hardware/README.md`](hardware/README.md) · collection plan:
[`docs/CSI_DATA_COLLECTION.md`](docs/CSI_DATA_COLLECTION.md) · session logs in [`hardware/`](hardware/).

## Phase 4 · Fall detection on our own data

Two lines of work ran in parallel on the same 400 recordings: Pratham's CNN-LSTM line (notebooks 26–31) and
Kowshik's residual-CNN line (notebooks 28b–28j and `review/`). Both ended at the same conclusion: falls are in
the signal, but **a new person is the hard case**.

| Notebook | Who | Question | Finding |
|---|---|---|---|
| `26` zero-shot | Pratham | Do the WiFall models work in our room? | **No.** CNN-LSTM recall 0.00, CSI-BERT2 0.14 |
| `27` CNN-LSTM, fixed windows | Pratham | Train / fine-tune on 2 people, test on a 3rd | Fall F1 ≤ 0.20: models memorise the training people |
| `28` CSI-BERT2 | Pratham, run by Kowshik | Same for the transformer | Results in `results/CSI_BERT2/fansense_*` |
| `28b` model comparison | Kowshik | Four temporal models, sliding windows, 3 people in turn | Residual CNN caught 58 of 60 falls, but with 138 of 240 false alarms |
| `28c` motion-centred crops | Kowshik | One ~1 s crop around the strongest motion | 57 of 60 caught, 102 of 240 false alarms, mean AP 0.556 |
| `28d` label smoothing | Kowshik | Does softer training help? | Worse: 123 of 240 false alarms |
| `28e` packet differences | Kowshik | Feed CSI changes instead of levels | Worse: 46 of 60 caught, AP 0.385 |
| `28f` mean-centred crops | Kowshik | Remove each crop's average per subcarrier | **Kept:** 47 of 60 caught, 50 of 240 false alarms, AP 0.629 |
| `28g` refit, Pratham held out | Kowshik | 28f trained on the other three, tested on Pratham | **0 of 20 falls caught** |
| `28h` crop audit | Kowshik | Does the crop contain the fall? | Fall timing could not be verified from the recordings |
| `28i` whole recordings | Kowshik | Whole trial instead of a crop | Worse (AP 0.366); 28f kept |
| `28j` recording geometry | Kowshik | Does standing position matter? | Collection plan only (`docs/geometry/`); not recorded yet |
| `review/seen_split.py` | Kowshik | 28f on new recordings of *familiar* people | 12 of 15 caught, 7 of 60 false alarms |
| `29` event-centred windows | Pratham | Fix the labels and test every person in turn | Fall F1 0.70 with calibration (one seed) |
| `30` seeds + bootstrap | Pratham | Is it robust? | Yes: F1 0.67 [0.58, 0.75] with calibration, 3 seeds |
| `31` person-normalised fusion | Pratham | Can a new person be handled better? | **F1 0.78 with calibration, 0.60 with no labels** |

**Test used by notebooks 29–31.** Each person in turn is the unseen person (leave-one-person-out):

- **Test:** the person's fan-on trials (low / medium / high): 75 trials, 15 falls; 300 trials over 4 people.
- **Calibration:** the person's 25 fan-off trials, added to training only in the "calibration" rows.
- **Model choice:** validation on the *other* people only, so no test-person data picks the checkpoint.

**Notebook 31** keeps that test and changes the method:

1. **Per-person scaling.** Each person's CSI is scaled by their own fan-off recording instead of one scale from
   the training people. It needs no labels, so it also applies when the new person labels nothing.
2. **Feature model.** 25 hand-made trial features (motion level, peak, signal change before and after the peak,
   motion spectrum) with logistic regression or gradient boosting, settings chosen using the other three people
   only, close to the statistical baseline planned in the project proposal.
3. **Fusion.** A fixed 50/50 average of the CNN-LSTM's and the feature model's fall probability, not tuned.

**Results** (4 test people × 3 seeds; mean of the seeds [95% bootstrap interval]):

| Setting | Method | Fall recall | Fall precision | Fall F1 | False alarm rate |
|---|---|---|---|---|---|
| No calibration labels | CNN-LSTM, notebook 30 | 0.40 [0.31, 0.49] | 0.48 [0.38, 0.59] | 0.43 [0.34, 0.51] | 0.12 [0.09, 0.15] |
| No calibration labels | **Fusion, notebook 31** | **0.59 [0.49, 0.70]** | **0.62 [0.51, 0.71]** | **0.60 [0.50, 0.68]** | **0.11 [0.08, 0.13]** |
| Fan-off calibration | CNN-LSTM, notebook 30 | 0.74 [0.64, 0.84] | 0.62 [0.52, 0.72] | 0.67 [0.58, 0.75] | 0.12 [0.09, 0.15] |
| Fan-off calibration | CNN-LSTM + scaling, notebook 31 | 0.80 [0.72, 0.87] | 0.68 [0.58, 0.78] | 0.73 [0.65, 0.80] | 0.10 [0.07, 0.13] |
| Fan-off calibration | **Fusion, notebook 31** | **0.79 [0.70, 0.88]** | **0.77 [0.67, 0.86]** | **0.78 [0.70, 0.85]** | **0.06 [0.03, 0.09]** |

- **Better than notebook 30 in 100% of bootstrap resamples:** fall F1 +0.11 [0.06, 0.16] with calibration and
  +0.17 [0.10, 0.24] without calibration labels; false alarms with calibration −0.06 [−0.08, −0.04].
- **The fan matters:** with calibration, recall is **0.93 [0.85, 1.00] at fan low**, 0.75 [0.58, 0.90] at medium
  and 0.70 [0.53, 0.86] at high; false alarms 0.05 / 0.05 / 0.08.
- **Sitting is no longer confused with falling** (0% of sit trials flagged); **walking** is the remaining false
  alarm (21%).
- **People differ:** calibrated fall F1 Kowshik 0.89, Prady 0.91, Pratham 0.72, Vaseem 0.58. On Pratham, the
  person 28g missed entirely, it catches 14 of 15 fan-on falls with calibration and 11 of 15 without labels (fall score averaged over the
  3 seeds).
- **WiFall pretraining does not help** on our data (notebook 30): −0.05 F1 [−0.12, +0.02] with calibration.
- **Caveats:** 4 people and 15 test falls per person; the method was developed on these same four people, so a new
  person is needed to confirm it; trials are cut around their most active moment, which a live system would get
  from a motion trigger; labels are the instructed activity, not checked trial by trial; "no labels" still uses
  the new person's unlabelled fan-off recording.

---

## What went wrong, and how we fixed it

| # | Problem | What we saw | What we did | Where |
|---|---|---|---|---|
| 1 | People leaked between splits | Recording-level split put all 10 WiFall people in train and test; F1 ~0.75 looked better than it was | Split by **person** (6 / 2 / 2), never by recording or window | EXPERIMENT_LOG D1 |
| 2 | 5-class task hid the real goal | Accuracy ~0.42, mostly sit / stand / walk confusion | Switched to **fall vs not fall**: CNN-LSTM fall F1 0.58 → 0.81 | D2 |
| 3 | A reused run name overwrote results | A teammate's run replaced the best CNN-LSTM checkpoint | Restored it from git; **every run gets a new `RUN_NAME`** | D4, D5 |
| 4 | Sitting down looked like a fall | Most WiFall false alarms came from sit | Thresholds chosen on validation and a validation-chosen **ensemble**: false alarms 0.38 → 0.19 | E1 |
| 5 | Hardware gave few, unreliable CSI rows | ~5.6 rows/s instead of ~100; stalls; early trials on another router | Firmware pinned to one router (BSSID), recorder with automatic checks and retries; wrong-router trials deleted and re-recorded | `hardware/` logs |
| 6 | WiFall models failed in our room | Zero-shot fall recall 0.00–0.14 | Trained on our own recordings | F1 |
| 7 | Sliding windows had wrong labels | Every window of a fall trial was labelled "fall", but most showed standing or lying still; falls looked like the *stillest* activity | **One window per trial, centred on the movement** (notebook 29; Kowshik's 28c in parallel) | F4, 28c |
| 8 | One test person, two training people | Models memorised the training people; any result depended on who was tested | **Leave-one-person-out**: every person is tested in turn | F4 |
| 9 | Two evaluation designs leaked | Test AUC 0.98 because calibration and test trials came from the same recording block; another chose checkpoints on the test person | Both discarded; calibration and test now use different fan settings, validation uses other people only | 16 Dec log §10 |
| 10 | Single runs swung a lot | One person's recall 0.13 / 0.67 / 0.93 across seeds | **3 seeds and bootstrap intervals**, paired comparisons | F5 |
| 11 | A new person is the hard case | Trained on others only: F1 0.43 (notebook 30), 0 of 20 on Pratham (28g) | **Per-person fan-off scaling, feature model, fusion**: F1 0.60 with no labels, 0.78 with calibration | F6 (notebook 31) |
| 12 | Results not reproducible from the repo | Kowshik's `outputs/` folder is excluded by `.gitignore`, so 28f / 28g artifacts are only on his laptop | Notebooks 28b–28j pushed; outputs to be force-added (`git add -f outputs/...`) | open |

---

## Review dashboard

Double-click [`Launch_FanSense_Review.cmd`](Launch_FanSense_Review.cmd) (or open `review/dashboard/index.html`).
It runs offline in a browser, with no Python or internet needed.

- **Overview:** results at a glance (each card opens its evaluation), key findings and the processing pipeline.
- **Recordings:** play back any of the 400 recordings with its CSI, the model's 100-packet crop and the saved
  fall score. Try **Missed fall** and then **Same fall, new method**: the same Pratham fall scored 0.00046 by 28g
  and 0.93 by notebook 31.
- **Evaluation:** every evaluation with a confusion matrix, a threshold slider and a comparison table, plus the
  notebook 30 and 31 tables with intervals.

Built by Kowshik (`review/`); notebook 31 scores added in `review/dashboard/nb31_data.js`.

---

## Quickstart

```bash
git clone https://github.com/PrathamSuresh/Fansense.git FanSense
cd FanSense
python -m venv .venv            # Windows: .venv\Scripts\activate · macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

**WiFall experiments (notebooks 07–25).** Copy WiFall `ID0`–`ID9` from the team DataHub (or
[Hugging Face](https://huggingface.co/datasets/RS2002/WiFall)) into `data/external_datasets/WiFall/`, then

```bash
python src/build_wifall_dataset.py     # prints 2866 / 230 / 231 windows
```

**Own-data experiments (notebooks 26–31).** The recordings are already in `data/raw/FanSense/`.

```bash
python src/build_fansense_dataset.py --mode training --output data/processed/FanSense_training
python src/build_fansense_dataset.py --mode evaluation --normalizer data/processed/WiFall/normalization_stats.npz \
       --output data/processed/FanSense_eval_wifallnorm
```

Notebooks 29–31 build their own cache (`data/processed/FanSense_amplitude/`) on first run and load the saved
checkpoints; set `RETRAIN = True` to train from scratch (notebook 31: about 1 hour on a laptop CPU).

**Before any new run:** give `RUN_NAME` a new name (reusing one overwrites results), and log the run in
[`docs/EXPERIMENT_LOG.md`](docs/EXPERIMENT_LOG.md). Tests: `python -m pytest tests`.

**Team workflow:** `git pull origin main` before starting, add files by name (never `git add .`), push when a
run is done. Checkpoints and results are committed; datasets other than our recordings are not.

---

## Repository structure

```text
FanSense/
├── README.md · LICENSE (MIT, code) · LICENSE-DATA.md (CC BY-NC 4.0, our recordings) · requirements.txt
├── Launch_FanSense_Review.cmd · PRESENTER_GUIDE.md · REVIEW_SESSION_LOG_2026-12-17_Kowshik.md
├── review/                            ← offline review dashboard (dashboard/) and its experiment scripts
│
├── data/                              ← mostly NOT in Git (built locally)
│   ├── external_datasets/             ← WiFall, ESP-Fi HAR, CSI-HAR (from their sources / DataHub)
│   ├── raw/FanSense/                  ← our 400 recordings + trial_manifest.csv (in Git, CC BY-NC 4.0)
│   └── processed/                     ← built datasets (WiFall, FanSense_*, pretraining sets)
│
├── hardware/                          ← ESP32-S3 side
│   ├── README.md                      ← build, flash, record, review
│   ├── firmware/esp32s3_csi/          ← ESP-IDF firmware (Apache 2.0, adapted from ESP-CSI)
│   ├── tools/                         ← record_trials.py, review_trial.py, validate_receiver.py,
│   │                                     convert_lltf.py, csi_traffic.py, diagnose_csi_serial.py
│   ├── diagnostics/                   ← audit reports and SHA256 inventories
│   └── SESSION_LOG_<date>_<name>.md   ← hardware session logs (4–15 Dec)
│
├── notebooks/
│   ├── 01–06                          ← exploration, processing, early templates
│   ├── 07–09                          ← CNN, LSTM, CNN-LSTM on WiFall
│   ├── 10–21                          ← transfer learning (route A: 10–15, route B: 16–21)
│   ├── 22–25                          ← ResNet-18, CSI-BERT2 (23, 24), thresholds + ensembles (25)
│   ├── 26_fansense_zero_shot          ← WiFall models on our data
│   ├── 27_cnn_lstm_fansense           ← fixed windows: from scratch vs fine-tuned
│   ├── 28_csi_bert2_fansense          ← CSI-BERT2 on our data
│   ├── 28b–28j                        ← Kowshik's residual-CNN series (28f = his main model, 28g = Pratham held out)
│   ├── 29_cnn_lstm_fansense_personal  ← event-centred windows, leave-one-person-out, calibration
│   ├── 30_cnn_lstm_fansense_seeds_bootstrap ← 3 seeds, bootstrap intervals, error analysis
│   └── 31_fansense_person_norm_fusion ← per-person scaling + feature model + fusion (best result)
│
├── src/
│   ├── build_*_dataset.py             ← WiFall, ESP-Fi HAR, CSI-HAR, multi-source, FanSense builders
│   ├── data/                          ← loaders, participant-wise splits, fansense_peak_windows.py, fansense_features.py
│   ├── preprocessing/                 ← decode, clean, normalise, segment, pipeline
│   ├── models/                        ← cnn, lstm, cnn_lstm, resnet, csi_bert2
│   ├── training/                      ← train_model.py (shared loop), fansense_personal.py, fansense_fusion.py
│   └── evaluation/                    ← evaluate_model, threshold_ensemble, fansense_breakdown, bootstrap
│
├── checkpoints/<MODEL>/best_model_<run>.pth   ← trained models (committed)
├── results/<MODEL>/<run>/                     ← metrics, predictions, histories (committed)
├── docs/                              ← pipeline guide, experiment log, SESSION_LOG_<date>_<name>.md, geometry plan
└── tests/                             ← shapes, zero leakage between splits, FanSense dataset, trial recorder
```

Large raw datasets live on the team's shared [Google Drive DataHub](https://drive.google.com/drive/folders/1rY9cJAsugvJGwrNsPHVdO4_zp6qnOgVE?usp=drive_link).

---

## Project status

**Done**
- Leak-free WiFall pipeline; five architectures; transfer learning (2 routes); thresholds and ensembles.
- ESP32-S3 firmware, recorder and audits; 400-recording dataset with four fan settings.
- Zero-shot, fine-tuning, leave-one-person-out, calibration, 3 seeds and bootstrap intervals on our data.
- Notebook 31: per-person scaling, feature model and fusion (fall F1 0.78 with calibration, 0.60 without labels).
- Kowshik's residual-CNN series (28b–28i) and the offline review dashboard.

**Next**
- Test notebook 31, frozen as it is, on a **new person** (the honest confirmation).
- Reduce walking false alarms; event detection so that windows need no hand-picked centre (live use).
- Record the geometry plan (28j, `docs/geometry/`); more people and rooms; check each trial's label.
- Push Kowshik's `outputs/` artifacts for 28f / 28g.

**Session logs** are named `SESSION_LOG_<date>_<name>.md`: model work in [`docs/`](docs/), hardware in
[`hardware/`](hardware/), the review session in [`REVIEW_SESSION_LOG_2026-12-17_Kowshik.md`](REVIEW_SESSION_LOG_2026-12-17_Kowshik.md).

---

## Licence

- **Code, notebooks and documentation:** [MIT](LICENSE).
- **Our recordings** (`data/raw/FanSense/` and files built from them): [CC BY-NC 4.0](LICENSE-DATA.md),
  non-commercial use with credit.
- **Third-party parts keep their own terms:** ESP-CSI firmware (Apache 2.0), CSI-BERT2 code and weights
  (Apache 2.0), ESP-Fi HAR (CC BY 4.0). WiFall and CSI-HAR do not state a licence on their pages; they are used
  for research only and are not redistributed here (`data/external_datasets/` is not in Git). Checkpoints in
  `checkpoints/` were trained on these datasets; check their terms before reusing them.

## Citation

```bibtex
@misc{fansense2026,
  title  = {FanSense: Wi-Fi CSI Fall Detection under Ceiling-Fan Interference},
  author = {Pratham S and Kowshik M and Pradhyumna KA and Muhammed Vaseem Pallikal},
  year   = {2026},
  note   = {B.M.S. College of Engineering, Bengaluru},
  url    = {https://github.com/PrathamSuresh/Fansense}
}
```

## References and acknowledgements

FanSense builds on these public datasets and models; please cite them too. We thank their authors for making
them available.

1. **WiFall** (main benchmark): Z. Zhao, Z. Cai, T. Chen, X. Li, H. Li, Q. Chen and G. Zhu, "KNN-MMD: Cross Domain
   Wireless Sensing via Local Distribution Alignment," *IEEE Transactions on Mobile Computing*, 2025.
   DOI: [10.1109/TMC.2025.3644902](https://doi.org/10.1109/TMC.2025.3644902), arXiv:
   [2412.04783](https://arxiv.org/abs/2412.04783). Code and data:
   [github.com/RS2002/KNN-MMD](https://github.com/RS2002/KNN-MMD),
   [huggingface.co/datasets/RS2002/WiFall](https://huggingface.co/datasets/RS2002/WiFall).
2. **ESP-Fi HAR** (pretraining, CC BY 4.0): Z. Wen, Y. Ruan, X. Wang, J. Zhou, H. Gao and T. Li, "ESP-Fi HAR: A
   low-power WiFi CSI dataset for Ad-Hoc IoT human activity recognition," *Ad Hoc Networks*, vol. 186,
   p. 104192, 2026. Data: [github.com/AutoSmartGroup/ESP-Fi-HAR](https://github.com/AutoSmartGroup/ESP-Fi-HAR).
3. **CSI-HAR** (pretraining): P. Fard Moshiri, R. Shahbazian, M. Nabati and S. A. Ghorashi, "A CSI-Based Human
   Activity Recognition Using Deep Learning," *Sensors*, vol. 21, no. 21, p. 7225, 2021.
   DOI: [10.3390/s21217225](https://doi.org/10.3390/s21217225).
4. **CSI-BERT2** (Apache 2.0): Z. Zhao, F. Meng, Z. Lyu, H. Li, X. Li and G. Zhu, "CSI-BERT2: A BERT-inspired
   Framework for Efficient CSI Prediction and Classification in Wireless Communication and Sensing,"
   *IEEE Transactions on Mobile Computing*, 2025. DOI: [10.1109/TMC.2025.3640420](https://doi.org/10.1109/TMC.2025.3640420).
   Model: [huggingface.co/RS2002/CSI-BERT2](https://huggingface.co/RS2002/CSI-BERT2), code:
   [github.com/RS2002/CSI-BERT2](https://github.com/RS2002/CSI-BERT2).
5. **ResNet:** K. He, X. Zhang, S. Ren and J. Sun, "Deep Residual Learning for Image Recognition," *CVPR*, 2016,
   pp. 770–778. Our ResNet-18 follows the backbone used in KNN-MMD [1]; it is our own implementation.
6. **ESP-CSI** (firmware base, Apache 2.0): Espressif Systems,
   [github.com/espressif/esp-csi](https://github.com/espressif/esp-csi).
