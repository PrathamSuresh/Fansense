# FanSense session log: 16 Dec 2026 (evening, ~10 pm – midnight)

**Author:** Pratham S (Pratham Suresh).

Model-side session: first training runs on our own FanSense recordings. Results per run are in [EXPERIMENT_LOG.md](EXPERIMENT_LOG.md), section 11.

## 1. Dataset complete

- Pulled `bfde2f4` "Complete dataset" (Kowshik) and `960e1aa` "Add Vaseem December 15 fall recordings". The first pull was missing Vaseem's fall / fan medium and fan high trials (10 recordings); the second commit added them.
- Checked: all **400** recordings in `data/raw/FanSense/trial_manifest.csv` have their raw CSV and converted export; exactly 5 trials for each of the 80 person × activity × fan combinations; packet counts agree between raw file, export and manifest (283–309 packets each, 120,124 in total).
- Note: `git status` said "up to date" before the pull because it compares with the local copy of `origin/main`, which only updates on `git fetch` / `git pull`. Run `git fetch` first to see new work.

## 2. All recordings approved

- `build_fansense_dataset.py` only uses trials whose manifest `review_status` is `approved`; all 400 were `pending_review`.
- Pratham decided to approve all 400 without a per-trial check of the activity. All 400 rows changed to `approved`; `--check-only` now includes 400 of 400.
- **For the report:** labels are the activity each person was asked to do; nobody checked afterwards that every trial was done as instructed.
- `data/raw/` is in `.gitignore`, so `git add` on the manifest prints a warning, but the file is already tracked and is staged anyway.

## 3. Datasets built (same settings as WiFall)

- `data/processed/FanSense_training` (`--mode training`): 100-packet windows, stride 50, z-score fitted on training people. Split by person: **Kowshik + Vaseem train (935 windows), Prady val (459), Pratham test (473)**. About 20% of windows are falls (WiFall binary was ~50%), handled with class weights.
- `data/processed/FanSense_eval_wifallnorm` (`--mode evaluation --normalizer data/processed/WiFall/normalization_stats.npz`): all 1,867 windows with WiFall's normalisation, for zero-shot testing.
- Both folders are git-ignored like the other processed data; rebuild with the commands above (about 2–3 min each).

## 4. Plan agreed

Two models (CNN-LSTM, the best fall recall on WiFall; CSI-BERT2, the best balance), three conditions each, all tested on the same person (Pratham):
- **Zero-shot:** WiFall-trained model, no training on FanSense.
- **From scratch:** random weights, trained only on FanSense.
- **Fine-tuned:** WiFall weights, then trained on FanSense.

Later: leave-one-person-out for the final numbers. ResNet-18, plain CNN and LSTM left out.

## 5. New files

- `notebooks/26_fansense_zero_shot.ipynb`: both WiFall models on all FanSense windows; scores for all people and for Pratham, per person, per fan setting, and share of each activity predicted as fall.
- `notebooks/27_cnn_lstm_fansense.ipynb`: CNN-LSTM, A from scratch (lr 1e-3) and B fine-tuned from `binary_run1` (lr 1e-4); same settings as CL3; summary table against zero-shot.
- `notebooks/28_csi_bert2_fansense.ipynb`: CSI-BERT2, A from scratch (random weights) and B fine-tuned from WiFall `binary_run1`; same optimiser as notebook 23. **Not run yet.**
- `src/evaluation/fansense_breakdown.py`: helper for notebooks 26–28 (predictions, fall scores, breakdown by person and fan setting, activity share flagged as fall). New file; no existing code changed.
- Results: `results/CNN_LSTM/fansense_zeroshot/`, `fansense_scratch_run1/`, `fansense_ft_run1/`, `results/CNN_LSTM/fansense_summary.csv`, `results/CSI_BERT2/fansense_zeroshot/`, `results/zeroshot_fansense_summary.csv`. Checkpoints `checkpoints/CNN_LSTM/best_model_fansense_scratch_run1.pth` and `best_model_fansense_ft_run1.pth`.
- Notebooks 26 and 27 were run in a Linux workspace on a copy of the data, so printed paths start with `/sessions/...`. Re-running them in VS Code on the laptop gives the same numbers with local paths.

## 6. Results (test person Pratham, 473 windows, 97 falls)

| Model | Condition | Fall recall | Fall precision | Fall F1 | False alarm rate |
|---|---|---|---|---|---|
| CNN-LSTM | zero-shot | 0.00 | – | 0.00 | 0.00 |
| CNN-LSTM | from scratch | 0.11 | 1.00 | 0.20 | 0.00 |
| CNN-LSTM | fine-tuned from WiFall | 0.10 | 0.36 | 0.16 | 0.05 |
| CSI-BERT2 | zero-shot | 0.08 | 0.28 | 0.13 | 0.06 |

On WiFall the same CNN-LSTM catches 0.92 of falls. Here, every version misses almost all falls. Both trained CNN-LSTMs memorise the training people (train accuracy ~0.97) and predict almost no falls on Prady (validation).

