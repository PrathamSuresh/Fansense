# FanSense

### Wi-Fi CSI-Based Contactless Human Activity Recognition and Fall Detection

**Developed by:**

- Pratham S
- Pradhyumna KA
- Kowshik Mukkara
- Muhammed Vaseem Pallikal

**Department of Computer Science and Engineering (Data Science)**  
**BMS College of Engineering**

FanSense is a contactless human activity recognition and fall detection system that uses Wi-Fi Channel State Information (CSI) to identify human activities without requiring cameras or wearable devices.

The system uses two ESP32 boards to transmit and receive Wi-Fi signals. Changes in received CSI measurements caused by human movement are processed using signal-processing and machine-learning techniques to recognise activities and detect potential falls.

Our research also investigates the effect of environmental interference, particularly ceiling fans, on Wi-Fi CSI-based activity recognition.

---

## Project Objectives

- Develop a Wi-Fi CSI-based human activity recognition system.
- Detect falls (binary: fall vs not-fall) from Wi-Fi CSI, with everyday activities such as walking, sitting, standing and jumping treated as not-fall.
- Investigate the effect of ceiling fans on CSI measurements.
- Develop and compare machine-learning and deep-learning architectures.
- Evaluate model generalisation across different environments.
- Implement a contactless monitoring dashboard for displaying activity predictions and alerts.

---

## Technology Stack

| Component | Technology |
|---|---|
| Hardware | 2 × ESP32 boards |
| Firmware | ESP-IDF |
| CSI Collection | Espressif ESP-CSI |
| Programming | Python |
| Data Processing | NumPy, Pandas, SciPy |
| Visualisation | Matplotlib |
| Machine Learning | Scikit-learn |
| Deep Learning | PyTorch |
| Dashboard | Streamlit |
| Database | SQLite |
| Version Control | Git and GitHub |
| Experiment Environment | Google Colab |

---

## Project Architecture

The planned development pipeline consists of:

1. Wi-Fi signal transmission and CSI collection.
2. CSI data acquisition using ESP32.
3. Signal preprocessing, decoding and cleaning.
4. CSI segmentation and feature normalisation.
5. Fall detection (fall vs not-fall) using machine-learning and deep-learning models.
7. Environmental robustness and cross-room experiments.
8. Dashboard integration and monitoring.

---

## Deep Learning Models

We are developing and comparing three deep-learning architectures for Wi-Fi CSI-based fall detection. Every model is a binary classifier: **0 = not fall, 1 = fall**.

| Architecture | Description |
|---|---|
| CNN | Extracts spatial and local patterns from CSI sequences. |
| LSTM | Learns temporal dependencies in CSI measurements. |
| CNN-LSTM | Combines CNN-based feature extraction with LSTM-based temporal learning. |

All three architectures use the same preprocessed dataset, training/validation/test splits and evaluation protocol.

### Evaluation Metrics

Models are evaluated using:

- **Fall recall** (share of real falls caught; missing a fall is the worst error)
- **Fall precision** and **false alarm rate** (share of not-fall windows wrongly flagged as a fall)
- Fall F1 and macro F1-score
- Confusion matrix
- Accuracy (reported, but not used to pick models: about half the windows are falls, so always predicting "fall" already scores about 50%)

---

## Dataset and Data Storage

FanSense uses the WiFall dataset as its primary dataset for initial model development and benchmarking.

WiFall records five activities (fall, jump, sit, stand, walk). FanSense maps them to two classes:

| Class | Label | WiFall activities |
|---|---:|---|
| Not fall | 0 | jump, sit, stand, walk |
| Fall | 1 | fall |

The original activity of every window is kept in `window_metadata_<split>.csv`, so false alarms can still be broken down by activity.

### Shared Google Drive DataHub

Large datasets, original sensor recordings, processed datasets, trained model checkpoints and experiment results are maintained separately in our shared Google Drive DataHub.

