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
6. Transfer learning: pretraining on other Wi-Fi CSI datasets, then fine-tuning on WiFall.
7. Environmental robustness and cross-room experiments.
8. Dashboard integration and monitoring.

---

## Deep Learning Models

We are developing and comparing five deep-learning architectures for Wi-Fi CSI-based fall detection. Every model is a binary classifier: **0 = not fall, 1 = fall**.

| Architecture | Description |
|---|---|
| CNN | Extracts spatial and local patterns from CSI sequences. |
| LSTM | Learns temporal dependencies in CSI measurements. |
| CNN-LSTM | Combines CNN-based feature extraction with LSTM-based temporal learning. |
| ResNet-18 | Treats each window as a 1-channel image (time × subcarriers); deep residual CNN, as used by the WiFall authors [5]. Trained from scratch. |
| CSI-BERT2 | Transformer encoder pretrained on Wi-Fi CSI by the WiFall authors [4], fine-tuned here with a new fall / not-fall head. |

All architectures use the same preprocessed dataset, training/validation/test splits and evaluation protocol.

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
│   ├── NEXT_STEPS.md                 ← what to do next (threshold, reruns, own data)
│   ├── SESSION_LOG_2026-12-02_03.md  ← what was done on 2–3 Dec
│   ├── TEAM_HANDBOOK.md
│   ├── LLM_CONTEXT.md                ← paste into ChatGPT/Claude for help
│   ├── FanSense_Literature_Survey_and_Research_Gap_Analysis.pdf
│   └── progress_cnn_cnnlstm.md       ← 5-class history (superseded)
│
├── hardware/                     ← ESP32-S3 firmware, serial tools and setup guide
│
├── notebooks/
│   ├── 01_dataset_exploration.ipynb
│   ├── 02_data_processing.ipynb
│   ├── 03_model_training.ipynb
│   ├── 04_model_evaluation.ipynb
│   ├── 05_fan_interference.ipynb
│   ├── 06_cross_room_testing.ipynb
│   │
│   │   # WiFall baselines (train from scratch on WiFall)
│   ├── 07_cnn_evaluate.ipynb                          ← CNN
│   ├── 08_lstm_evaluate.ipynb                         ← LSTM
│   ├── 09_cnn_lstm.evaluate.ipynb                     ← CNN-LSTM
│   │
│   │   # Route A: pretrain on ESP-Fi HAR, then fine-tune on WiFall
│   ├── 10_cnn_espfi_pretrain.ipynb
│   ├── 11_lstm_espfi_pretrain.ipynb
│   ├── 12_cnn_lstm_espfi_pretrain.ipynb
│   ├── 13_cnn_transfer_learning.ipynb
│   ├── 14_lstm_transfer_learning.ipynb
│   ├── 15_cnn_lstm_transfer_learning.ipynb
│   │
│   │   # Route B: pretrain on ESP-Fi HAR + CSI-HAR combined, then fine-tune on WiFall
│   ├── 16_cnn_multisource_pretrain.ipynb
│   ├── 17_lstm_multisource_pretrain.ipynb
│   ├── 18_cnn_lstm_multisource_pretrain.ipynb
│   ├── 19_cnn_multisource_transfer_learning.ipynb
│   ├── 20_lstm_multisource_transfer_learning.ipynb
│   ├── 21_cnn_lstm_multisource_transfer_learning.ipynb
│   │
│   │   # Models from the WiFall authors' work
│   ├── 22_resnet18.ipynb                              ← ResNet-18 (from scratch)
│   ├── 23_csi_bert2_finetune.ipynb                    ← CSI-BERT2 (pretrained, fine-tuned)
│   ├── 24_csi_bert2_improved.ipynb                    ← CSI-BERT2: ESP-Fi stage, frozen-head warm-up, low lr, augmentation
│   └── 25_threshold_ensemble.ipynb                    ← thresholds + ensembles of trained models (no retraining)
│
├── results/                      ← results/<MODEL>/<run>/: metrics, predictions, history
│
├── src/
│   ├── build_wifall_dataset.py       ← builds data/processed/WiFall from the raw data
│   ├── build_espfi_dataset.py        ← builds data/processed/ESP_Fi_HAR
│   ├── build_csihar_dataset.py       ← builds data/processed/CSI_HAR
│   ├── build_multisource_pretrain.py ← merges both into data/processed/Pretrain_MultiSource
│   ├── data/
│   │   ├── load_wifall.py
│   │   ├── split_dataset.py
│   │   └── processed_dataset.py
│   │
│   ├── evaluation/
│   │   ├── benchmark.py
│   │   ├── evaluate_model.py
│   │   └── threshold_ensemble.py   ← threshold tuning + ensembles (chosen on validation)
│   │
│   ├── models/
│   │   ├── cnn.py
│   │   ├── lstm.py
│   │   ├── cnn_lstm.py
│   │   ├── resnet.py         ← ResNet-18 (our implementation)
│   │   └── csi_bert2.py      ← CSI-BERT2 wrapper (Apache 2.0, adapted from the authors' code)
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

*Datasets (`data/`) are not in GitHub; the raw WiFall data is on the shared DataHub and everyone builds the processed data locally. Trained checkpoints and results **are** committed (most checkpoints are under 1 MB; ResNet-18 is 45 MB and CSI-BERT2 22 MB).*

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

## Phase 2: Transfer Learning

WiFall is small (2866 training windows), so we also pretrain each model on other
public Wi-Fi CSI datasets and then fine-tune it on WiFall. Every dataset is mapped
to the same binary labels (fall = 1, everything else = 0) and split by participant.

| Dataset | Hardware | Build script | Output folder |
|---|---|---|---|
| ESP-Fi HAR | ESP32 | `python src/build_espfi_dataset.py` | `data/processed/ESP_Fi_HAR` |
| CSI-HAR (Moshiri et al.) | Raspberry Pi 4 (Nexmon) | `python src/build_csihar_dataset.py` | `data/processed/CSI_HAR` |
| Multi-source (both above) | ESP32 + Raspberry Pi | `python src/build_multisource_pretrain.py` (run the two above first) | `data/processed/Pretrain_MultiSource` |

`build_espfi_dataset.py` reads raw data from `data/external_datasets/ESP_Fi_HAR/`
(or `--dataset-dir`). `build_csihar_dataset.py` currently reads from
`~/Desktop/CSI-HAR-Dataset-main/Dataset`, so change `RAW_DIR` at the top of the
script if your copy is somewhere else.

Run order for each route (pretrain first, because the transfer notebook loads the
pretrained checkpoint):

| Route | Pretrain notebooks | Checkpoint created | Fine-tune notebooks |
|---|---|---|---|
| A: ESP-Fi only | `10` CNN, `11` LSTM, `12` CNN-LSTM | `best_model_espfi_pretrain_run1.pth` | `13` CNN, `14` LSTM, `15` CNN-LSTM |
| B: Multi-source | `16` CNN, `17` LSTM, `18` CNN-LSTM | `best_model_multisource_pretrain_run1.pth` | `19` CNN, `20` LSTM, `21` CNN-LSTM |

Pretraining scores are measured on the pretraining dataset's own test set, so they
are not comparable with the WiFall results below.

The `results/*_WiFall/zeroshot_csihar/` and `results/*_TL/zeroshot_csihar/` folders hold
zero-shot tests on CSI-HAR (models used without any training on it). The code that
produced them is not in the repository yet.

---

## Results (WiFall held-out test, 2 unseen people, 231 windows)

**Best result so far: an ensemble** (notebook `25`): average the fall probabilities of CSI-BERT2 (weight 0.6),
LSTM (0.2) and LSTM multi-source TL (0.2), and call it a fall at ≥ 0.60. Weights and threshold were chosen on the
validation people only; test was scored once: **accuracy 0.835**, fall recall 0.860, fall precision **0.832**,
fall F1 **0.846**, false alarm rate **0.191** (104 of 121 falls caught, 21 of 110 non-falls flagged).

**Best single models:**

- **CSI-BERT2 `binary_run1`** (notebook `23`, pretrained and fine-tuned): the best balance. Fall F1 **0.825**,
  fall precision **0.779**, accuracy **0.805** and the fewest false alarms (**0.273**), with fall recall 0.876.
- **CNN-LSTM `binary_run1`** (notebook `09`, trained on WiFall only): catches the most falls, fall recall **0.917**
  (111 of 121), but with more false alarms (0.382).

CSI-BERT2 misses 5 more falls than the CNN-LSTM but raises 12 fewer false alarms. Its encoder was pretrained
on WiFall among other data, so it may have seen the test people's CSI (without labels); see the experiment log.

| Model | Run | Fall recall | Fall precision | Fall F1 | False alarm rate | Accuracy |
|---|---|---:|---:|---:|---:|---:|
| **Ensemble** (CSI-BERT2 + LSTM + LSTM multi-src TL, threshold 0.60) | threshold_ensemble_run1 | 0.860 | **0.832** | **0.846** | **0.191** | **0.835** |
| CSI-BERT2 (pretrained) | binary_run1 | 0.876 | 0.779 | 0.825 | 0.273 | 0.805 |
| **CNN-LSTM** | **binary_run1 (baseline)** | **0.917** | 0.725 | 0.810 | 0.382 | 0.775 |
| CNN-LSTM | tl_multisource_to_wifall_run1 | 0.843 | 0.750 | 0.794 | 0.309 | 0.771 |
| CNN-LSTM | tl_espfi_to_wifall_run1 | 0.868 | 0.719 | 0.787 | 0.373 | 0.753 |
| CNN-LSTM | binary_id2cap | 0.727 | 0.727 | 0.727 | 0.300 | 0.714 |
| LSTM | tl_multisource_to_wifall_run1 | 0.868 | 0.745 | 0.802 | 0.327 | 0.775 |
| LSTM | binary_run1 (baseline) | 0.876 | 0.731 | 0.797 | 0.355 | 0.766 |
| LSTM | tl_espfi_to_wifall_run1 | 0.785 | 0.725 | 0.754 | 0.327 | 0.732 |
| CNN | binary_run1 (baseline) | 0.893 | 0.711 | 0.791 | 0.400 | 0.753 |
| CNN | tl_multisource_to_wifall_run1 | 0.818 | 0.717 | 0.764 | 0.355 | 0.736 |
| CNN | tl_espfi_to_wifall_run2 | **0.917** | 0.634 | 0.750 | 0.582 | 0.680 |
| CNN | tl_espfi_to_wifall_run1 | 0.884 | 0.626 | 0.733 | 0.582 | 0.662 |
| ResNet-18 | binary_run1 | 0.802 | 0.729 | 0.764 | 0.327 | 0.740 |

What this shows so far:

- Combining models helps: the validation-chosen ensemble beats every single model on accuracy, F1 and false alarms.
  Changing the threshold of a single model did not help on test.
- Pretrained CSI-BERT2 gives the best single-model balance; the small CNN-LSTM trained only on WiFall still catches
  the most falls.
- A big model trained from scratch doesn't help: ResNet-18 (11.2M parameters) overfits after 3 epochs and is the
  weakest model, with only 6 training people.
- Multi-source pretraining (route B) lowers false alarms for every model (0.31–0.35) for a small loss in fall
  recall. ESP-Fi-only pretraining (route A) did not beat the baselines, and made the CNN much worse
  (false alarm rate 0.58).
- Sitting down is still the main source of false alarms for every model.
- With only 2 test people, rankings can change between runs: seed reruns are planned.

Full details for every run are in [docs/EXPERIMENT_LOG.md](docs/EXPERIMENT_LOG.md).

---

## Development Environment

For ESP32-S3 firmware, live packets and timed captures, see
[hardware/README.md](hardware/README.md). The full 4 December session record is in
[docs/log_session_4th_Dec.md](docs/log_session_4th_Dec.md), with a focused
[hardware handoff](hardware/SESSION_LOG_2026-12-04.md).

Each team member trains their assigned model locally (VS Code + a `.venv`) or in Google Colab.

### Getting Started

1. Clone the FanSense GitHub repository and install the dependencies: `pip install -r requirements.txt`.
2. Copy the raw WiFall folders `ID0`–`ID9` from the shared DataHub (`02_External_Datasets/WiFall`) into `data/external_datasets/WiFall/`.
3. Build the dataset: `python src/build_wifall_dataset.py` (check it prints 2866 / 230 / 231 windows).
4. Open your model's notebook (`07` CNN, `08` LSTM, `09` CNN-LSTM, `22` ResNet-18, `23` CSI-BERT2) and run it. Each run saves to `checkpoints/<MODEL>/` and `results/<MODEL>/<run>/`.
   **Before every new run, give `RUN_NAME` a name that has not been used yet** (e.g. `binary_run2`, then `binary_run3`). Reusing a name overwrites that run's results and checkpoint. Notebooks `07`–`09` are set to `binary_run2` so that the `binary_run1` results stay safe.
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
- CNN and LSTM binary fall detectors (fall recall 0.89 and 0.88).
- ESP-Fi HAR and CSI-HAR dataset builders, plus a combined multi-source pretraining set.
- Transfer learning for all three models: ESP-Fi pretraining (notebooks 10–15) and multi-source pretraining (notebooks 16–21).
- ResNet-18 and pretrained CSI-BERT2 on WiFall (notebooks 22 and 23); CSI-BERT2 has the best single-model balance.
- Threshold tuning and ensembles (notebook 25): best ensemble reaches 0.835 test accuracy.
- Zero-shot tests on CSI-HAR.

In progress:

- Three-model comparison write-up.
- Reducing false alarms from sitting down (e.g. longer windows, multi-source pretraining).
- Leave-one-person-out evaluation.
- Improved CSI-BERT2 fine-tuning (notebook 24: ESP-Fi stage, frozen-head warm-up, lower learning rates, augmentation), then ablations and 2–3 seed reruns.

Results for every run are in [docs/EXPERIMENT_LOG.md](docs/EXPERIMENT_LOG.md).

Planned:

- Ceiling-fan interference experiments.
- Evaluation under different fan speeds.
- Cross-room generalisation.
- ESP32-based CSI data collection.
- Testing on our own hardware.
- Monitoring dashboard development.

---

## References and Acknowledgements

FanSense builds on the following public datasets and models. If you use this repository, please cite them too.

### Datasets

1. **WiFall** (main dataset): Z. Zhao, Z. Cai, T. Chen, X. Li, H. Li, Q. Chen and G. Zhu,
   "KNN-MMD: Cross Domain Wireless Sensing via Local Distribution Alignment,"
   *IEEE Transactions on Mobile Computing*, 2025. DOI: [10.1109/TMC.2025.3644902](https://doi.org/10.1109/TMC.2025.3644902),
   arXiv: [2412.04783](https://arxiv.org/abs/2412.04783).
   Code and data: [github.com/RS2002/KNN-MMD](https://github.com/RS2002/KNN-MMD),
   [huggingface.co/datasets/RS2002/WiFall](https://huggingface.co/datasets/RS2002/WiFall).
2. **ESP-Fi HAR** (pretraining, CC BY 4.0): Z. Wen, Y. Ruan, X. Wang, J. Zhou, H. Gao and T. Li,
   "ESP-Fi HAR: A low-power WiFi CSI dataset for Ad-Hoc IoT human activity recognition,"
   *Ad Hoc Networks*, vol. 186, p. 104192, 2026.
   Data: [github.com/AutoSmartGroup/ESP-Fi-HAR](https://github.com/AutoSmartGroup/ESP-Fi-HAR).
3. **CSI-HAR** (pretraining): P. Fard Moshiri, R. Shahbazian, M. Nabati and S. A. Ghorashi,
   "A CSI-Based Human Activity Recognition Using Deep Learning,"
   *Sensors*, vol. 21, no. 21, p. 7225, 2021. DOI: [10.3390/s21217225](https://doi.org/10.3390/s21217225).

### Models

4. **CSI-BERT2** (pretrained model, Apache License 2.0): Z. Zhao, F. Meng, Z. Lyu, H. Li, X. Li and G. Zhu,
   "CSI-BERT2: A BERT-inspired Framework for Efficient CSI Prediction and Classification in
   Wireless Communication and Sensing," *IEEE Transactions on Mobile Computing*, 2025.
   DOI: [10.1109/TMC.2025.3640420](https://doi.org/10.1109/TMC.2025.3640420).
   Model: [huggingface.co/RS2002/CSI-BERT2](https://huggingface.co/RS2002/CSI-BERT2),
   code: [github.com/RS2002/CSI-BERT2](https://github.com/RS2002/CSI-BERT2).
5. **ResNet**: K. He, X. Zhang, S. Ren and J. Sun, "Deep Residual Learning for Image Recognition,"
   *Proc. IEEE Conference on Computer Vision and Pattern Recognition (CVPR)*, 2016, pp. 770–778.
   Our ResNet-18 baseline follows the backbone used by the WiFall authors in KNN-MMD [1];
   it is our own implementation, not a copy of their code.

We thank the authors of these works for making their data and models public.

---

## Version Control and Collaboration

GitHub is used to manage source code and collaborative development.

All work is committed to the `main` branch. Always `git pull origin main` before starting, add files by name (never `git add .`), and push when a run is done.

Raw and processed datasets stay out of GitHub (`data/raw/`, `data/processed/` and `data/external_datasets/` are in `.gitignore`); the raw WiFall data lives on the shared Google Drive DataHub. Trained checkpoints and experiment results are committed.
