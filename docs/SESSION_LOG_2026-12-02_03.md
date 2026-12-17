# FanSense session log: 2–3 Dec 2026

**Author:** Pratham S (Pratham Suresh).

Night of 2 Dec (~11:58 pm) to 3:15 am on 3 Dec, results written up on 3 Dec at 11 am. Run-by-run numbers are in `EXPERIMENT_LOG.md`; the plan from here is in `NEXT_STEPS.md`.

## 1. Checked Pradhyumna's pull (commits d8f9c56, e499f78, 7b0c2a0)
- Pull was a clean fast-forward. New: notebooks 10–21 (ESP-Fi and multi-source pretraining + transfer learning), `src/build_espfi_dataset.py`, `src/build_csihar_dataset.py`, `src/build_multisource_pretrain.py`, new `results/` folders. README: one-line name fix for Kowshik.
- ~97 files showed as "modified" locally: Windows line-ending differences only (no real changes). Not committed.
- **Problem found:** the commit had overwritten Pratham's CNN-LSTM `binary_run1` (results + checkpoint) with a weaker run (fall recall 0.917 → 0.686, accuracy 0.775 → 0.723). Cause: a run name (`binary_run1`) was reused.
- **Fixed:** Pratham restored the original files from commit f88a595 and pushed ("Restore original CNN-LSTM binary_run1 results").
- Notebook 15 still shows old output copied from Pratham's notebook 09 (Windows `c:\Users\prath` path, binary_run1 numbers). It started as a copy of notebook 09; the outputs were never rerun. Pradhyumna should rerun it or Clear All Outputs.
- Who named what: Pratham set `binary_run1` in notebooks 07–09 on 29 Nov (commit 8053d81); Pradhyumna set the names in notebooks 10–21.

## 2. Run-name fixes (pushed)
- Notebooks 07, 08, 09: `RUN_NAME = "binary_run2"`, so rerunning them can't overwrite `binary_run1`.
- Notebooks 07, 09: last cell now `BEST_RUN = RUN_NAME` (it used to always retest `binary_run1`). Notebook 08 already used `RUN_NAME`.
- Every notebook 10–21 has a unique run name within its model folder (checked).

## 3. README updates (pushed)
- New **Phase 2: Transfer Learning** section: datasets, build commands, run order for routes A (ESP-Fi, notebooks 10–15) and B (multi-source, 16–21).
- New **Results** table (WiFall held-out test, 2 unseen people, 231 windows) with all runs.
- Folder layout, Getting Started (new `RUN_NAME` rule) and Project Status updated.
- New **References and Acknowledgements**: WiFall / KNN-MMD (Zhao et al., IEEE TMC 2025), ESP-Fi HAR (Wen et al., Ad Hoc Networks 2026, CC BY 4.0), CSI-HAR (Fard Moshiri et al., Sensors 2021), CSI-BERT2 (Zhao et al., IEEE TMC 2025, Apache 2.0), ResNet (He et al., CVPR 2016).

## 4. Credit / permission findings
- WiFall, KNN-MMD and CSI-BERT2 are all by the same group (Zijian Zhao, Guangxu Zhu et al., Shenzhen Research Institute of Big Data / CUHK-Shenzhen).
- CSI-BERT2 weights on Hugging Face: Apache 2.0 → free to use with citation and license notice.
- KNN-MMD GitHub code: no license → don't copy; we wrote our own ResNet-18 instead.
- Credit in: README references, report/paper reference list + methods text, header comment of any adapted code file.

