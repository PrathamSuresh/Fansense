# FanSense experiment log

**Maintained by:** Pratham S (Pratham Suresh).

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
| CNN | `binary_run1` | 0.89 | 0.71 | 0.79 | 0.40 | 0.75 |
| LSTM | `binary_run1` | 0.88 | 0.73 | 0.80 | 0.35 | 0.77 |
| CNN-LSTM | `binary_run1` | **0.92** | 0.73 | 0.81 | 0.38 | 0.77 |
| CNN-LSTM | `binary_id2cap` (ablation) | 0.73 | 0.73 | 0.73 | 0.30 | 0.71 |
| ResNet-18 | `binary_run1` | 0.80 | 0.73 | 0.76 | 0.33 | 0.74 |
| CSI-BERT2 (pretrained) | `binary_run1` | 0.88 | 0.78 | 0.82 | 0.27 | 0.81 |
| CSI-BERT2 (pretrained, improved recipe) | `improved_run1` | 0.82 | 0.73 | 0.77 | 0.34 | 0.74 |
| **Ensemble** CSI-BERT2 0.6 + LSTM 0.2 + LSTM multi-src TL 0.2, threshold 0.60 | `threshold_ensemble_run1` | 0.86 | **0.83** | **0.85** | **0.19** | **0.84** |
| *Always say "fall"* | *baseline* | *1.00* | *0.52* | *0.69* | *1.00* | *0.52* |

**False alarm rate** = share of real not-fall windows predicted as fall.

**Best so far (3 Dec): an ensemble** of CSI-BERT2 + LSTM + LSTM multi-source TL (section 9): accuracy 0.835, fall F1 0.846, false alarm rate 0.19.

**Two front-runner single models (3 Dec):** the CNN-LSTM catches the most falls (111 of 121), while CSI-BERT2 has the best balance (highest fall F1 and accuracy, fewest false alarms: 30 of 110 against 42) but misses 5 more falls. CSI-BERT2's encoder was pretrained on WiFall among other data, so it may have seen the test people's CSI (without labels); see B1.

Transfer-learning runs (pretrain on ESP-Fi HAR / multi-source, then fine-tune on WiFall) are summarised in section 8.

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
| D4 | 2 Dec | **Every run gets a new `RUN_NAME`**; notebooks 07–09 moved to `binary_run2` and test the run they just trained (`BEST_RUN = RUN_NAME`) | A reused run name overwrote CL3's results and checkpoint in the transfer-learning commit (d8f9c56); restored from f88a595 | git history, 2 Dec |
| D5 | 3 Dec | CL3's **checkpoint** restored too (only its results had been restored on 2 Dec); it reproduces CL3 exactly (111/121, 42/110) | The weaker overwritten checkpoint was still on disk, so results and model didn't match | `git show f88a595:checkpoints/CNN_LSTM/best_model_binary_run1.pth` |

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

### C4 · binary · `binary_run1`
- **Settings:** `WiFiCNN(num_classes=2, dropout=0.3, use_diff=True, augment=True)`, Adam lr 1e-3, weight decay 1e-4, patience 10.
- **Training:** stopped at epoch 12, best epoch 2. Train accuracy 0.89 at best (max 0.93).
- **Val:** loss 0.586 · accuracy 0.76 · fall recall 0.80 · fall precision 0.74.
- **Test:** fall recall 0.89 · fall precision 0.71 · fall F1 0.79 · false alarm rate 0.40 · accuracy 0.75.
  - Confusion: 108 of 121 falls caught (13 missed); 44 of 110 non-falls flagged as fall.
  - Share of each activity predicted as fall: fall 0.89 · **sit 0.67** · **stand 0.56** · walk 0.22 · jump 0.17.
  - By person (fall recall / false alarm rate): ID4 0.89 / 0.50 · ID8 0.90 / 0.30.
- **Conclusion:** close to the CNN-LSTM on falls caught, but the most false alarms of the binary models (sitting and standing up). Best epoch is very early (2), so it overfits fast.
- **Note:** this run was made on macOS, where the test windows come out in a different order (see section 9, "window order"). The scores are unaffected; the breakdown above was matched to the macOS order.
- **Files:** `results/CNN/binary_run1/`, `checkpoints/CNN/best_model_binary_run1.pth`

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