## 7. Why: the falls barely show in our CSI

- In WiFall, fall windows have the largest packet-to-packet change of all activities (0.46 vs 0.27–0.41). In FanSense they have the smallest (0.22 vs 0.22–0.25): all five activities look almost the same.
- Even the most active window of each fall trial is no more active than an average non-fall window for the training people (Kowshik + Vaseem: 0.238 vs 0.236). For Prady and Pratham the fall stands out a little (0.294 / 0.340 vs ~0.25).
- The fall usually peaks around packet 120–160 of ~300, so in each 3 s fall trial only 1–2 of the 4–5 windows contain the fall; the rest show standing or lying still but are labelled "fall".
- So the models have nothing reliable to learn; differences between people are bigger than between activities.

## 8. Next steps (to decide as a team)

1. **Check the recording setup before more training.** Where were the router, the ESP32 and the person? A fall should happen between and close to the router–ESP32 line. Compare Kowshik / Vaseem sessions (weak signal) with Prady / Pratham (a bit stronger); the channel also changed (Kowshik on channel 8, others mostly 9).
2. **Plot a few fall and sit trials per person** (amplitude over time) to see whether the fall is visible at all.
3. **Label only the window(s) that contain the fall**, or use one window centred on the most active part of each trial, instead of labelling all 4–5 windows "fall".
4. Leave-one-person-out to see whether any person's falls can be detected.
5. Run notebook 28 (CSI-BERT2) only after 1–3; it takes hours on the laptop CPU (use Colab / college GPUs).

## 9. Is there any usable signal? Yes, within each person (11:45 pm)

No new recordings are possible soon, so we checked whether falls can be detected at all from the existing 400 trials. One sample per trial (the whole 3 s), simple hand-made features (motion level, peak motion and where it happens, change in signal level from start to end, etc.), random forest / logistic regression. Diagnostic only, not part of the main model comparison.

