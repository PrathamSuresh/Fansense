# FanSense experiment log

Every training run, per model, from the first one: **what we tried, the settings, the numbers, and what we concluded.** Raw outputs (metrics, predictions, training histories, confusion matrices) live in `results/<MODEL>/<run>/`. This file ties them together for the report.

All numbers here were read from those saved files (or, for the LSTM, from the saved outputs of `notebooks/08_lstm_evaluate.ipynb`). "Val" numbers are at the **best epoch** (lowest validation loss, which is the checkpoint that gets kept). "Test" numbers come from running `evaluate_model` once on the final run.

**Adding a run:** copy the template at the bottom into the right model's section, fill it in, update the summary table, and commit it together with that run's `results/` folder.

---

## 0. Shared setup (unless a run says otherwise)

- **Data:** WiFall, 10 participants, 928 recordings (ID2 has 640, everyone else 32). Built with `python src/build_wifall_dataset.py` (see `docs/BUILD_WIFALL_DATASET_GUIDE.md`).
- **Split by participant:** train ID0, ID1, ID2, ID5, ID6, ID7 (2866 windows) · val ID3, ID9 (230) · test ID4, ID8 (231). No person appears in two splits.
- **Windows:** 100 packets × 52 subcarriers (CSI amplitude, ~1.2 s), stride 50, z-score normalised with training statistics.
- **Training:** batch 32, seed 42, up to 50 epochs, early stopping on validation loss, best checkpoint = lowest validation loss. `CrossEntropyLoss` with class weights.
- **Tasks:**
  - **5-class** (until 29 Nov): fall, jump, sit, stand, walk. Fall is ~52% of windows.
  - **Binary** (from 29 Nov): fall = 1, not fall (jump/sit/stand/walk) = 0. About 50/50.

---

## 1. Summary

### Binary fall detection (current task), test set = 2 unseen people (ID4, ID8)

| Model | Run | Fall recall | Fall precision | Fall F1 | False alarm rate | Accuracy |
|---|---|---|---|---|---|---|
| CNN | `binary_run1` | *pending* | | | | |
| LSTM | `binary_run1` | *pending* | | | | |
| CNN-LSTM | `binary_run1` | **0.92** | 0.73 | **0.81** | 0.38 | 0.77 |
| CNN-LSTM | `binary_id2cap` (ablation) | 0.73 | 0.73 | 0.73 | 0.30 | 0.71 |
| *Always say "fall"* | *baseline* | *1.00* | *0.52* | *0.69* | *1.00* | *0.52* |

**False alarm rate** = share of real not-fall windows predicted as fall.

### Old 5-class runs, test set (same 2 people)

| Model | Run | Accuracy | Macro F1 | Fall recall | Fall precision | Scored as fall vs not-fall: fall F1 / false alarm rate |
|---|---|---|---|---|---|---|
| CNN | `run3_diff_augment` | 0.42 | 0.34 | 0.55 | 0.77 | 0.64 / 0.18 |
| LSTM | notebook 08 | 0.48 | 0.24 | 0.82 | 0.68 | 0.74 / ≈0.42 |
| CNN-LSTM | `run2_diff_augment` | 0.42 | 0.38 | 0.44 | 0.84 | 0.58 / 0.09 |

The last column re-scores each 5-class model as a fall detector (any non-fall prediction counts as "not fall"), so it can be compared with the binary runs. The LSTM's false alarm rate is estimated from its rounded classification report, because its prediction file isn't in the repo.

---

## 2. Project-level decisions

| # | Date | Decision | Why | Evidence |
|---|---|---|---|---|
| D1 | 24 Nov | Split by **participant** (6/2/2 people), not by recording | The old recording-level split put all 10 people in every split, inflating scores to ~0.75 F1 | `docs/progress_cnn_cnnlstm.md` |
| D2 | 29 Nov | Switch from **5-class to binary** fall detection | FanSense is a fall alarm. 5-class accuracy (~0.42) was dragged down by sit/stand/jump/walk confusion, which a fall alarm doesn't need | CNN-LSTM fall F1 0.58 → 0.81 (CL2 → CL3) |
| D3 | 29 Nov | Keep **all of ID2** in training (`--id2-mode all`) | Capping ID2 to 32 recordings didn't improve validation and lost many falls on test; sit-vs-fall confusion stayed the same | CL4 vs CL3 |

