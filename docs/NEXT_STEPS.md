# FanSense: next steps (updated 3 Dec 2026)

Results for every run are in `docs/EXPERIMENT_LOG.md`. What happened on 2–3 Dec is in `docs/SESSION_LOG_2026-12-02_03.md`.

## Where we are (3 Dec, 11 am)
- **CSI-BERT2 `binary_run1`** (pretrained, fine-tuned): best balance. Test fall recall 0.876, precision 0.779, F1 0.825, false alarm rate 0.273, accuracy 0.805. Best epoch 7 of 17; overfits fast (train accuracy reaches 1.00).
- **CNN-LSTM `binary_run1`**: catches the most falls. Test fall recall 0.917, precision 0.725, F1 0.810, false alarm rate 0.382.
- **ResNet-18 `binary_run1`**: weakest. Fall recall 0.802, F1 0.764, false alarm rate 0.327. Overfits after epoch 3.
- Sitting down is the main source of false alarms for every model.

## 1. Choose a decision threshold on validation (all models)
- Checkpoints are picked by **lowest validation loss**, which is correct. Do **not** pick a later epoch just because fall recall is higher: when recall rises while val loss and precision fall, the model is overfitting and drifting towards calling everything a fall.
- To trade recall against false alarms in a controlled way: take each model's best checkpoint and change the threshold for calling a fall (e.g. 40% confidence instead of 50%). Pick it on the **validation** set (e.g. highest fall recall with false alarm rate under a limit), then report the test score once at that threshold.
- Write it as a new notebook or function, not by changing `train_model.py`.

## 2. CSI-BERT2 reruns (one change each, new `RUN_NAME` each)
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
- CSI-BERT2 was pretrained on WiFall (among other data), so its encoder may have seen our validation/test people's CSI without labels. Say this whenever it's compared.
- Bigger models overfit quickly with 6 training people; pretraining helped CSI-BERT2, a from-scratch ResNet-18 did not.
- Cite WiFall / KNN-MMD, CSI-BERT2, ESP-Fi HAR, CSI-HAR and ResNet (in the README references).

## 6. Own data collection (from 3 Dec, 11 am)
- Copy WiFall's setup: one ESP32-S3 receiver + a Wi-Fi router as transmitter, ESP-CSI `csi_recv_router` firmware, ~100 packets/s, CSVs in WiFall's format so `build_wifall_dataset.py` works.
- Same five activities (fall, jump, sit, stand, walk) × fan off / low / medium / high, several people, fixed positions. Mattress for falls; written consent from everyone recorded.
- Firmware, the Windows flashing guide and a timed serial diagnostic tool are now in [hardware/](../hardware/README.md). See the [4 December handoff](../hardware/SESSION_LOG_2026-12-04.md). Next: verify longer capture stability/rate and WiFall subcarrier compatibility, then implement a labelled trial recorder with countdown and CSV output.

## Rules for every rerun
- Change **one** thing, give it a **new `RUN_NAME`**, log it in `docs/EXPERIMENT_LOG.md`.
- Most changes go in the notebook (dropout, `augment`, learning rate, patience, seed, `PRETRAINED`). Only edit `src/` files for new features, added as switches that are off by default so old runs behave the same.
- Laptop must not sleep during training (sleep = Never, lid = Do nothing, plugged in).

## Other ideas already on the list
- Longer windows (e.g. 200 packets) to reduce sit-down false alarms.
- Leave-one-person-out evaluation.
- Fix `benchmark.py` paths for per-run folders.
- Ask Pradhyumna to rerun or clear outputs of notebook 15 (old copied output from notebook 09) and to add the zero-shot CSI-HAR code; `build_csihar_dataset.py` has a hard-coded Desktop path.
