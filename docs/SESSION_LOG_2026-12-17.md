# FanSense session log: 17 Dec 2026 (night, ~9:30 pm – 11:45 pm)

**Author:** Pratham S (Pratham Suresh).

Model-side session. Kowshik's review dashboard explained and extended; new method (notebook 31) that clearly improves detection on a new person; author lines added to earlier logs.

## 1. Kowshik's review dashboard (commit `5c0555a`, 17 Dec 11:55 am)

- Lives in `review/dashboard/` (`index.html`, `dashboard.js`, `demo_data.js`, `styles.css`). Open with `Launch_FanSense_Review.cmd` or by double-clicking `review/dashboard/index.html`. Offline: all data is baked into `demo_data.js` by `review/export_demo.py`.
- Its three headline cards:
  - **12 of 15 falls caught** (seen people, held-out recording blocks): `review/seen_split.py`, results in `results/fansense_review_seen/`. In the repo.
  - **47 of 60** (28f, held-out-person folds of Kowshik/Prady/Vaseem) and **0 of 20** (28g, Pratham as an unseen person): from Kowshik's notebooks **28c–28i** and an `outputs/` folder that are **not in the repo**, so these two cannot be re-run or checked from the repo yet. His "28f" is a small residual CNN, not our notebook 28 (CSI-BERT2).
- His own log notes that the 47/60 threshold was chosen on the same held-out scores, and that the 12/15 split shares recording sessions with training.
- After `git pull`, all of `review/` showed as modified on Windows: line endings only (no content change).
- **Ask Kowshik** to push notebooks 28c–28i and `outputs/model_improvement_28*`.

## 2. Why "0 of 20" on Pratham is not "no signal"

- Notebook 30 (our CNN-LSTM, no calibration) already got fall F1 0.59 on Pratham (best of the four), and 0.74 with calibration. Within Pratham's own trials falls separate well (16 Dec: AUC 0.88).
- Likely causes in 28g: falls look different per person (features trained on the others score at chance on Pratham), different session/channel, and the 28g refit had no validation and reused a threshold tuned on the others. Its AP on Pratham (0.315 vs 0.20 chance) shows the ranking itself is weak, not only the threshold.

## 3. Dashboard additions (Kowshik's cards, numbers and `demo_data.js` unchanged)

- **New file `review/dashboard/nb31_data.js`**, loaded after `demo_data.js`: adds notebook 31's per-recording scores (fused fall probability averaged over the 3 seeds, threshold 0.5) for every unseen person's fan-on trials, as two new evaluation splits: **31 · Unseen person + fan-off calibration** and **31 · Unseen person, no calibration labels**. They work like Kowshik's splits: confusion matrix, threshold slider, comparison table, and a score source on the Recordings page.
- **Overview:** new row "New · notebook 31 on an unseen person": 48 of 60 falls caught with calibration (12 false alarms of 240), 39 of 60 without calibration labels (12 of 240), a bar chart of falls caught by fan speed (low 93%, medium 75%, high 70%), and four key findings.
- **Recordings:** new example **Same fall · notebook 31**: Pratham, fall, fan low, trial 2, the trial Kowshik's dashboard shows as "Missed fall" (28g score 0.00046). Notebook 31 scores it 0.93 (caught).
- **Evaluation:** tables for notebook 31 (with intervals, by fan, by person) and notebook 30.
- Edited: `index.html`, `dashboard.js`, `styles.css`. Kowshik's `review/verify_demo.mjs` was not updated for the new row and splits.

## 4. Notebook 31: person-normalised CNN-LSTM + feature model (fusion)

**New files only:** `notebooks/31_fansense_person_norm_fusion.ipynb`, `src/data/fansense_features.py`, `src/training/fansense_fusion.py`; results in `results/FUSION/fansense_nb31/`, training histories in `results/FUSION/fansense_ppscale/histories/`; 24 checkpoints `checkpoints/CNN_LSTM/best_model_fansense_ppscale_<condition>_<person>_seed<seed>.pth`. The notebook loads the saved checkpoints and feature predictions; `RETRAIN = True` retrains everything (about 1 h on a laptop CPU).

**Same test as notebook 30:** leave-one-person-out, test = the target's 75 fan-on trials (300 trials, 60 falls), seeds 7/42/123, 2,000 bootstrap resamples within person, CNN-LSTM checkpoints chosen on the other people's trial 5.

**What changed:**
1. **Per-person scaling (CNN-LSTM):** each mean-centred window is divided by the per-subcarrier spread of *that person's own* fan-off windows, instead of one scale from the training people. No labels used, so also allowed without calibration (the new person just records a short fan-off session).
2. **Feature model:** 25 hand-made features per trial (motion level/peak/width, level change before/after the peak and start/end, motion spectrum, PCA coherence). Normalisation (none / per-person fan-off), model (logistic regression / extra trees / gradient boosting) and calibration weight (1 / 5) chosen per target by leave-one-person-out over the **other three people only**. Chosen: logistic regression for most folds; per-person normalisation for 3 of 4 people without calibration.
3. **Fusion:** fixed 50/50 average of the two fall probabilities, threshold 0.5 (not tuned).

