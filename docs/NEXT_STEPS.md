# FanSense: next steps (updated 18 Dec 2026)

**Author:** Pratham S (Pratham Suresh).

## Where we are (18 Dec)
- **Best result on our data, notebook 31** (new person, leave-one-person-out, 3 seeds): fall F1 **0.78** [0.70, 0.85] and false alarm rate 0.06 with fan-off calibration; F1 **0.60** [0.50, 0.68] with no calibration labels. Previous best (notebook 30): 0.67 and 0.43.
- **Fan effect:** with calibration, falls caught 0.93 at fan low, 0.75 at medium, 0.70 at high.
- **Kowshik's series (28b–28j):** main model 28f catches 47 of 60 falls (50 of 240 false alarms) on three people in turn, 0 of 20 on Pratham held out (28g). Review dashboard in `review/dashboard/`.
- **Split note for the report:** `src/data/split_dataset.py` splits by person with 15% validation and 15% test. With WiFall's 10 people that gives 6 / 2 / 2; with our 4 people it gives 2 / 1 / 1 (notebooks 26–27). Notebooks 29–31 use leave-one-person-out instead, which was planned for the final numbers.

## Next
1. **Confirm notebook 31 on a new person**, method frozen as it is: a short fan-off session plus fan-on trials.
2. **Walking false alarms** (21% of walk trials flagged): look at those trials; test calibration repeats and averaging several test crops, chosen on validation.
3. **Live use:** detect the movement in a continuous stream instead of centring on each trial's most active moment.
4. **Geometry plan (28j):** record positions A and B with Kowshik, Prady and Vaseem (`docs/geometry/`).
5. **Reproducibility:** push Kowshik's `outputs/model_improvement_28f` and `28g` (`git add -f`, since `outputs/` is in `.gitignore`).
6. Check each trial's label against what was performed; more people and rooms.

---

## Earlier plan (3 Dec, WiFall phase)

Results for every run are in `docs/EXPERIMENT_LOG.md`. What happened on 2–3 Dec is in `docs/SESSION_LOG_2026-12-02_03_Pratham.md`.

## Where we are (3 Dec, 11 am)
- **CSI-BERT2 `binary_run1`** (pretrained, fine-tuned): best balance. Test fall recall 0.876, precision 0.779, F1 0.825, false alarm rate 0.273, accuracy 0.805. Best epoch 7 of 17; overfits fast (train accuracy reaches 1.00).
- **CNN-LSTM `binary_run1`**: catches the most falls. Test fall recall 0.917, precision 0.725, F1 0.810, false alarm rate 0.382.
- **ResNet-18 `binary_run1`**: weakest. Fall recall 0.802, F1 0.764, false alarm rate 0.327. Overfits after epoch 3.
- Sitting down is the main source of false alarms for every model.

## 1. Thresholds and ensembles: done (3 Dec, notebook 25)
- Single-model thresholds chosen on validation didn't carry over to test.
- **Best:** ensemble CSI-BERT2 0.6 + LSTM 0.2 + LSTM multi-source TL 0.2, threshold 0.60 → test accuracy **0.835**, fall F1 0.846, false alarm rate 0.19.
- Run notebook 25 once on the laptop so its outputs and `results/ENSEMBLE/threshold_ensemble_run1/` are saved, then commit.

## 2. Improved CSI-BERT2: notebook 24 (ready to run)
- Combines: ESP-Fi HAR stage (balanced 4,000-window subset, 3 epochs), frozen-encoder warm-up (3 epochs), encoder lr 1e-5 / head lr 1e-4, augmentation (time shift, noise, masked time steps). ESP-Fi HAR is already built on Pratham's laptop.
- Afterwards: add it to notebook 25's `CANDIDATES`, and run ablations (one switch off per run).
- Older ideas for single changes (one per run, new `RUN_NAME` each):
- **Lower learning rates:** encoder `1e-5`, head `1e-4` (now `1e-4` / `5e-4`), e.g. `binary_lowlr`.
- **Freeze the encoder at first:** train only the new head for a few epochs, then unfreeze. `CSIBERT2Classifier` already has `freeze_backbone()`; the "unfreeze after N epochs" step needs a small notebook loop or a new off-by-default option.
- **Does pretraining help?** Notebook 23 with `PRETRAINED = False` (saves as `binary_scratch_run1`).
- Slow on the laptop CPU (~5–8 min per epoch): use Colab GPU or the college GPUs if possible.

## 3. Check results aren't luck: 2–3 seeds
- The test set is only 2 people / 231 windows.
- Rerun at least CNN-LSTM, LSTM multi-source TL and CSI-BERT2 with `SEED = 7` and `SEED = 123` (new `RUN_NAME` each, e.g. `binary_seed7`). Report mean ± spread.

## 4. Fix the Windows / macOS window order
- `src/data/load_wifall.py` sorts folder paths. Windows sorts case-insensitively, macOS doesn't, so WiFall's `Jump` folder comes first on a Mac. Same windows, different order.
- Scores are unaffected, but a `predictions.csv` only lines up with `window_metadata_*.csv` built on the same OS (CNN and LSTM `binary_run1` were made on a Mac).
- Fix: sort by `p.name.lower()`. Everyone then rebuilds the dataset once.

## 5. For the report
- 0.90 accuracy on 2 unseen people would be a big jump from 0.835; don't tune on test to get there.
- CSI-BERT2 was pretrained on WiFall (among other data), so its encoder may have seen our validation/test people's CSI without labels. Say this whenever it's compared.
- Bigger models overfit quickly with 6 training people; pretraining helped CSI-BERT2, a from-scratch ResNet-18 did not.
- Cite WiFall / KNN-MMD, CSI-BERT2, ESP-Fi HAR, CSI-HAR and ResNet (in the README references).

## 6. Own data collection (from 3 Dec, 11 am)
- Copy WiFall's setup: one ESP32-S3 receiver + a Wi-Fi router as transmitter, ESP-CSI `csi_recv_router` firmware, ~100 packets/s, CSVs in WiFall's format so `build_wifall_dataset.py` works.
- Same five activities (fall, jump, sit, stand, walk) × fan off / low / medium / high, several people, fixed positions. Mattress for falls; written consent from everyone recorded.
- Firmware, the Windows flashing guide and a timed serial diagnostic tool are now in [hardware/](../hardware/README.md). See the [4 December handoff](../hardware/SESSION_LOG_2026-12-04_Kowshik.md). Next: verify longer capture stability/rate and WiFall subcarrier compatibility, then implement a labelled trial recorder with countdown and CSV output.

## Rules for every rerun
- Change **one** thing, give it a **new `RUN_NAME`**, log it in `docs/EXPERIMENT_LOG.md`.
- Most changes go in the notebook (dropout, `augment`, learning rate, patience, seed, `PRETRAINED`). Only edit `src/` files for new features, added as switches that are off by default so old runs behave the same.
- Laptop must not sleep during training (sleep = Never, lid = Do nothing, plugged in).

## Other ideas already on the list
- Longer windows (e.g. 200 packets) to reduce sit-down false alarms.
- Leave-one-person-out evaluation.
- Fix `benchmark.py` paths for per-run folders.
- Ask Pradhyumna to rerun or clear outputs of notebook 15 (old copied output from notebook 09) and to add the zero-shot CSI-HAR code; `build_csihar_dataset.py` has a hard-coded Desktop path.
