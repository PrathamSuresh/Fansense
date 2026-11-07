# FanSense

### Wi-Fi CSI-Based Contactless Human Activity Recognition and Fall Detection

FanSense is a contactless human activity recognition and fall detection system that uses Wi-Fi Channel State Information (CSI) to identify human activities without requiring cameras or wearable devices.

The system uses two ESP32 boards to transmit and receive Wi-Fi signals. Changes in the received CSI measurements caused by human movement are processed using signal-processing and machine-learning techniques to recognise activities and detect potential falls.

## Project Objectives

- Develop a Wi-Fi CSI-based human activity recognition system.
- Detect activities such as walking, sitting, standing and falling.
- Investigate the effect of ceiling fans on CSI measurements.
- Evaluate machine-learning and deep-learning approaches.
- Develop a monitoring dashboard for displaying activity predictions and alerts.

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

## Project Architecture

Our planned development pipeline:

1. Wi-Fi signal transmission and CSI collection.
2. CSI data acquisition using ESP32.
3. Signal preprocessing and cleaning.
4. Human activity classification.
5. Fall detection.
6. Dashboard integration and monitoring.

## Repository Structure

```text
FanSense/
│
├── firmware/
│   └── esp32/
│
├── src/
│   ├── data/
│   ├── preprocessing/
│   ├── models/
│   └── utils/
│
├── notebooks/
│
├── dashboard/
│
├── tests/
│
├── docs/
│
├── requirements.txt
├── .gitignore
└── README.md
```

*The repository structure will evolve as development progresses.*

## Dataset Storage

Large datasets, original sensor recordings, processed datasets and trained model checkpoints are maintained separately in our shared Google Drive.

GitHub is used for source code, firmware, notebooks and code-related documentation.

## Team

FanSense is being developed collaboratively by a team of four engineering students.

## Project Status

Currently in the initial setup and dataset exploration phase.

More implementation details, installation instructions and usage guidelines will be added as development progresses.