**Results (mean of 3 seeds [95% interval]):**

| Condition | Fall recall | Fall precision | Fall F1 | False alarm rate | Accuracy | AUC* |
|---|---|---|---|---|---|---|
| No calibration labels, nb 30 | 0.40 [0.31, 0.49] | 0.48 | 0.43 [0.34, 0.51] | 0.12 [0.09, 0.15] | 0.78 | 0.80 |
| No calibration labels, nb 31 CNN-LSTM | 0.51 [0.43, 0.60] | 0.44 | 0.46 [0.37, 0.53] | 0.19 [0.15, 0.22] | 0.75 | 0.81 |
| **No calibration labels, nb 31 fusion** | **0.59 [0.49, 0.70]** | 0.62 | **0.60 [0.50, 0.68]** | 0.11 [0.08, 0.13] | 0.83 | 0.91 |
| Fan-off calibration, nb 30 | 0.74 [0.64, 0.84] | 0.62 | 0.67 [0.58, 0.75] | 0.12 [0.09, 0.15] | 0.85 | 0.90 |
| Fan-off calibration, nb 31 CNN-LSTM | 0.80 [0.72, 0.87] | 0.68 | 0.73 [0.65, 0.80] | 0.10 [0.07, 0.13] | 0.88 | 0.95 |
| **Fan-off calibration, nb 31 fusion** | **0.79 [0.70, 0.88]** | **0.77** | **0.78 [0.70, 0.85]** | **0.06 [0.03, 0.09]** | **0.91** | 0.94 |

*AUC of the probability averaged over seeds.

- **Paired vs notebook 30:** fusion fall F1 +0.11 [0.06, 0.16] with calibration, +0.17 [0.10, 0.24] without calibration labels, both better in 100% of resamples. False alarms with calibration −0.06 [−0.08, −0.04]. Per-person scaling alone: +0.06 F1 with calibration (98.5% of resamples); without calibration it raises recall but also false alarms, and the feature model is what fixes that.
- **Averaging the 3 seeds' probabilities** (one ensemble instead of the mean of 3 runs) gives fusion F1 0.80 with calibration and 0.70 without; quote the seed-mean numbers above as the main result.
- **By fan (fusion, calibrated):** recall low 0.93, medium 0.75, high 0.70; false alarms 0.05 / 0.05 / 0.08. Still the "stronger fan = harder" pattern.
- **By person (fall F1, calibrated, nb 30 → nb 31 fusion):** Kowshik 0.60 → 0.89, Prady 0.83 → 0.91, Pratham 0.74 → 0.72, Vaseem 0.45 → 0.58.
- **False alarms by activity (fusion, calibrated):** walk 0.21, stand 0.02, jump 0.00, sit 0.00. Walking is the remaining problem; sit-vs-fall confusion (the big WiFall problem) is gone here.

**Side ablation, not used:** repeating the calibration trials 5× and averaging 3 test crops (CNN-LSTM only): F1 0.75, false alarms 0.05, recall 0.73 (vs 0.73 / 0.10 / 0.80). It was run after the main variants, so it is not adopted; worth testing properly later.

**Checks:** reproduced notebook 30's numbers exactly from its saved predictions; the repo code (`fansense_fusion.py`, `fansense_features.py`) reproduces the experiment's predictions to within 1e-7; checkpoint hashes match after copying to the laptop. Notebook 31 was run in a Linux workspace on a copy of the data, so printed paths start with `/work/FanSense`; re-running on the laptop gives the same numbers.

**Caveats for the report:** (1) the method was developed on these same 4 people after seeing notebook 30, so despite choosing feature settings without the test person, some optimism from method development remains; a new person under a frozen protocol is needed to confirm. (2) 15 test falls per person, wide per-person intervals. (3) Trials are cut around their most active moment; a live system needs a motion trigger. (4) Labels are the instructed activity, not checked trial by trial. (5) "No calibration labels" still uses the new person's unlabelled fan-off recordings.

## 5. Logs

- Added "**Author:** Pratham S (Pratham Suresh)." to `docs/SESSION_LOG_2026-12-02_03.md`, `docs/SESSION_LOG_2026-12-04_05.md`, `docs/SESSION_LOG_2026-12-16.md`, and "**Maintained by:** Pratham S" to `docs/EXPERIMENT_LOG.md` (git history: Pratham is the only author of these). Same lines added to the Project copies. Kowshik's logs (`docs/log_session_*`, `hardware/SESSION_LOG_*`, `REVIEW_SESSION_LOG.md`) left unchanged.

## 6. Next

1. Commit and push the new files, dashboard and logs.
2. Ask Kowshik to push notebooks 28c–28i and their `outputs/`.
3. README / EXPERIMENT_LOG: add notebook 31 to the results.
4. Test notebook 31's method, frozen as it is, on a new person (even 1–2 people, a few fan-off + fan-on trials).
5. Walking false alarms: look at the 21% of walk trials flagged; try the calibration-repeat + test-crop averaging properly (chosen on validation).