## 5. Two new models (pushed, commit aa3d164)
- `src/models/resnet.py`: our own ResNet-18 (11.2M params). Each window = 1-channel 100×52 image, per-window normalisation, same augmentation as the CNN; same set-up as the WiFall authors' ResNet-18 but trained from scratch.
- `src/models/csi_bert2.py`: CSI-BERT2 encoder (adapted from the authors' Apache 2.0 code, credited at the top) + attention-pooling fall/not-fall head (5.4M params). `load_pretrained("RS2002/CSI-BERT2")` loads their weights (verified identical output to their code). Per-window normalisation as in their pretraining; timestamps generated inside.
- Their published weights are **only the encoder**, pretrained self-supervised (predicting/recovering CSI) on WiGesture, WiFall, WiCount. No fall head, so fine-tuning is needed.
- Notebook 22 (ResNet-18) and 23 (CSI-BERT2, `PRETRAINED` switch, separate learning rates: encoder 1e-4, head 5e-4). Both save as `binary_run1` in new folders `results/ResNet18/`, `results/CSI_BERT2/`.
- `requirements.txt`: added transformers, safetensors, huggingface_hub.
- Both tested end to end on real WiFall data before pushing.

## 6. Training results (test = 2 unseen people)
- **ResNet-18 `binary_run1`** (~37 min on laptop CPU): best epoch 3, stopped after 13. Fall recall 0.802, precision 0.729, F1 0.764, false alarm rate 0.327, accuracy 0.740. Weakest model; overfits after epoch 3.
- **CSI-BERT2 `binary_run1`** (~1 h on laptop CPU, finished ~3:15 am): best epoch 7, stopped after 17. Fall recall 0.876, precision **0.779**, F1 **0.825**, false alarm rate **0.273**, accuracy **0.805**. Best balance of all models: 5 more falls missed than the CNN-LSTM (15 vs 10) but 12 fewer false alarms (30 vs 42). Train accuracy reached 1.00 and validation loss jumped around, so it overfits fast.
- CNN-LSTM `binary_run1` still catches the most falls (recall 0.917).
- Pretraining caveat: CSI-BERT2's encoder was pretrained on WiFall, so it may have seen the test people's CSI without labels.

## 7. Found while writing up the results
- CNN and LSTM `binary_run1` were made on macOS. `load_wifall.py` sorts folder paths, and macOS sorts capital letters first, so WiFall's `Jump` folder comes before `fall` there. Same windows, different order: their scores are correct, but their `predictions.csv` rows don't line up with `window_metadata_held_out_test.csv` built on Windows. The per-activity breakdowns in the experiment log were matched to the macOS order (231/231 rows agree). Fix (sort by lowercase name) is on the next-steps list.

## 8. Things explained (for the team)
- Checkpoint = lowest **validation loss**, not highest recall. Rising recall + falling precision + rising val loss = overfitting towards "everything is fall".
- Early stopping waits `patience=10` epochs without improvement before stopping; a new best restarts the count.
- Fall precision = of the windows called a fall, how many really were falls. Fall recall = of the real falls, how many were caught.
- To catch more falls properly: change the decision threshold on the best checkpoint, chosen on validation.
- Validation rankings don't reliably predict test rankings with 2 people per split (LSTM was best on validation, CNN-LSTM on test).
- Reruns: change one thing (mostly in the notebook: lr, dropout, augment, seed, PRETRAINED), new `RUN_NAME`, log it. Edit `src/` only for new features, as off-by-default switches; `%autoreload 2` means editing `src/` during a run can affect the cells after training.
- Smaller learning rate for the pretrained encoder so fine-tuning doesn't wipe out what it learned.
- Bigger models are much slower on CPU (per epoch on one core: CNN ~4 s, CNN-LSTM ~5 s, LSTM ~21 s, CSI-BERT2 ~1.5 min, ResNet-18 ~2.5 min).
- Laptop sleep pauses training: sleep = Never, lid = Do nothing, keep it plugged in.

## 9. 3 Dec morning: improving CSI-BERT2
- **CNN-LSTM checkpoint restored.** The 2 Dec restore had brought back CL3's results but not `checkpoints/CNN_LSTM/best_model_binary_run1.pth`, which was still the weaker overwritten model. Restored from f88a595; it reproduces 111/121 falls and 42/110 false alarms exactly.
- **ESP-Fi HAR built on Pratham's laptop:** downloaded the 645 MB archive from github.com/AutoSmartGroup/ESP-Fi-HAR, extracted the 2,240 `.mat` recordings to `data/external_datasets/ESP_Fi_HAR/`, ran `src/build_espfi_dataset.py` → `data/processed/ESP_Fi_HAR/` (train 25,200 / val 5,040 / test 10,080 windows, 14% falls).
- **Notebook 25 + `src/evaluation/threshold_ensemble.py`:** thresholds and ensembles of 7 trained models, all chosen on validation. Best ensemble (CSI-BERT2 0.6 + LSTM 0.2 + LSTM multi-source TL 0.2, threshold 0.60): **test accuracy 0.835**, fall F1 0.846, false alarm rate 0.19. Single-model thresholds didn't help on test.
- **Notebook 24 (improved CSI-BERT2):** ESP-Fi stage → frozen-encoder warm-up → low learning rates (1e-5 / 1e-4) → augmentation, each behind a switch. Tested end to end with tiny data. `CSIBERT2Classifier` got an `augment` option (off by default, so notebook 23 and the old checkpoint behave exactly as before).