**[Access the FanSense DataHub](https://drive.google.com/drive/folders/1rY9cJAsugvJGwrNsPHVdO4_zp6qnOgVE?usp=drive_link)**

The DataHub contains:

- External datasets
- Original sensor recordings
- Processed datasets
- Model checkpoints
- Experiment results
- Team documentation

GitHub is used for source code, notebooks, firmware and code-related documentation.

Google Drive is used for large datasets, model checkpoints and experimental outputs.

---

## Repository Structure

```text
FanSense/
│
├── data/
│   ├── external_datasets/
│   ├── processed/
│   └── raw/
│
├── checkpoints/                  ← trained models, checkpoints/<MODEL>/best_model_<run>.pth
│
├── docs/
│   ├── PIPELINE_GUIDE.md             ← start here: how everything connects
│   ├── BUILD_WIFALL_DATASET_GUIDE.md ← how the dataset build works (incl. --id2-mode)
│   ├── EXPERIMENT_LOG.md             ← every run, per model, with results and conclusions
│   ├── TEAM_HANDBOOK.md
│   ├── LLM_CONTEXT.md                ← paste into ChatGPT/Claude for help
│   └── progress_cnn_cnnlstm.md       ← 5-class history (superseded)
│
├── hardware/
│
├── notebooks/
│   ├── 01_dataset_exploration.ipynb
│   ├── 02_data_processing.ipynb
│   ├── 03_model_training.ipynb
│   ├── 04_model_evaluation.ipynb
│   ├── 05_fan_interference.ipynb
│   ├── 06_cross_room_testing.ipynb
│   ├── 07_cnn_evaluate.ipynb         ← CNN
│   ├── 08_lstm_evaluate.ipynb        ← LSTM
│   └── 09_cnn_lstm.evaluate.ipynb    ← CNN-LSTM
│
├── results/                      ← results/<MODEL>/<run>/: metrics, predictions, history
│
├── src/
│   ├── build_wifall_dataset.py   ← builds data/processed/WiFall from the raw data
│   ├── data/
│   │   ├── load_wifall.py
│   │   ├── split_dataset.py
│   │   └── processed_dataset.py
│   │
│   ├── evaluation/
│   │   ├── benchmark.py
│   │   └── evaluate_model.py
│   │
│   ├── models/
│   │   ├── cnn.py
│   │   ├── lstm.py
│   │   └── cnn_lstm.py
│   │
│   ├── preprocessing/
│   │   ├── decode_csi.py
│   │   ├── clean_csi.py
│   │   ├── normalize.py
│   │   ├── segment.py
│   │   └── pipeline.py
│   │
│   └── training/
│       └── train_model.py
│
├── tests/
│
├── requirements.txt
├── .gitignore
└── README.md
```

*Datasets (`data/`) are not in GitHub; the raw WiFall data is on the shared DataHub and everyone builds the processed data locally. Trained checkpoints (each under 1 MB) and results **are** committed.*

## Phase 1: Leak-Free WiFall Baseline

Run the single end-to-end preprocessing entry point:

```bash
python src/build_wifall_dataset.py
```

The pipeline assigns complete participants and complete raw recordings to
exactly one split: `train`, `val`, or `held_out_test`. It asserts that there is
no participant or recording overlap between every pair of splits before saving
processed arrays. The split is 6 / 2 / 2 participants, giving 2866 / 230 / 231
windows (about 50% falls in each split).

Normalization mean/std parameters are fitted only from `train` data. The
`val` and `held_out_test` arrays are transformed using those train-fitted
parameters.

Generated outputs under `data/processed/WiFall/` include:

- `X_train.npy`, `X_val.npy`, `X_held_out_test.npy`
- `y_train_encoded.npy`, `y_val_encoded.npy`, `y_held_out_test_encoded.npy`
- `normalization_stats.npz`
- `label_map.json` (`{"not_fall": 0, "fall": 1}`)
- `window_metadata_train.csv`, `window_metadata_val.csv`, `window_metadata_held_out_test.csv` (participant, recording and original activity for each window, in the same order as `X`/`y`)
- `recording_metadata.csv`
- `participant_metadata.csv`
- `class_distribution.csv`

Participant ID2 recorded 640 of the 928 recordings. `--id2-mode cap` or
`--id2-mode drop` limit ID2 in training only and save to their own folders
(`WiFall_id2cap`, `WiFall_id2drop`). We tested `cap` and it did not help, so the
default (`all`) is what everyone uses. Full details:
[docs/BUILD_WIFALL_DATASET_GUIDE.md](docs/BUILD_WIFALL_DATASET_GUIDE.md).

Synthetic tensors belong only in [tests/test_smoke_shapes.py](tests/test_smoke_shapes.py)
and must not be presented as real model results.

---

## Development Environment

Each team member trains their assigned model locally (VS Code + a `.venv`) or in Google Colab.

### Getting Started

1. Clone the FanSense GitHub repository and install the dependencies: `pip install -r requirements.txt`.
2. Copy the raw WiFall folders `ID0`–`ID9` from the shared DataHub (`02_External_Datasets/WiFall`) into `data/external_datasets/WiFall/`.
3. Build the dataset: `python src/build_wifall_dataset.py` (check it prints 2866 / 230 / 231 windows).
4. Open your model's notebook (`07` CNN, `08` LSTM, `09` CNN-LSTM) and run it. Each run saves to `checkpoints/<MODEL>/` and `results/<MODEL>/<run>/`.
5. Add the run to `docs/EXPERIMENT_LOG.md`, then commit your notebook, checkpoint, results and log entry, and push.

See [docs/PIPELINE_GUIDE.md](docs/PIPELINE_GUIDE.md) for the full walkthrough.

The shared training, evaluation and benchmarking modules ensure that all architectures follow a common experimental pipeline.

---

## Team

FanSense is being developed collaboratively by a team of four engineering students.

The project follows a collaborative development approach, with responsibilities divided across data processing, infrastructure, deep-learning architecture development, experimentation and hardware integration.

---

## Project Status

**Current Phase: Deep Learning Model Development**

Completed:

- WiFall dataset exploration.
- CSI decoding and data validation.
- Data preprocessing and segmentation.
- Participant-level training, validation and test splitting (6 / 2 / 2 people).
- Switch from 5-class activity recognition to binary fall detection (29 Nov 2026).
- Feature normalisation.
- PyTorch Dataset and DataLoader implementation.
- Unified deep-learning training engine.
- Model evaluation engine.
- Model benchmarking engine (its result paths need updating for per-run folders).
- Shared GitHub repository and Google Drive DataHub setup.
- 5-class baselines for CNN, LSTM and CNN-LSTM.
- CNN-LSTM binary fall detector: fall recall 0.92, fall precision 0.73, false alarm rate 0.38 on 2 unseen people.
- Participant ID2 experiment (capping its dominance did not help; all data kept).

In progress:

- CNN and LSTM binary fall detectors.
- Three-model comparison.
- Reducing false alarms from sitting down (e.g. longer windows).
- Leave-one-person-out evaluation.

Results for every run are in [docs/EXPERIMENT_LOG.md](docs/EXPERIMENT_LOG.md).

Planned:

- Ceiling-fan interference experiments.
- Evaluation under different fan speeds.
- Cross-room generalisation.
- ESP32-based CSI data collection.
- Testing on our own hardware.
- Monitoring dashboard development.

---

## Version Control and Collaboration

GitHub is used to manage source code and collaborative development.

All work is committed to the `main` branch. Always `git pull origin main` before starting, add files by name (never `git add .`), and push when a run is done.

Raw and processed datasets stay out of GitHub (`data/raw/`, `data/processed/` and `data/external_datasets/` are in `.gitignore`); the raw WiFall data lives on the shared Google Drive DataHub. Trained checkpoints and experiment results are committed.