- **Across people** (train on 3, test on the 4th): fall vs not-fall AUC Kowshik 0.47–0.60, Pratham 0.54–0.61 (chance), Prady 0.69–0.89, Vaseem 0.66–0.86.
- **Within each person** (5-fold cross-validation over that person's own trials): AUC **Kowshik 0.81, Prady 0.83, Pratham 0.88, Vaseem 0.95**.
- Conclusion: the falls *are* in the data, but they look different for each person / session, and 2–3 training people are not enough to generalise to a new person. The deep models' failure is a cross-person problem, not "no signal".
- Per-fan AUCs vary a lot (0.59–1.00) but each is based on only 5 fall trials, so they are not reliable yet.

**Proposed way forward with the existing data:** keep the cross-person result as an honest finding (domain gap), and add a **personalised / few-shot** setting: train on the other people plus a few trials of the target person, test on that person's remaining trials (split by trial, never by window). Also try labelling only the window that contains the fall.

## 10. Notebook 29: event-centred windows + leave-one-person-out + fan-off calibration (12–12:30 am, 17 Dec)

**New files:** `notebooks/29_cnn_lstm_fansense_personal.ipynb`, `src/data/fansense_peak_windows.py`, `src/training/fansense_personal.py` (new files only; nothing existing changed). Results `results/CNN_LSTM/fansense_personal_run1/` (`overall.csv`, `per_person.csv`, `test_predictions.csv`, `histories/`), 16 checkpoints `checkpoints/CNN_LSTM/best_model_fansense_personal_run1_<condition>_<person>.pth`. Decoded recordings cached in `data/processed/FanSense_amplitude/recordings.pkl` (git-ignored). The notebook loads the saved checkpoints; set `RETRAIN = True` to retrain all 16 (~10 min).

**What changed from notebook 27** (model and training settings unchanged from CNN-LSTM `binary_run1`):
- One 100-packet window per trial, centred on its most active moment (same rule for every activity); training also uses ±10 / ±20-packet shifts.
- Each window's per-subcarrier average removed, so absolute signal level (which could identify a recording block) is not available.
- Leave-one-person-out. Test = test person's fan-on trials (low/medium/high, 75 trials, 15 falls). Calibration = their fan-off trials (25, 5 falls), only in "personal" conditions. Train = other people's trials 1–4. Validation = other people's trial 5: no test-person data used to choose checkpoints.

**Two earlier versions were discarded on the way** (not reported as results):
- Calibration trial 1 / validation trial 2 / test trials 3–5 of the same person: test AUC 0.98, but calibration and test trials came from the same recording blocks.
- Validation on the test person's fan-low trials: recall ~0.9 even without calibration, but the checkpoint was being chosen with test-person data. With validation on other people (final version) the same conditions drop a lot, so that number was optimistic.

**Results, all 4 test people together (300 test trials, 60 falls):**

| Condition | Fall recall | Fall precision | Fall F1 | False alarm rate | AUC |
|---|---|---|---|---|---|
| Other people only, from scratch | 0.38 | 0.68 | 0.49 | 0.05 | 0.83 |
| Other people only, from WiFall | 0.42 | 0.37 | 0.39 | 0.18 | 0.75 |
| **+ fan-off calibration, from scratch** | **0.68** | **0.72** | **0.70** | **0.07** | **0.90** |
| + fan-off calibration, from WiFall | 0.65 | 0.54 | 0.59 | 0.14 | 0.88 |

- Per test person (fall F1, best condition personal_scratch): Kowshik 0.52, Prady 0.88, Pratham 0.80, Vaseem 0.48.
- **By fan setting** (personal_scratch, calibrated with fan off): fall recall **0.95 at low, 0.50 at medium, 0.60 at high**; false alarm rate 0.05 / 0.05 / 0.10. Only 20 falls per fan setting, but it matches the project's question: a stronger fan makes falls harder to detect.
- **Starting from WiFall weights did not help** on our data (worse than from scratch in both settings).
- Main false alarms: walking (0.13 in personal_scratch).

**Caveats for the report:** one seed; 15 test falls per person; the event-centring uses the trial's most active moment, which a live system would get from a motion detector or a sliding window; labels not checked trial by trial.

## 11. Ideas borrowed from Punarvaani: seeds, bootstrap intervals, licence, README (12:15–1 am, 17 Dec)

We compared our repository with another class project (Punarvaani, Hindi lip reading, a fork of the published VALLR code). Their strengths we adopted: repeated seeds, bootstrap confidence intervals, paired comparisons, error analysis, a licence and a more readable README.

**Notebook 30** (`notebooks/30_cnn_lstm_fansense_seeds_bootstrap.ipynb`, helper `src/evaluation/bootstrap.py`, new files): notebook 29's 16 models retrained with seeds 7 and 123 (48 models in total; checkpoints `best_model_fansense_personal_seed7_*` / `_seed123_*`, results in `results/CNN_LSTM/fansense_personal_seed7/`, `_seed123/`, summary tables in `results/CNN_LSTM/fansense_personal_seeds/`). The 300 test trials are resampled 2,000 times within each person; seeds are averaged inside each resample.

| Condition (mean ± seed spread [95% interval]) | Fall recall | Fall F1 | False alarm rate |
|---|---|---|---|
| Other people only, scratch | 0.40 ± 0.04 [0.31, 0.49] | 0.43 ± 0.06 [0.34, 0.51] | 0.12 ± 0.06 [0.09, 0.15] |
| Other people only, from WiFall | 0.47 ± 0.05 [0.35, 0.59] | 0.42 ± 0.02 [0.32, 0.51] | 0.19 ± 0.01 [0.15, 0.24] |
| **+ fan-off calibration, scratch** | **0.74 ± 0.05 [0.64, 0.84]** | **0.67 ± 0.03 [0.58, 0.75]** | **0.12 ± 0.04 [0.09, 0.15]** |
| + calibration, from WiFall | 0.68 ± 0.02 [0.57, 0.79] | 0.63 ± 0.03 [0.53, 0.71] | 0.12 ± 0.02 [0.08, 0.16] |

- Calibration: +0.25 F1 [0.18, 0.32], better in 100% of resamples (also with WiFall weights: +0.21 [0.12, 0.30]).
- WiFall weights: no gain (−0.05 F1 [−0.12, +0.02] with calibration; +0.07 false alarms [0.04, 0.10] without).
- Fan (calibrated, scratch): recall low 0.95 [0.90, 1.00] · medium 0.62 [0.44, 0.78] · high 0.67 [0.47, 0.84]. The low-fan interval does not overlap the medium one.
- Per person F1 (calibrated, scratch): Kowshik 0.60, Prady 0.83, Pratham 0.74, Vaseem 0.45 (wide intervals).
- Single runs vary a lot between seeds (e.g. Kowshik, other people only: recall 0.13 / 0.67 / 0.93), so notebook 29's single-seed numbers (F1 0.70) should not be quoted alone; quote notebook 30.

**Licence (team decision):** code, notebooks and docs under **MIT** (`LICENSE`); our recordings in `data/raw/FanSense/` and files built from them under **CC BY-NC 4.0** (`LICENSE-DATA.md`). Third-party parts keep their terms (ESP-CSI firmware and CSI-BERT2 Apache 2.0, ESP-Fi HAR CC BY 4.0). WiFall and CSI-HAR state no licence on their pages; they are not redistributed.

**README rewritten** in the style of Punarvaani's: badges, highlights table, pipeline diagram, one section per phase (WiFall, transfer learning, hardware, own data with notebook 30's intervals), quickstart, updated repository tree, licence, citation (BibTeX) and references (ESP-CSI added). The old hardware status (CSI stalls of 4 Dec) was out of date and is replaced by the finished 400-recording setup. Step-by-step details that were in the old README remain in `docs/PIPELINE_GUIDE.md`, `docs/BUILD_WIFALL_DATASET_GUIDE.md` and `hardware/README.md`.
