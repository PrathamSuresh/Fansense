> ⚠️ **Superseded on 29 Nov 2026.** FanSense switched from 5-class activity recognition to **binary fall detection** (`0 = not fall`, `1 = fall`). Everything below is the **5-class** history, kept for the report. Don't copy its code snippets: the class-weight snippet (`minlength=5`, `5 * counts`) and `num_classes=5` are wrong for the binary task, and the checkpoints listed here won't load into the new 2-class models. For current instructions see `PIPELINE_GUIDE.md` (section 0).

# FanSense: CNN + CNN-LSTM progress update (24–25 Nov 2026)

## TL;DR
- The **CNN** and **CNN-LSTM** are done. Both were trained on the **participant split** (no person appears in more than one split). The LSTM is being done by a teammate.
- **Final test results** (2 unseen people, 231 windows):

| Model (final run) | Accuracy | Macro F1 | Fall recall |
|---|---|---|---|
| CNN (run3_diff_augment) | 0.424 | 0.337 | **0.545** |
| CNN-LSTM (run2_diff_augment) | 0.420 | **0.378** | 0.438 |

- The CNN-LSTM is better on macro-F1, and the CNN is better on fall recall. With only 2 test people, **neither is clearly better**. This is the main reason to move to leave-one-person-out evaluation.
- All models do poorly on **people they haven't seen**. That's the main finding so far, not a bug.
- The shared code changed. **Run `git pull origin main` before you train.**

## 1. Shared code changes (pushed to `main`)
**`src/training/train_model.py`**
- New optional argument `class_weights=None`, passed to `CrossEntropyLoss`. Falls are about 50% of windows, so without weights the model leans toward predicting "Fall".
- Each epoch now prints and logs `val_macro_f1` and `val_fall_recall` to the history CSV.
- The best checkpoint and early stopping are still chosen by val loss.
- Returns `(model, history)`, not just `history`.

**`src/evaluation/evaluate_model.py`** (unchanged) signature:
`evaluate_model(model, test_loader, device, checkpoint_path, output_dir)`. It loads the checkpoint itself.

**The handbook's notebook cells are out of date:** they use `history = train_model(...)` and `results_dir=`. Use the real signatures above.

**Compute class weights like this (5-class version), then pass `class_weights=class_weights` to `train_model`:**
```python
y_train = np.load(DATA_DIR / "y_train_encoded.npy")
counts = np.bincount(y_train, minlength=5)
class_weights = torch.tensor(len(y_train) / (5 * counts), dtype=torch.float32)
```

## 2. Data: everyone must use the same split
- Build it yourself from the raw data:
  1. Put raw WiFall **ID0–ID9** (from Drive: `Fansense data hub/02_External_Datasets/WiFall`) into `data/external_datasets/WiFall/`.
  2. Run `python src/build_wifall_dataset.py`.
  3. Output goes to `data/processed/WiFall/`.
- **Check:** train / val / test must be **2866 / 230 / 231** windows (participants split 6 / 2 / 2, with zero participant and zero recording overlap). The script prints this.
- There's an **older processed export** going around (2334 / 493 / 500, files named `X_test.npy`). It splits by recording, so all 10 people appear in every split. **Don't use it for results.** Scores on it look much better (about 0.75 F1) only because the model has already seen the test people.
- Don't push `data/` (raw IDs or `.npy` files) to GitHub. `X_train.npy` is about 60 MB.

## 3. Shared model options (CNN and CNN-LSTM)
Both models have these options, all off by default:
- `use_diff`: adds frame-to-frame differences (motion) as extra input channels. A person's static signal level cancels out.
- `augment`: random per-subcarrier gain, small noise and a time shift of ±10 steps, applied **during training only**.

**Both helped in both models. Teammate doing the LSTM: try them too.**

## 4. CNN (`src/models/cnn.py`, class `WiFiCNN`, alias `CNNModel`)
- 3 Conv1d blocks over time (52 subcarriers as input channels), then BatchNorm, ReLU, global average pooling, and an MLP head. Raw logits out.
- Weight init: Kaiming for conv and hidden linear layers, BatchNorm at weight 1 / bias 0, Xavier with zero bias for the final layer.
- Also has an `input_norm` option (per-window normalisation). It didn't help.
- Final settings: `WiFiCNN(in_channels=52, num_classes=5, dropout=0.3, use_diff=True, augment=True)`, Adam lr 1e-3, weight decay 1e-4, patience 10. About 190k parameters.

