# FanSense session log: 4–5 Dec 2026 (night, ~11:50 pm – 1:45 am)

**Author:** Pratham S (Pratham Suresh).

Model-side session. The ESP32-S3 hardware work done earlier on 4 Dec is logged separately in
[SESSION_LOG_2026-12-04_Kowshik.md](SESSION_LOG_2026-12-04_Kowshik.md) and [hardware/SESSION_LOG_2026-12-04_Kowshik.md](../hardware/SESSION_LOG_2026-12-04_Kowshik.md);
a summary of the hardware status is in the README section **Phase 3: Own Hardware Data Collection**.

## 1. Ensemble result verified (notebook 25)

- The ensemble numbers in the README and experiment log were first computed in an earlier session on 3 Dec (~6 am),
  using the saved checkpoints on Pratham's laptop. They were recorded in the docs, but the notebook outputs and
  `results/ENSEMBLE/` were never saved, so the result could not be checked from the repo.
- Pratham ran notebook 25 himself (Run All, no retraining). The result **matches exactly**:
  CSI-BERT2 0.6 + LSTM 0.2 + LSTM multi-source TL 0.2, threshold 0.60, chosen on validation →
  **test accuracy 0.835 · fall recall 0.860 · fall precision 0.832 · fall F1 0.846 · false alarm rate 0.191**
  (104 of 121 falls caught, 21 of 110 non-falls flagged).
- Saved: `results/ENSEMBLE/threshold_ensemble_run1/single_models.csv` and `ensembles.csv`.
- Note for the report: another row in the ensemble table has a lower test false alarm rate (0.109), but it must
  **not** be picked, because that would mean choosing on the test set. Row 0 (best on validation) is the honest answer.

## 2. Notebook 23 outputs saved

- Notebook 23 (CSI-BERT2 `binary_run1`) had last been saved on 2 Dec at 8:48 pm, right after its setup cells.
  Training (until 9:42 pm) and evaluation (9:43 pm) ran afterwards, but the notebook was never saved again, so the
  training log and evaluation output only existed in the open VS Code tab (the white dot on the tab).
- The results files (`metrics.csv`, predictions, checkpoint) were already on disk and unchanged.
- Saved the tab: the notebook now shows the full run (test accuracy 0.805, fall F1 0.825, false alarm rate 0.273).

Committed together as `c0fbb2d` "Save notebook 23 outputs and run notebook 25 (threshold ensemble)".

## 3. Improved CSI-BERT2 (notebook 24, `improved_run1`): worse than the original

- **Settings:** all four changes on at once: ESP-Fi HAR stage first (`USE_ESPFI_STAGE = True`), frozen-encoder
  warm-up (3 epochs), lower learning rates (encoder 1e-5, head 1e-4; notebook 23 used 1e-4 / 5e-4), augmentation.
- **Training:** 35 epochs (~3 h on laptop CPU), best epoch 25, best val loss **0.636**
  (notebook 23's best: 0.458 at epoch 7). It improved very slowly.
- **Test:** accuracy 0.745 · fall recall 0.818 · fall precision 0.728 · fall F1 **0.770** · false alarm rate 0.336.
- **Compared with notebook 23 (`binary_run1`):** worse on every metric (F1 0.825 → 0.770, false alarms 0.273 → 0.336).
  The higher validation loss already predicted this before the test step.
- **Likely causes (not tested):** the learning rates are too low to adapt the encoder, and/or the ESP-Fi stage
  pulls the encoder towards a different domain (ESP-Fi-only pretraining also hurt the CNN, false alarm rate 0.58).
  All four changes were switched on together, so we can't tell which one hurt without ablations.
- **Decision:** keep notebook 23's `binary_run1` as the CSI-BERT2 in the ensemble. Report this as a negative result.
- Committed as `bf3da9e` (notebook, results, checkpoint).

## 4. Git notes

- `131f337` "Merge branch 'main' of https://github.com/PrathamSuresh/Fansense" is an automatic merge commit, not a
  typed message: Pratham committed `b0be4fb` (22:19) while Kowshik's hardware commit `70d5f30` (13:56) was already on
  GitHub, so `git pull` joined the two histories. GitHub shows it next to `docs/` and `README.md` because those were
  last changed by Kowshik's commit. Nothing was lost.
- To avoid extra merge commits: `git pull origin main` **before** starting work.
- `204addc` (23:05): restored the original CNN-LSTM `binary_run1` checkpoint from `f88a595`.

## 5. Things explained (for the team)

- **Loss:** the penalty score the model is trained to reduce. FanSense uses (weighted) cross-entropy,
  −log(probability given to the correct class): small when confident and right, large when confidently wrong.
  0.69 = coin-flip.
- **Train vs val vs test:** train = data the model learns from; validation = data used only to make decisions
  (best epoch, early stopping, hyperparameters, which model/ensemble); test = scored once at the end, for the report.
  Splits are by person, so no one appears in two splits.
- **Best checkpoint:** `train_model.py` saves whenever validation loss reaches a new lowest value
  (`if val_loss < best_val_loss`). Accuracy, F1, recall and precision are printed but don't decide the checkpoint.
  Early stopping waits `patience` epochs (10 in the notebooks) without a new best.
- **Ensemble weights:** a weighted average of the models' fall probabilities, then "fall" if it is ≥ the threshold.
- **VS Code tabs:** a white dot = unsaved changes in the editor; **M** = saved but different from the last commit.
  Always save (Ctrl+S) a notebook after a run finishes, so the outputs are in the file you commit.

## 6. Best results now (WiFall test, 2 unseen people)

| | Model | Fall F1 | Accuracy | False alarm rate |
|---|---|---:|---:|---:|
| 1 | Ensemble (notebook 25), verified | **0.846** | **0.835** | **0.191** |
| 2 | CSI-BERT2 `binary_run1` (notebook 23) | 0.825 | 0.805 | 0.273 |
| 3 | CNN-LSTM `binary_run1` (notebook 09), highest fall recall 0.917 | 0.810 | 0.775 | 0.382 |

## 7. Next

1. Add the notebook 24 run (`improved_run1`) to `docs/EXPERIMENT_LOG.md`.
2. Decide whether CSI-BERT2 ablations are worth it (one switch off per run, ~1–3 h each) or move on.
3. Seed reruns (2–3 seeds) of the ensemble's models, since the test set is only 2 people.
4. Hardware (see Phase 3 in the README): 3-minute capture with the current firmware, check the real CSI rate,
   then validate the 256 → 104 value conversion before recording labelled trials.