---

## 3. CNN (`src/models/cnn.py`, `WiFiCNN`) · notebook `07_cnn_evaluate.ipynb`

**Architecture:** 3 Conv1d blocks over time (52 subcarriers as input channels; Conv → BatchNorm → ReLU, max-pool after the first two), global average pooling, MLP head. Options: `channels`, `kernel_sizes`, `hidden_dim`, `dropout`, `input_norm`, `use_diff`, `augment`. Adam lr 1e-3, weight decay 1e-4 unless noted; patience 10.

### C1 · 5-class · `run1_baseline`
- **Settings:** channels 64/128/256, dropout 0.3, no extras.
- **Training:** stopped at epoch 15, best epoch 8. Train accuracy 0.84 at best (max 0.87).
- **Val:** loss 1.513 · accuracy 0.44 · macro F1 0.30 · fall recall 0.65.
- **Notes:** before `use_diff`, the CNN predicted "Stand" for 151 of 230 validation windows. It had learned each person's signal level rather than their motion.
- **Files:** `results/CNN/run1_baseline/training_history.csv`, `checkpoints/CNN/best_model_run1_baseline.pth`

### C2 · 5-class · `run2_inputnorm_small`
- **Settings:** `input_norm=True` (per-window normalisation), smaller channels 32/64/128, dropout 0.5, lr 5e-4, weight decay 1e-3.
- **Training:** stopped at epoch 20, best epoch 10. Train accuracy 0.79 at best.
- **Val:** loss 1.634 · accuracy 0.33 · macro F1 0.20 · fall recall 0.45.
- **Conclusion:** worse on every metric. Per-window normalisation didn't help.
- **Files:** `results/CNN/run2_inputnorm_small/training_history.csv`, `checkpoints/CNN/best_model_run2_inputnorm_small.pth`

### C3 · 5-class · `run3_diff_augment` (final 5-class CNN)
- **Settings:** as C1 plus `use_diff=True` (frame-to-frame differences as extra channels, so 104 inputs) and `augment=True` (training only: per-subcarrier gain, noise, ±10-step time shift). About 190k parameters.
- **Training:** stopped at epoch 25, best epoch 15. Train accuracy 0.86 at best (max 0.89).
- **Val:** loss 1.560 · accuracy 0.54 · macro F1 0.32 · fall recall 0.90.
- **Test:** accuracy 0.42 · macro F1 0.34 · fall recall 0.55 · fall precision 0.77.
  - Per-class F1: fall 0.64 · jump 0.34 · sit 0.19 · stand 0.13 · walk 0.39.
  - Scored as fall vs not-fall: 66 of 121 falls caught, 20 of 110 non-falls flagged (false alarm rate 0.18).
- **Conclusion:** `use_diff` + augmentation gave the best validation accuracy and fall recall. But fall recall fell from 0.90 (val) to 0.55 (test). With only 2 people per split, numbers swing a lot.
- **Files:** `results/CNN/run3_diff_augment/`, `checkpoints/CNN/best_model_run3_diff_augment.pth`

### C4 · binary · `binary_run1`: *pending*
- **Settings (already in notebook 07):** `WiFiCNN(num_classes=2, dropout=0.3, use_diff=True, augment=True)`, Adam lr 1e-3, weight decay 1e-4, patience 10.
- **Results:** *to fill in after the run.*

---

## 4. LSTM (`src/models/lstm.py`, `WiFiLSTM`) · notebook `08_lstm_evaluate.ipynb`

**Architecture:** inside `forward`, each window is normalised two ways (per subcarrier over time, and across subcarriers per time step) and the two are concatenated (104 features). Then Linear(104 → 64) + LayerNorm + GELU, a **2-layer bidirectional LSTM** (hidden 96), pooling by attention + mean + max over time, and a 2-layer classifier. It has its own training-only augmentation: ±8-step time shift, per-subcarrier gain and offset, 10% subcarrier dropout, noise.

**Differences from the other two models' setup:** AdamW with weight decay **1e-3** (others: Adam, 1e-4), patience **12** (others: 10), and **square-root** inverse-frequency class weights (others: plain inverse frequency). Keep this in mind when comparing.