### L2 · binary · `binary_run1`
- **Settings:** same model with `num_classes` read from `label_map.json` (= 2); training setup as L1 (AdamW, weight decay 1e-3, patience 12, square-root class weights).
- **Training:** stopped at epoch 23, best epoch 11. Train accuracy 0.94 at best (max 0.95).
- **Val:** loss **0.471** · accuracy **0.83** · fall recall **0.92** · fall precision **0.79** (best validation scores of the WiFall-only models).
- **Test:** fall recall 0.88 · fall precision 0.73 · fall F1 0.80 · false alarm rate 0.35 · accuracy 0.77.
  - Confusion: 106 of 121 falls caught (15 missed); 39 of 110 non-falls flagged as fall.
  - Share of each activity predicted as fall: fall 0.88 · **sit 0.59** · jump 0.34 · stand 0.33 · walk 0.15.
  - By person (fall recall / false alarm rate): ID4 0.89 / 0.52 · ID8 0.87 / 0.20.
- **Conclusion:** best on validation but not on test. With 2 people per split, validation ranking doesn't reliably predict test ranking.
- **Note:** made on macOS (different test-window order, see section 9); scores unaffected, breakdown matched to that order.
- **Files:** `results/LSTM/binary_run1/`, `checkpoints/LSTM/best_model_binary_run1.pth`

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

## 6. ResNet-18 (`src/models/resnet.py`, `WiFiResNet18`) · notebook `22_resnet18.ipynb`

**Architecture:** our own ResNet-18 (11.2M parameters), following the set-up the WiFall authors use in KNN-MMD (Zhao et al., IEEE TMC 2025). Each window is normalised per subcarrier over time, treated as a 1-channel 100 × 52 image, passed through an input BatchNorm, a 7 × 7 stem and the standard ResNet-18 stages (2-2-2-2 BasicBlocks, 64/128/256/512 channels), then global average pooling, dropout and a linear layer. Trained from scratch (the authors start from ImageNet weights). Option `augment` = the CNN's augmentation.

### R1 · binary · `binary_run1`
- **Settings:** `WiFiResNet18(num_classes=2, dropout=0.3, input_norm=True, augment=True)`, Adam lr 1e-3, weight decay 1e-4, patience 10. ~2.8 min per epoch on a laptop CPU.
- **Training:** stopped at epoch 13, best epoch 3. Train accuracy 0.88 at best (max 0.95).
- **Val:** loss 0.628 · accuracy 0.73 · fall recall 0.83 · fall precision 0.70.
- **Test:** fall recall 0.80 · fall precision 0.73 · fall F1 0.76 · false alarm rate 0.33 · accuracy 0.74.
  - Confusion: 97 of 121 falls caught (24 missed); 36 of 110 non-falls flagged as fall.
  - Share of each activity predicted as fall: fall 0.80 · **sit 0.56** · stand 0.33 · jump 0.24 · walk 0.19.
  - By person (fall recall / false alarm rate): ID4 0.74 / 0.19 · ID8 0.87 / 0.46.
- **Conclusion:** the weakest binary model. With 60× the CNN's parameters and only 6 training people, it overfits after epoch 3 (later epochs drift towards calling everything a fall). A much bigger model doesn't help on this little data.
- **Files:** `results/ResNet18/binary_run1/`, `checkpoints/ResNet18/best_model_binary_run1.pth` (45 MB)

---

## 7. CSI-BERT2 (`src/models/csi_bert2.py`, `CSIBERT2Classifier`) · notebooks `23_csi_bert2_finetune.ipynb`, `24_csi_bert2_improved.ipynb`

**Architecture:** the CSI-BERT2 encoder (Zhao et al., IEEE TMC 2025; Apache 2.0): a time-step re-weighting layer, CSI and time embeddings, and a 6-layer BERT transformer (hidden 128, 8 heads), followed by our fall / not-fall head (attention pooling with 4 heads → dropout → 2-layer MLP). 5.4M parameters. Each window is normalised per subcarrier over time, as in the authors' pretraining; timestamps are evenly spaced packets.

**Pretrained weights:** `RS2002/CSI-BERT2` on Hugging Face. They are only the encoder, pretrained self-supervised (predicting / recovering CSI) on WiGesture, **WiFall** and WiCount. The head is new and the whole model is fine-tuned. ⚠️ Because WiFall was in the pretraining data, the encoder may have seen our validation/test people's CSI (without labels), which could flatter its scores. State this in the report.

