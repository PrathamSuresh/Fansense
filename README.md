# FanSense

### Wi-Fi CSI-Based Contactless Human Activity Recognition and Fall Detection

**Developed by:**

- Pratham S
- Pradhyumna KA
- Kowshik M
- Muhammed Vaseem Pallikal

**Department of Computer Science and Engineering (Data Science)**  
**BMS College of Engineering**

FanSense is a contactless human activity recognition and fall detection system that uses Wi-Fi Channel State Information (CSI) to identify human activities without requiring cameras or wearable devices.

The system uses two ESP32 boards to transmit and receive Wi-Fi signals. Changes in received CSI measurements caused by human movement are processed using signal-processing and machine-learning techniques to recognise activities and detect potential falls.

Our research also investigates the effect of environmental interference, particularly ceiling fans, on Wi-Fi CSI-based activity recognition.

---

## Project Objectives

- Develop a Wi-Fi CSI-based human activity recognition system.
- Detect activities such as walking, sitting, standing, jumping and falling.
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
5. Human activity classification using machine-learning and deep-learning models.
6. Fall detection.
7. Environmental robustness and cross-room experiments.
8. Dashboard integration and monitoring.

---

## Deep Learning Models

We are developing and comparing three deep-learning architectures for Wi-Fi CSI-based human activity recognition.

| Architecture | Description |
|---|---|
| CNN | Extracts spatial and local patterns from CSI sequences. |
| LSTM | Learns temporal dependencies in CSI measurements. |
| CNN-LSTM | Combines CNN-based feature extraction with LSTM-based temporal learning. |

All three architectures use the same preprocessed dataset, training/validation/test splits and evaluation protocol.

### Evaluation Metrics

Models are evaluated using:

- Accuracy
- Precision
- Recall
- Macro F1-score
- Per-class precision and recall
- Confusion matrix
- Fall detection recall

Particular attention is given to fall detection performance and class imbalance.

---

## Dataset and Data Storage

FanSense uses the WiFall dataset as its primary dataset for initial model development and benchmarking.

The preprocessed dataset contains five activity classes:

| Activity | Label |
|---|---:|
| Fall | 0 |
| Jump | 1 |
| Sit | 2 |
| Stand | 3 |
| Walk | 4 |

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
├── docs/
│
├── hardware/
│
├── notebooks/
│   ├── 01_dataset_exploration.ipynb
│   ├── 02_data_preprocessing.ipynb
│   ├── 03_model_training.ipynb
│   ├── 04_model_evaluation.ipynb
│   ├── 05_fan_interference.ipynb
│   ├── 06_cross_room_testing.ipynb
│   ├── 07_cnn_training.ipynb
│   ├── 08_lstm_training.ipynb
│   └── 09_cnn_lstm_training.ipynb
│
├── results/
│
├── src/
│   ├── data/
│   │   ├── load_wifall.py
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
│   │   └── segment.py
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

*Large datasets and generated model artifacts are excluded from GitHub and maintained in the shared DataHub.*

## Phase 1: Leak-Free WiFall Baseline

Run the single end-to-end preprocessing entry point:

```bash
python src/build_wifall_dataset.py
```

The pipeline assigns complete participants and complete raw recordings to
exactly one split: `train`, `val`, or `held_out_test`. It asserts that there is
no participant or recording overlap between every pair of splits before saving
processed arrays.

Normalization mean/std parameters are fitted only from `train` data. The
`val` and `held_out_test` arrays are transformed using those train-fitted
parameters.

Generated outputs under `data/processed/WiFall/` include:

- `X_train.npy`, `X_val.npy`, `X_held_out_test.npy`
- `y_train_encoded.npy`, `y_val_encoded.npy`, `y_held_out_test_encoded.npy`
- `normalization_stats.npz`
- `label_map.json`
- `recording_metadata.csv`
- `participant_metadata.csv`
- `class_distribution.csv`

Synthetic tensors belong only in [tests/test_smoke_shapes.py](tests/test_smoke_shapes.py)
and must not be presented as real model results.

---

## Development Environment

FanSense uses Google Colab for collaborative deep-learning experimentation.

Each team member uses an independent Colab runtime to develop and train their assigned architecture.

### Getting Started

1. Clone the FanSense GitHub repository.
2. Mount the shared Google Drive DataHub.
3. Install the project dependencies using `requirements.txt`.
4. Access the shared preprocessed WiFall dataset.
5. Work on the assigned model architecture and training notebook.
6. Save model checkpoints and experiment results to the corresponding DataHub folders.
7. Push source-code changes to GitHub using individual development branches.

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
- Recording-level training, validation and test splitting.
- Feature normalisation.
- PyTorch Dataset and DataLoader implementation.
- Unified deep-learning training engine.
- Model evaluation engine.
- Model benchmarking engine.
- Shared GitHub repository and Google Drive DataHub setup.

In progress:

- CNN architecture development and training.
- LSTM architecture development and training.
- CNN-LSTM architecture development and training.
- Baseline model comparison.

Planned:

- Ceiling-fan interference experiments.
- Evaluation under different fan speeds.
- Cross-room generalisation.
- Unseen-participant evaluation.
- ESP32-based CSI data collection.
- Testing on our own hardware.
- Monitoring dashboard development.

---

## Version Control and Collaboration

GitHub is used to manage source code and collaborative development.

Team members work on separate development branches and submit pull requests for integration into the main branch.

Large datasets, model checkpoints and experiment results are stored in the shared Google Drive DataHub rather than committed to GitHub.