### L1 · 5-class · notebook 08 run (before 29 Nov)
- **Settings:** `WiFiLSTM(hidden_size=96, num_layers=2, dropout=0.35)`. Class weights fall 0.55, jump 1.10, sit 1.13, stand 1.13, walk 1.09.
- **Training:** stopped at epoch 17, best epoch 5. Train accuracy 0.82 at best (max 0.90). Validation was very unstable between epochs (accuracy 0.17–0.58).
- **Val:** loss 1.348 · accuracy 0.57 · macro F1 0.33 · fall recall 0.88.
- **Test:** accuracy 0.48 · macro F1 0.24 · fall recall **0.82** · fall precision 0.68.
  - Per-class F1: fall 0.74 · jump 0.21 · sit 0.00 · stand 0.25 · walk 0.00.
- **Conclusion:** highest fall recall of the 5-class models, but it never correctly predicted sit or walk. It leaned heavily towards "fall". Its higher accuracy comes from that, not from understanding the other activities.
- **Files:** only in the notebook's saved output. The checkpoint (`results/checkpoints/lstm_best.pth`) and results (`results/lstm/`) stayed on Pradhyumna's laptop and are not in the repo.

### L2 · binary · `binary_run1`: *pending*
- **Settings (already in notebook 08):** same model with `num_classes` read from `label_map.json` (= 2). Saves to `checkpoints/LSTM/best_model_binary_run1.pth` and `results/LSTM/binary_run1/`.
- **Results:** *to fill in after the run.*

---

## 5. CNN-LSTM (`src/models/cnn_lstm.py`, `CNNLSTM`) · notebook `09_cnn_lstm.evaluate.ipynb`

**Architecture:** 2 Conv1d blocks (64 and 128 channels, kernels 5 and 3, BatchNorm, ReLU, max-pool) shorten 100 time steps to 25. Then a **bidirectional LSTM** (hidden 64, 1 layer), mean over time, dropout, linear. Options: `use_diff`, `augment` (same as the CNN). Adam lr 1e-3, weight decay 1e-4, patience 10, dropout 0.3.

### CL1 · 5-class · `run1_baseline`
- **Settings:** defaults, no extras.
- **Training:** stopped at epoch 22, best epoch 12. Train accuracy 0.90 at best (max 0.93).
- **Val:** loss **1.343** · accuracy 0.52 · macro F1 0.41 · fall recall 0.69.
- **Files:** `results/CNN_LSTM/run1_baseline/training_history.csv`, `checkpoints/CNN_LSTM/best_model_run1_baseline.pth`

### CL2 · 5-class · `run2_diff_augment` (final 5-class CNN-LSTM)
- **Settings:** `use_diff=True`, `augment=True`.
- **Training:** stopped at epoch 25, best epoch 15. Train accuracy 0.90 at best (max 0.92).
- **Val:** loss 1.535 · accuracy **0.56** · macro F1 **0.43** · fall recall **0.76**. Chosen over CL1 on macro F1 and fall recall, even though CL1 had lower validation loss.
- **Test:** accuracy 0.42 · macro F1 0.38 · fall recall 0.44 · fall precision 0.84.
  - Per-class F1: fall 0.58 · jump 0.36 · sit 0.15 · stand 0.24 · walk 0.56.
  - Scored as fall vs not-fall: 53 of 121 falls caught, 10 of 110 non-falls flagged (false alarm rate 0.09).
- **Conclusion:** best macro F1 of the 5-class models; spreads predictions across classes better than the CNN. But it misses most falls on unseen people (0.76 val → 0.44 test).
- **Files:** `results/CNN_LSTM/run2_diff_augment/`, `checkpoints/CNN_LSTM/best_model_run2_diff_augment.pth`

### CL3 · binary · `binary_run1`
- **Settings:** same as CL2 with `num_classes=2`. Class weights ≈ 1.0 / 1.0 (1429 not fall, 1437 fall).
- **Training:** stopped at epoch 15, best epoch 5. Train accuracy 0.92 at best (max 0.95). Validation loss rose after epoch 5, so it overfits quickly.
- **Val:** loss 0.560 · accuracy 0.78 · fall recall 0.84 · fall precision 0.75.
- **Test:** fall recall **0.92** · fall precision 0.73 · fall F1 **0.81** · false alarm rate 0.38 · accuracy 0.77.
  - Confusion: 111 of 121 falls caught (10 missed); 42 of 110 non-falls flagged as fall.
  - Share of each activity predicted as fall: fall 0.92 · **sit 0.67** · stand 0.44 · walk 0.22 · jump 0.21.
  - By person (fall recall / false alarm rate): ID4 0.98 / 0.59 · ID8 0.85 / 0.18.