### B1 · binary · `binary_run1` (pretrained, fine-tuned)
- **Settings:** `CSIBERT2Classifier(num_classes=2, dropout=0.3)` + `load_pretrained("RS2002/CSI-BERT2")`. AdamW, weight decay 0.01, lr **1e-4 for the encoder and 5e-4 for the new head**, patience 10. ~5–8 min per epoch on a laptop CPU.
- **Training:** stopped at epoch 17, best epoch 7. Train accuracy 0.95 at best (max **1.00**). Validation loss was unstable (0.46 at epoch 7, 0.92 at epoch 6, up to 1.57 later): it memorises the training people quickly.
- **Val:** loss **0.458** · accuracy 0.81 · fall recall 0.88 · fall precision 0.77 (lowest validation loss of any model).
- **Test:** fall recall 0.88 · fall precision **0.78** · fall F1 **0.82** · false alarm rate **0.27** · accuracy **0.81**.
  - Confusion: 106 of 121 falls caught (15 missed); **30** of 110 non-falls flagged as fall.
  - Share of each activity predicted as fall: fall 0.88 · **sit 0.52** · stand 0.26 · jump 0.17 · walk 0.15.
  - By person (fall recall / false alarm rate): ID4 0.87 / 0.31 · ID8 0.88 / 0.23.