**Validation (best epoch)**
| Run | Settings | Val loss | Val acc | Val F1 | Fall recall |
|---|---|---|---|---|---|
| run1_baseline | ch 64/128/256, dropout 0.3, lr 1e-3, wd 1e-4 | 1.513 | 0.44 | 0.30 | 0.65 |
| run2_inputnorm_small | input_norm, ch 32/64/128, dropout 0.5, lr 5e-4, wd 1e-3 | 1.634 | 0.33 | 0.20 | 0.45 |
| **run3_diff_augment** | use_diff + augment, ch 64/128/256, dropout 0.3, lr 1e-3, wd 1e-4 | 1.560 | **0.54** | **0.32** | **0.90** |

**Test (run3_diff_augment, run once):** accuracy 0.424 · macro precision 0.417 · macro recall 0.339 · **macro F1 0.337** · **fall recall 0.545**.
Per-class F1: Fall 0.64 · Jump 0.34 · Sit 0.19 · Stand 0.13 · Walk 0.39.

## 5. CNN-LSTM (`src/models/cnn_lstm.py`, class `CNNLSTM`, aliases `CNNLSTMModel` / `WiFiCNNLSTM`)
- 2 Conv1d blocks (64, 128 channels; kernels 5, 3; BatchNorm, ReLU, MaxPool) shorten the sequence from 100 to 25 time steps. Then a **bidirectional LSTM** (hidden 64, 1 layer), mean-pooled over time, then dropout and a linear layer. Raw logits out.
- Weight init:
  - Conv layers: Kaiming. BatchNorm: weight 1 / bias 0.
  - LSTM: Xavier for input weights, orthogonal for recurrent weights, zero bias with the forget-gate bias set to 1.
  - Final layer: Xavier with zero bias.
- Final settings: `CNNLSTM(in_channels=52, num_classes=5, dropout=0.3, use_diff=True, augment=True)`, Adam lr 1e-3, weight decay 1e-4, patience 10.

**Validation (best epoch)**
| Run | Settings | Val loss | Val acc | Val F1 | Fall recall |
|---|---|---|---|---|---|
| run1_baseline | default, dropout 0.3, lr 1e-3, wd 1e-4 | **1.343** | 0.52 | 0.41 | 0.69 |
| **run2_diff_augment** | use_diff + augment | 1.535 | **0.56** | **0.43** | **0.76** |

Run 2 was chosen on macro-F1 and fall recall (the team's selection metrics).

**Test (run2_diff_augment, run once):** accuracy 0.420 · macro precision 0.437 · macro recall 0.404 · **macro F1 0.378** · **fall recall 0.438**.
Per-class F1: Fall 0.58 · Jump 0.36 · Sit 0.15 · Stand 0.24 · Walk 0.56.

Checkpoints are in `checkpoints/<MODEL>/`. Histories and test outputs (metrics, classification report, confusion matrix, predictions) are in `results/<MODEL>/<run>/`.

## 6. What we learned
- Training accuracy reaches 85–90%, but the models fail on unseen people. Before the fixes, the CNN **predicted "Stand" for 151 of 230 validation windows**: it learned each training person's signal level instead of the motion itself.
- Motion features (`use_diff`) plus augmentation helped in both models.
- The CNN-LSTM spreads its predictions across the classes better than the CNN, because the LSTM sees how a movement unfolds over the whole window.
- **Fall recall drops a lot from validation to test** in both models (CNN 0.90 → 0.55, CNN-LSTM 0.76 → 0.44). Test fall precision stays high (0.77–0.84), so the models miss falls rather than raise false alarms. With 2 people per split, these numbers swing heavily.
- Fall is the easiest class. Sit and Stand are the hardest (small, slow movements that look alike in CSI).
- *(Added 29 Nov)* Accuracy was below the "always predict Fall" baseline (≈0.50), but macro-F1 was well above it (≈0.13), so the models did learn something. Participant ID2 has 640 of the 928 recordings (≈80% of training), and its falls were recorded on a different day from its other activities. Both were suspected of hurting generalisation; capping ID2 was later tested and didn't help (see `docs/EXPERIMENT_LOG.md`, CL4).

## 7. Next steps (as of 24 Nov; see `PIPELINE_GUIDE.md` for the current plan)
1. **LSTM (teammate):**
   - `git pull`, then build the data and check 2866 / 230 / 231.
   - Use `train_model(..., class_weights=class_weights)`.
   - Try `use_diff` / `augment`.
   - Pick the final run on validation macro-F1 and fall recall, then run the test set once.
2. **Leave-one-person-out evaluation (recommended next):** train on 9 people, test on 1, repeat 10 times, then average and report mean ± std for all three models. It's the only way to get trustworthy cross-subject numbers here, and the standard for WiFi sensing papers. It's a shared-pipeline change, so do it once the LSTM baseline exists.
3. Checkpoints (`.pth`, under 1 MB) and results now **are** committed to git (this changes the handbook rule). Never commit `data/`.