- **Compared with CL2 (same model, 5-class):** catches far more falls (0.44 → 0.92) and fall F1 rises (0.58 → 0.81), but false alarms rise too (0.09 → 0.38). The 5-class model was cautious about saying "fall"; the binary one is the opposite.
- **Conclusion:** much better at its actual job of catching falls. The remaining problem is false alarms, mostly from **sitting down**, and they vary a lot between the two test people.
- **Files:** `results/CNN_LSTM/binary_run1/`, `checkpoints/CNN_LSTM/best_model_binary_run1.pth`

### CL4 · binary · `binary_id2cap` (ablation: is ID2 causing the false alarms?)
- **Question:** ID2 is ~80% of training, and its falls were recorded on a different day (13 Nov) from most of its other activities (12 Nov). Is the model learning ID2's recording session instead of the fall?
- **Settings:** as CL3, but data built with `python src/build_wifall_dataset.py --id2-mode cap`: 32 of ID2's recordings kept (16 fall + 4 of each other activity), chosen with seed 42. Train drops to 702 windows (353 fall / 349 not fall). Val and test unchanged.
- **Training:** stopped at epoch 13, best epoch 3. Train accuracy 0.77 at best (max 0.85).
- **Val:** loss 0.493 · accuracy 0.78 · fall recall 0.81 · fall precision 0.77 (practically the same as CL3).
- **Test:** fall recall 0.73 · fall precision 0.73 · fall F1 0.73 · false alarm rate **0.30** · accuracy 0.71.
  - Share of each activity predicted as fall: fall 0.73 · **sit 0.74** · stand 0.26 · walk 0.11 · jump 0.10.
  - By person (fall recall / false alarm rate): ID4 0.61 / 0.33 · ID8 0.85 / 0.27.
- **Conclusion:** capping did **not** help. Validation was a tie. On test the model just said "fall" less often: fewer false alarms (42 → 33 of 110), but 23 more falls missed (10 → 33 of 121), with the same precision. **Sit-vs-fall confusion didn't change (0.67 → 0.74)**, so it isn't caused by ID2's recording-day shortcut. Sitting down and falling look genuinely similar in ~1.2 s CSI amplitude windows.
- **Decision:** D3, keep all of ID2.
- **Files:** `results/CNN_LSTM/binary_id2cap/`, `checkpoints/CNN_LSTM/best_model_binary_id2cap.pth`

---

## 6. Open questions / next experiments

| Idea | Why | Status |
|---|---|---|
| CNN and LSTM binary runs (C4, L2) | Complete the 3-model comparison | in progress |
| Longer windows (e.g. 200 packets ≈ 2.4 s) | A 1.2 s window may not show how the movement *ends* (on the floor vs in a chair), which is what separates a fall from sitting down | not started |
| Choose the decision threshold on validation | Trade some fall recall for fewer false alarms in a controlled way | not started |
| Leave-one-person-out evaluation (10 folds) | Test is only 2 people, and ID4 and ID8 behave very differently | not started |
| Same training setup for the LSTM | It uses AdamW 1e-3, patience 12 and sqrt class weights, unlike the other two | to discuss |
| Fix `src/evaluation/benchmark.py` | It reads `results/<MODEL>/metrics.csv`, but runs save to `results/<MODEL>/<run>/` | not started |

---

## Template

```
### <ID> · <binary / 5-class> · `<run name>`
- **Question:** (for experiments) what are we trying to find out?
- **Settings:** what differs from the model's defaults / the previous run.
- **Training:** stopped at epoch _, best epoch _. Train accuracy at best _ (max _).
- **Val:** loss _ · accuracy _ · fall recall _ · fall precision _.
- **Test:** fall recall _ · fall precision _ · fall F1 _ · false alarm rate _ · accuracy _.
  - Share of each activity predicted as fall (from window_metadata + predictions.csv).
- **Conclusion:** what it means.
- **Decision:** what we do because of it (if anything).
- **Files:** results/<MODEL>/<run>/, checkpoints/<MODEL>/best_model_<run>.pth
```