- **Compared with CL3 (CNN-LSTM):** 5 more falls missed (15 vs 10) but 12 fewer false alarms (30 vs 42); best fall F1, precision, accuracy and false alarm rate of all models. Much more even across the two test people (false alarm rate 0.31 / 0.23 against the CNN-LSTM's 0.59 / 0.18). Sitting down is still the main source of false alarms.
- **Conclusion:** the best-balanced model so far, but (1) the pretraining caveat above and (2) a single run with fast overfitting. Next: lower learning rates (encoder 1e-5, head 1e-4), freezing the encoder at first, `PRETRAINED = False` to measure the effect of pretraining, and seed reruns.
- **Files:** `results/CSI_BERT2/binary_run1/`, `checkpoints/CSI_BERT2/best_model_binary_run1.pth` (22 MB)

### B2 · binary · `improved_run1` (notebook 24: improved fine-tuning recipe)
- **Question:** B1 overfits within a few epochs. Does a gentler recipe (the "Next" list in B1) fine-tune better?
- **Settings:** same model and pretrained weights as B1, with all four notebook-24 changes switched on together:
  1. **ESP-Fi stage** (`USE_ESPFI_STAGE = True`): 3 epochs on ESP-Fi HAR first (`espfi_stage_improved_run1`; val loss 0.651 → 0.635 → 0.651, val accuracy ~0.62).
  2. **Frozen-encoder warm-up**: 3 epochs training only the head on WiFall (`warmup_improved_run1`; val loss 1.13 → 0.95 → 1.01).
  3. **Lower learning rates** for the full fine-tune: encoder **1e-5**, head **1e-4** (B1: 1e-4 / 5e-4).
  4. **Augmentation** on (`AUGMENT = True`).
  Patience 10, up to 50 epochs. Total ~3 h on a laptop CPU.
- **Training:** stopped at epoch 35, best epoch **25**. Train accuracy 0.93 at best (max 0.94). It improved slowly and steadily rather than overfitting fast, but never got close to B1.
- **Val:** loss **0.636** · accuracy 0.73 · fall recall 0.91 · fall precision 0.68 (B1: loss 0.458, accuracy 0.81).
- **Test:** fall recall 0.82 · fall precision 0.73 · fall F1 **0.77** · false alarm rate **0.34** · accuracy **0.74**.
  - Confusion: 99 of 121 falls caught (22 missed); 37 of 110 non-falls flagged as fall.
  - Share of each activity predicted as fall: fall 0.82 · **sit 0.63** · stand 0.30 · walk 0.22 · jump 0.21.
  - By person (fall recall / false alarm rate): ID4 0.74 / 0.30 · ID8 0.90 / 0.38.
- **Compared with B1:** worse on every test metric (F1 0.82 → 0.77, false alarms 30 → 37, 7 more falls missed). The higher validation loss already predicted this before the test step.
- **Conclusion:** the improved recipe did **not** help. Likely causes (untested): the learning rates are too low to adapt the encoder to WiFall, and/or the ESP-Fi stage pulls the encoder towards a different domain (ESP-Fi-only pretraining also hurt the CNN in section 8). Because all four changes were on together, we can't say which one hurt without ablations.
- **Decision:** keep B1 as the CSI-BERT2 model (and in the ensemble, E1). Report B2 as a negative result.
- **Files:** `results/CSI_BERT2/improved_run1/` (+ `espfi_stage_improved_run1/`, `warmup_improved_run1/` histories), `checkpoints/CSI_BERT2/best_model_improved_run1.pth`. Committed in `bf3da9e`.

---

## 8. Transfer learning (Pradhyumna, 30 Nov) · notebooks 10–21

Pretrain on other Wi-Fi CSI datasets (all mapped to fall / not fall, split by person), then fine-tune on WiFall. Route A: ESP-Fi HAR (ESP32). Route B: multi-source = ESP-Fi HAR + CSI-HAR (Raspberry Pi). Details and run order are in the README ("Phase 2: Transfer Learning"). Test = same 2 WiFall people as above.

| Model | Run | Fall recall | Fall precision | Fall F1 | False alarm rate | Accuracy |
|---|---|---|---|---|---|---|
| CNN | `tl_espfi_to_wifall_run1` | 0.88 | 0.63 | 0.73 | 0.58 | 0.66 |
| CNN | `tl_espfi_to_wifall_run2` | 0.92 | 0.63 | 0.75 | 0.58 | 0.68 |
| CNN | `tl_multisource_to_wifall_run1` | 0.82 | 0.72 | 0.76 | 0.35 | 0.74 |
| LSTM | `tl_espfi_to_wifall_run1` | 0.79 | 0.73 | 0.75 | 0.33 | 0.73 |
| LSTM | `tl_multisource_to_wifall_run1` | 0.87 | 0.74 | 0.80 | 0.33 | 0.77 |
| CNN-LSTM | `tl_espfi_to_wifall_run1` | 0.87 | 0.72 | 0.79 | 0.37 | 0.75 |
| CNN-LSTM | `tl_multisource_to_wifall_run1` | 0.84 | 0.75 | 0.79 | 0.31 | 0.77 |

- **Conclusion:** ESP-Fi-only pretraining didn't beat the WiFall-only baselines and made the CNN much worse (false alarm rate 0.58). Multi-source pretraining lowered false alarms for every model (0.31–0.35) for a small loss in fall recall. None beats CSI-BERT2's 0.27.
- Pretraining-set scores are on each pretraining dataset's own test set and are not comparable; they are in `results/<MODEL>/espfi_pretrain_run1/` and `multisource_pretrain_run1/`.
- Zero-shot tests on CSI-HAR are in `results/*_WiFall/zeroshot_csihar/` and `results/*_TL/zeroshot_csihar/`; the code that made them is not in the repo yet.

---

## 9. Thresholds and ensembles (no retraining) · notebook `25_threshold_ensemble.ipynb`, `src/evaluation/threshold_ensemble.py`

**Method:** take the saved best checkpoints of 7 models (CNN, LSTM, CNN-LSTM, ResNet-18, CSI-BERT2, LSTM and CNN-LSTM multi-source TL), compute P(fall) for every validation and test window, then (a) choose a threshold per model and (b) search all pairs and triples of models, ensemble weights (steps of 0.1) and threshold (0.20–0.80). **Everything is chosen on validation accuracy; test is scored once.**

### E1 · `threshold_ensemble_run1`
- **Single models, threshold chosen on validation:** didn't help on test. CSI-BERT2 0.65 → test accuracy 0.801 (vs 0.805 at 0.5; fewer false alarms 23 vs 30 but 8 more falls missed). CNN-LSTM 0.30 → 0.745 (vs 0.775). With 2 validation people, a threshold tuned to them doesn't carry over.
- **Best ensemble on validation:** CSI-BERT2 0.6 + LSTM 0.2 + LSTM multi-source TL 0.2, threshold 0.60 (val accuracy 0.883).
- **Test:** accuracy **0.835** · fall recall 0.860 · fall precision **0.832** · fall F1 **0.846** · false alarm rate **0.191**. 104 of 121 falls caught (17 missed), 21 of 110 non-falls flagged.
- **Compared with the best single model (CSI-BERT2):** +3 points accuracy, 9 fewer false alarms (21 vs 30), 2 more falls missed.
- **Caveat:** many combinations were searched on only 230 validation windows, so the choice itself may be a little lucky. The next 7 ensembles by validation all score 0.81–0.83 on test, so the gain over single models looks real.
- **Files:** `results/ENSEMBLE/threshold_ensemble_run1/` (`single_models.csv`, `ensembles.csv`). First computed on 3 Dec; **rerun by Pratham on 5 Dec with identical results**, notebook outputs and CSVs committed in `c0fbb2d`.

---

## 10. Open questions / next experiments

| Idea | Why | Status |
|---|---|---|
| CNN and LSTM binary runs (C4, L2) | Complete the model comparison | done (3 Dec) |
| ResNet-18 and CSI-BERT2 (R1, B1) | Two models from the WiFall authors' work | done (3 Dec) |
| CSI-BERT2 ablations: turn off one of notebook 24's switches per run | B2 was worse than B1 with all four on; which change hurt? | optional (~1–3 h per run) |
| CSI-BERT2 with `PRETRAINED = False` | Does pretraining actually help, given the WiFall-in-pretraining caveat? | not started |
| Seed reruns (2–3 seeds) of CNN-LSTM, LSTM multi-source TL and CSI-BERT2 | Test is 2 people; check the ranking isn't luck, report mean ± spread | not started |
| **Window order differs between Windows and macOS** | `load_wifall.py` sorts folder paths; Windows sorts case-insensitively, macOS doesn't, so the folder `Jump` comes first on a Mac. Same windows, different order: scores are fine, but `predictions.csv` rows only line up with `window_metadata_*.csv` built on the same OS. Fix: sort by `name.lower()` | not started |
| Longer windows (e.g. 200 packets ≈ 2.4 s) | A 1.2 s window may not show how the movement *ends* (on the floor vs in a chair), which is what separates a fall from sitting down | not started |
| Choose the decision threshold on validation | Trade fall recall against false alarms in a controlled way | done (E1): single-model thresholds didn't carry over to test; ensembles did help |
| Improved CSI-BERT2 (notebook 24): ESP-Fi stage + frozen-head warm-up + lr 1e-5/1e-4 + augmentation | Fix B1's fast overfitting; then add it to notebook 25's ensemble | done (5 Dec, B2): worse than B1, not added to the ensemble |
| Leave-one-person-out evaluation (10 folds) | Test is only 2 people, and ID4 and ID8 behave very differently | not started |
| Same training setup for the LSTM | It uses AdamW 1e-3, patience 12 and sqrt class weights, unlike the other two | to discuss |
| Fix `src/evaluation/benchmark.py` | It reads `results/<MODEL>/metrics.csv`, but runs save to `results/<MODEL>/<run>/` | not started |

---

## 11. FanSense own data (16–17 Dec) · notebooks 26–31, `src/evaluation/fansense_breakdown.py`

**Data:** 400 FanSense recordings (Kowshik, Prady, Pratham, Vaseem × fall/jump/sit/stand/walk × fan off/low/medium/high × 5 trials of 3 s), all marked `approved` in `trial_manifest.csv` on 16 Dec without a per-trial check of the activity. Same 100-packet windows, stride 50, as WiFall (≈4–5 windows per trial; every window inherits the trial's label).
- `data/processed/FanSense_training`: `python src/build_fansense_dataset.py --mode training --output data/processed/FanSense_training`. Split by person: **Kowshik + Vaseem train (935 windows, 183 fall) · Prady val (459, 93 fall) · Pratham test (473, 97 fall)**. z-score fitted on the training people.
- `data/processed/FanSense_eval_wifallnorm`: `--mode evaluation --normalizer data/processed/WiFall/normalization_stats.npz`, all 1,867 windows, WiFall normalisation (for zero-shot).

### F1 · zero-shot · `fansense_zeroshot` (notebook 26)
- **Question:** do the WiFall models work on our room, router and fan with no training on our data?
- **Settings:** WiFall CNN-LSTM `binary_run1` and CSI-BERT2 `binary_run1`, unchanged. Sanity check: the CNN-LSTM checkpoint still gives 111/121 falls on WiFall's test set.
- **Test (all 4 people):** CNN-LSTM fall recall **0.00** (predicts "not fall" for every window). CSI-BERT2 fall recall 0.14 · precision 0.19 · F1 0.16 · false alarm rate 0.16.
- **Test (Pratham only):** CNN-LSTM recall 0.00. CSI-BERT2 recall 0.08 · F1 0.13 · false alarm rate 0.06.
- **Conclusion:** the WiFall models do not transfer at all.

### F2 · CNN-LSTM from scratch · `fansense_scratch_run1` (notebook 27)
- **Settings:** as CL3 (`binary_run1`): dropout 0.3, `use_diff`, `augment`, Adam lr 1e-3, wd 1e-4, patience 10. Class weights 0.62 / 2.55.
- **Training:** stopped at epoch 11, best epoch 1. Train accuracy 0.87 at best (max 0.98). Val loss rose from epoch 1.
- **Val (Prady):** predicts "not fall" for all 459 windows; fall recall 0.00.
- **Test (Pratham):** fall recall 0.11 · precision 1.00 · F1 0.20 · false alarm rate 0.00 · accuracy 0.82.

### F3 · CNN-LSTM fine-tuned from WiFall · `fansense_ft_run1` (notebook 27)
- **Settings:** starts from WiFall `binary_run1` weights; Adam lr 1e-4 (as notebooks 13–15, 19–21); otherwise as F2.
- **Training:** stopped at epoch 11, best epoch 1. Train accuracy 0.52 at best (max 0.94).
- **Val (Prady):** fall recall 0.25 · precision 0.44.
- **Test (Pratham):** fall recall 0.10 · precision 0.36 · F1 0.16 · false alarm rate 0.05 · accuracy 0.78.

### Why everything fails: falls barely show in the signal (diagnostic, 16 Dec)
Mean packet-to-packet change of the normalised windows, per activity (training people):

| Activity | WiFall train | FanSense train |
|---|---|---|
| fall | **0.461** (highest) | **0.219** (lowest) |
| jump | 0.285 | 0.242 |
| sit | 0.267 | 0.221 |
| stand | 0.411 | 0.226 |
| walk | 0.343 | 0.253 |

- In WiFall a fall is the most "active" window; in FanSense the activities are almost indistinguishable, and falls look stillest.
- Even the single most active window of each FanSense fall trial is no more active than an average non-fall window for the training people (Kowshik + Vaseem: 0.238 vs 0.236). For Prady and Pratham the fall is a bit clearer (0.294 / 0.340 vs ~0.25).
- Differences between people are larger than differences between activities, so the models learn the people and memorise the training set (train accuracy ~0.97).
- **Conclusion:** the problem is the recordings, not the models. Fine-tuning cannot help while the training people's falls are not visible in the CSI.
- **Decision:** CSI-BERT2 (notebook 28) not run yet. Fix the window labels first (done in F4).

### F4 · CNN-LSTM, event-centred windows, leave-one-person-out, fan-off calibration · `fansense_personal_run1` (notebook 29)
- **Question:** with labels fixed (one window centred on the movement) and level removed, can the CNN-LSTM detect falls of an unseen person, and does a short calibration with the fan off help when the fan is on?
- **Settings:** CL3 model and training settings. One window per trial centred on its most active moment (±10/±20 shifts for training); per-window mean removed. Leave-one-person-out: test = person's fan low/medium/high trials (75, 15 falls); calibration = their fan-off trials (25), personal conditions only; train = other people trials 1–4; val = other people trial 5. Scratch lr 1e-3, from-WiFall lr 1e-4. Code: `src/data/fansense_peak_windows.py`, `src/training/fansense_personal.py`.
- **Test (all 4 people, 300 trials, 60 falls):**

| Condition | Fall recall | Precision | Fall F1 | False alarm rate | AUC |
|---|---|---|---|---|---|
| cross_scratch | 0.38 | 0.68 | 0.49 | 0.05 | 0.83 |
| cross_wifall | 0.42 | 0.37 | 0.39 | 0.18 | 0.75 |
| **personal_scratch** | **0.68** | **0.72** | **0.70** | **0.07** | **0.90** |
| personal_wifall | 0.65 | 0.54 | 0.59 | 0.14 | 0.88 |

  - Per person fall F1 (personal_scratch): Kowshik 0.52 · Prady 0.88 · Pratham 0.80 · Vaseem 0.48.
  - By fan (personal_scratch): fall recall low 0.95 · medium 0.50 · high 0.60; false alarm rate 0.05 / 0.05 / 0.10 (20 falls per setting).
- **Conclusion:** fixing the window labels turns an unusable result (F2/F3, F1 ≤ 0.20) into F1 0.49 on unseen people, and 25 fan-off calibration trials raise it to 0.70. Detection drops with the fan at medium/high. WiFall pretraining does not help here.
- **Caveats:** one seed; small numbers; event centring needs a motion trigger in a live system. Two earlier split designs were discarded (block leakage; checkpoint chosen on test-person data), see the 16 Dec session log, section 10.
- **Files:** `results/CNN_LSTM/fansense_personal_run1/`, `checkpoints/CNN_LSTM/best_model_fansense_personal_run1_*.pth`

### F5 · F4 with 3 seeds + bootstrap intervals · `fansense_personal_seed7`, `fansense_personal_seed123` (notebook 30)
- **Question:** are F4's results robust to the seed and to which test trials happen to be in the set?
- **Settings:** F4 unchanged, seeds 42 (= F4), 7 and 123: 48 models. 95% intervals from 2,000 resamples of the 300 test trials (within each person), seeds averaged inside each resample; paired differences use the same resamples. Code: `src/evaluation/bootstrap.py`.
- **Test (mean over seeds ± seed sd [95% interval]):**

| Condition | Fall recall | Precision | Fall F1 | False alarm rate |
|---|---|---|---|---|
| cross_scratch | 0.40 ± 0.04 [0.31, 0.49] | 0.48 ± 0.14 [0.38, 0.59] | 0.43 ± 0.06 [0.34, 0.51] | 0.12 ± 0.06 [0.09, 0.15] |
| cross_wifall | 0.47 ± 0.05 [0.35, 0.59] | 0.38 ± 0.01 [0.28, 0.48] | 0.42 ± 0.02 [0.32, 0.51] | 0.19 ± 0.01 [0.15, 0.24] |
| **personal_scratch** | **0.74 ± 0.05 [0.64, 0.84]** | **0.62 ± 0.08 [0.52, 0.72]** | **0.67 ± 0.03 [0.58, 0.75]** | **0.12 ± 0.04 [0.09, 0.15]** |
| personal_wifall | 0.68 ± 0.02 [0.57, 0.79] | 0.59 ± 0.04 [0.47, 0.69] | 0.63 ± 0.03 [0.53, 0.71] | 0.12 ± 0.02 [0.08, 0.16] |

  - Paired: personal_scratch − cross_scratch F1 **+0.25 [0.18, 0.32]** (100% of resamples); personal_wifall − personal_scratch F1 −0.05 [−0.12, 0.02]; cross_wifall − cross_scratch false alarms +0.07 [0.04, 0.10].
  - By fan (personal_scratch) fall recall: low 0.95 [0.90, 1.00] · medium 0.62 [0.44, 0.78] · high 0.67 [0.47, 0.84].
  - By person F1 (personal_scratch): Kowshik 0.60 · Prady 0.83 · Pratham 0.74 · Vaseem 0.45.
- **Conclusion:** F4's conclusions hold with 3 seeds: calibration clearly helps, WiFall weights do not, recall drops when the fan is above low. Single seeds vary a lot per person, so quote these numbers rather than F4's.
- **Files:** `results/CNN_LSTM/fansense_personal_seeds/` (summary_bootstrap.csv, paired_differences.csv, by_person_f1.csv, by_fan.csv, predicted_fall_share_by_activity.csv, test_predictions_all_seeds.csv), checkpoints `best_model_fansense_personal_{run1,seed7,seed123}_*.pth`

### F6 · person-normalised CNN-LSTM + feature model, fused · `fansense_ppscale`, `fansense_nb31` (notebook 31, 17 Dec)
- **Question:** can a new person be handled better on F5's exact test (same split, seeds, bootstrap)?
- **Settings:** (1) CNN-LSTM as F4/F5, but each window is scaled by the per-subcarrier spread of *that person's own* fan-off windows (no labels used); 24 models (2 conditions × 4 people × seeds 7/42/123). (2) Feature model: 25 trial features (`src/data/fansense_features.py`); normalisation (none / per-person fan-off), model (logistic regression / extra trees / gradient boosting) and calibration weight (1 / 5) chosen per test person by leave-one-person-out over the other three only. (3) Fusion: fixed 50/50 average of the two fall probabilities, threshold 0.5. "Cross" = no calibration labels (the person's unlabelled fan-off recording is used only for scaling). Code: `src/training/fansense_fusion.py`.
- **Test (mean over seeds [95% interval]):**

| Condition | Fall recall | Precision | Fall F1 | False alarm rate | AUC* |
|---|---|---|---|---|---|
| cross, CNN-LSTM + scaling | 0.51 [0.43, 0.60] | 0.44 | 0.46 [0.37, 0.53] | 0.19 [0.15, 0.22] | 0.81 |
| **cross, fusion** | **0.59 [0.49, 0.70]** | 0.62 | **0.60 [0.50, 0.68]** | 0.11 [0.08, 0.13] | 0.91 |
| personal, CNN-LSTM + scaling | 0.80 [0.72, 0.87] | 0.68 | 0.73 [0.65, 0.80] | 0.10 [0.07, 0.13] | 0.95 |
| **personal, fusion** | **0.79 [0.70, 0.88]** | **0.77** | **0.78 [0.70, 0.85]** | **0.06 [0.03, 0.09]** | 0.94 |

  \*AUC of the probability averaged over seeds.
  - Paired vs F5: fusion F1 +0.11 [0.06, 0.16] (personal) and +0.17 [0.10, 0.24] (cross), both 100% of resamples; false alarms (personal) −0.06 [−0.08, −0.04]. Scaling alone: +0.06 F1 (personal, 98.5% of resamples); without calibration it raises recall but also false alarms, which the feature model removes.
  - By fan (personal fusion) recall: low 0.93 · medium 0.75 · high 0.70; false alarms 0.05 / 0.05 / 0.08.
  - By person F1 (personal fusion): Kowshik 0.89 · Prady 0.91 · Pratham 0.72 · Vaseem 0.58.
  - Share flagged as fall (personal fusion): fall 0.79 · walk 0.21 · stand 0.02 · jump 0.00 · sit 0.00.
- **Conclusion:** best result on our data. Per-person scaling helps the CNN-LSTM; the feature model and fusion cut false alarms, most of all without calibration labels.
- **Caveats:** developed on these same 4 people after seeing F5; a new person under a frozen protocol is needed to confirm. A side ablation (calibration trials repeated 5×, 3 test crops averaged; F1 0.75, false alarms 0.05, recall 0.73 for the CNN-LSTM) was run after the main variants and is not adopted.
- **Files:** `notebooks/31_fansense_person_norm_fusion.ipynb`, `results/FUSION/fansense_nb31/`, `results/FUSION/fansense_ppscale/histories/`, `checkpoints/CNN_LSTM/best_model_fansense_ppscale_*.pth`

### K · Kowshik's residual-CNN series (notebooks 28b–28j, `review/`, 12–17 Dec)
Recording-level decisions (one per trial). Development: Kowshik, Prady and Vaseem in turn (300 trials, 60 falls); Pratham held out. Details in `REVIEW_SESSION_LOG_2026-12-17_Kowshik.md`.

| Run | Change | Falls caught | False alarms | Mean AP |
|---|---|---|---|---|
| 28b | Four temporal models, sliding windows (residual CNN shown) | 58 / 60 | 138 / 240 | 0.584 |
| 28c | One ~1 s crop around the strongest motion | 57 / 60 | 102 / 240 | 0.556 |
| 28d | 28c + label smoothing 0.05 | 59 / 60 | 123 / 240 | 0.528 |
| 28e | 28c with packet differences as input | 46 / 60 | 96 / 240 | 0.385 |
| **28f** | 28c + per-crop mean centring (kept) | **47 / 60** | **50 / 240** | **0.629** |
| 28g | 28f refit on all three, tested on Pratham | 0 / 20 | 1 / 80 | 0.315 |
| 28i | Whole recordings instead of crops | – | – | 0.366 |
| seen split | 28f on held-out recording blocks of the same three people | 12 / 15 | 7 / 60 | 0.818 |

- 28h: crop audit; no fall's physical start and end could be verified from the recordings. 28j: recording-geometry plan (positions A/B), not recorded yet.
- 28f's threshold was chosen on the same development scores; the seen split shares recording sessions with training (both noted by Kowshik).
- His `outputs/` folder is excluded by `.gitignore`, so 28f / 28g artifacts are not in the repo yet.

### Decisions for our own data
| # | Date | Decision | Why |
|---|---|---|---|
| D6 | 16 Dec | One window per trial, centred on the movement | Sliding windows labelled still moments "fall" (F2/F3 diagnostic) |
| D7 | 17 Dec | Leave-one-person-out with validation on other people only | One test person was too few; two leaky designs discarded |
| D8 | 17 Dec | Report 3 seeds with bootstrap intervals | Single seeds swung strongly per person |
| D9 | 17 Dec | Fan-off calibration reported as its own setting next to "no calibration labels" | It changes the setup (needs a short recording of the new person) |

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
