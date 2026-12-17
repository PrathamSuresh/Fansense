# FanSense review session · 17 December 2026

## Handoff

Run `.\Launch_FanSense_Review.cmd` from the repository root on Windows. The [dashboard](review/dashboard/index.html) opens as a local file. The [presenter guide](PRESENTER_GUIDE.md) has the three-minute flow and four example shortcuts. The roughly 2 MB [demo bundle](review/dashboard/demo_data.js) contains packet-indexed signal summaries, verified crop coordinates, inventory, saved scores and source hashes for all 400 trials. Browser playback uses local assets and a nominal 100 packets/s. The explorer displays mean CSI amplitude and the actual smoothed motion trace. The CNN used all 52 channels of each crop. Dataset attribution and licence are in [LICENSE-DATA.md](LICENSE-DATA.md).

## Repository findings

The approved FanSense manifest contains 4 participants × 5 activities × 4 fan settings × 5 trials. The activities are fall, jump, sit, stand and walk (80 recordings each). Fan off, low, medium and high each have 100 recordings. The reviewed FanSense CNNs predict a single fall score. Jump, sit, stand and walk share the non-fall target. The original activity remains visible in the explorer. [Approved trial manifest](data/raw/FanSense/trial_manifest.csv)

| Source | What it evaluated | Review decision |
|---|---|---|
| [28c](notebooks/28c_motion_centered_windows.ipynb) | Uncentered, motion-peak amplitude crops in the three participant-held-out development folds. Mean fold AP 0.556161, 57/60 falls caught, 102/240 false alarms at its own threshold. | Historical baseline. [Matched comparison](outputs/model_improvement_28f/benchmark_comparison.csv) |
| [28f](notebooks/28f_csi_crop_mean_centered.ipynb) | The same held-out-person folds with per-crop per-channel mean centering. Each fold trained on 200 recordings and selected on the other 100; the saved 300 development scores also informed the threshold. | Current development benchmark. Per-person catches were Kowshik 13/20, Prady 16/20 and Vaseem 18/20. [Scores](outputs/model_improvement_28f/oof_predictions.csv) · [Fold metrics](outputs/model_improvement_28f/participant_metrics.csv) · [Selection](outputs/model_improvement_28f/selection.json) |
| [28g](notebooks/28g_csi_mean_centered_holdout.ipynb) | Randomly initialized 28f recipe refit for six epochs on all 300 development recordings. The refit had no validation or checkpoint choice, and used the frozen 28f threshold on Pratham's 100 recordings. | Historical unseen-participant holdout. Earlier work had already scored this participant. 28g failed its recall and balanced-accuracy acceptance criteria. [Protocol](outputs/model_improvement_28g/frozen_protocol.json) · [Scores](outputs/model_improvement_28g/holdout_recording_scores.csv) · [Metrics](outputs/model_improvement_28g/holdout_metrics.json) · [Receipt](outputs/model_improvement_28g/holdout_scoring_receipt.json) |
| [28h](notebooks/28h_csi_recording_crop_audit.ipynb) | Recovered all 400 inference crops and checked motion and packet timing. No fall had an independently verified start and end. | Crop boundaries show what the model saw. Coverage of the physical fall remains unknown. [Audit](outputs/model_improvement_28h/per_recording_audit.csv) · [Coverage](outputs/model_improvement_28h/fall_coverage.csv) |
| [28i](notebooks/28i_csi_refit_and_whole_recording.ipynb) | Compared previous fold models and the refit on historical Pratham scores. Whole-recording windows on the development folds averaged 0.366348 AP versus 0.629339 for 28f and gave no consistent improvement. | Retain 28f. The original fold models also ranked Pratham below their own validation participant, so the refit alone does not explain the transfer gap. [Development AP](outputs/model_improvement_28i/development_ap.csv) · [Refit diagnostic scores](outputs/model_improvement_28i/refit_diagnostic_predictions.csv) |

The dashboard reproduces the original 28f/28g operating points from saved scores. These notebooks and their source output directories were preserved as found. The `outputs/` links refer to the source artifacts in this workspace. The demo bundle carries their scores and provenance for offline playback in a fresh checkout.

## Seed 42 capture-block experiment

I chose a 50/25/25 split to hold out one full five-trial block for validation and one for test in each participant × activity stratum. Each stratum has four fan blocks. A capture block is identified by `participant_id`, `session_id`, `activity`, `fan_setting`, verified against the approved trial sequences and recorder logs. This granularity leaves all three participants and both classes in every partition. The wider participant/session labels `Kowshik/implementation01`, `Prady/implementation01`, `Vaseem/collection01`, and `Vaseem/implementation01` appear in all three partitions. Prady’s `implementation01_redo1` block appears only in training. [10 Dec capture log](hardware/SESSION_LOG_2026-12-10_Kowshik.md) · [11 Dec capture log](hardware/SESSION_LOG_2026-12-11_Kowshik.md) · [15 Dec capture log](hardware/SESSION_LOG_2026-12-15_Kowshik.md)

| Partition | Participants | Capture blocks | Recordings | Falls | Non-falls |
|---|---|---:|---:|---:|---:|
| Training | Kowshik, Prady, Vaseem · 50 each | 30 | 150 | 30 | 120 |
| Validation | Same three · 25 each | 15 | 75 | 15 | 60 |
| Test | Same three · 25 each | 15 | 75 | 15 | 60 |

The split was saved before training. The run verified native/export packet correspondence and audited 300 exact decoded recording fingerprints and all 60,387 possible contiguous 100-packet windows at stride 1. It found zero exact duplicate sources and zero exact windows shared by different sources. A source and all of its crops and jitter variants follow its block assignment. Pratham’s recordings and scores were absent from the split, scaler, optimization, checkpoint choice and threshold sweep. The test captures were decoded for integrity and duplicate checks before training. Model scoring on test took place after the checkpoint and threshold were saved. [Protocol](results/fansense_review_seen/protocol.json) · [Frozen split CSV](results/fansense_review_seen/split_manifest.csv) · [Experiment script](review/seen_split.py)

I kept the 28f architecture and one-crop inference, the ±8 training-only packet jitter, the train-only clip/median/IQR scaler, hard-target BCE, AdamW, batch size 32, 25-epoch scheduling horizon, and patience of six. The script simplifies the notebook’s pooling over a singleton crop to the mathematically equivalent crop logit. Training used float16 AMP on the NVIDIA GeForce RTX 5060 Laptop GPU with PyTorch `2.14.1+cu130`. The lowest validation BCE was `0.2645948920647303` at epoch 7 of 13. The saved validation-only threshold `0.16926459223031998` maximized mean participant balanced accuracy subject to at least 50% recall for each validation participant. At that threshold validation caught 14/15 falls with 9/60 false alarms. [Validation scores](results/fansense_review_seen/validation_predictions.csv) · [Threshold sweep](results/fansense_review_seen/validation_threshold_sweep.csv) · [Training history](results/fansense_review_seen/training_history.csv) · [Pre-test selection](results/fansense_review_seen/selection_before_test.json) · [Checkpoint](results/fansense_review_seen/seen_28f_seed42.pth) · [Console](results/fansense_review_seen/training_console.txt)

## Results at the recorded thresholds

| Evaluation | Operating threshold | Accuracy | Balanced accuracy | AP | Falls caught | False alarms | TP / FP / FN / TN |
|---|---:|---:|---:|---:|---:|---:|---:|
| Seen participants, held-out capture blocks | 0.16926459223031998 | 86.6667% | 84.1667% | 0.817521 | 12/15 | 7/60 | 12 / 7 / 3 / 53 |
| All-non-fall baseline on seen test | Constant non-fall | 80.0000% | 50.0000% | 0.200000 | 0/15 | 0/60 | 0 / 0 / 15 / 60 |
| 28f unseen-participant development folds | 0.2327459305524826 | 79.0000% | 78.7500% | 0.629339 fold mean | 47/60 | 50/240 | 47 / 50 / 13 / 190 |
| 28g Pratham unseen historical holdout | 0.2327459305524826 | 79.0000% | 49.3750% | 0.315359 | 0/20 | 1/80 | 0 / 1 / 20 / 79 |

Balanced accuracy averages fall recall and non-fall specificity. Average precision is computed over ranked scores and stays fixed while the dashboard’s threshold changes. AP for the all-non-fall baseline uses tied constant scores and equals the test fall prevalence. The new split has higher observed accuracy, balanced accuracy and AP, and a lower false-alarm rate (7/60 versus 50/240) than the 28f development benchmark. The protocols differ in participant overlap, sample count, checkpoint validation and AP aggregation. The result measures prediction on held-out blocks from familiar participants, with broader session overlap, and does not establish transfer to other people or sessions. Pratham’s 79% raw accuracy is one point below his all-non-fall baseline. [New test predictions](results/fansense_review_seen/test_predictions.csv) · [New exact metrics](results/fansense_review_seen/test_metrics.json)

## Commands and verification

```powershell
.\.venv\Scripts\python.exe -u -m review.seen_split freeze
.\.venv\Scripts\python.exe -u -m review.seen_split train
.\.venv\Scripts\python.exe -X utf8 -m review.export_demo
.\.venv\Scripts\python.exe -m unittest discover -s tests
node --check review/dashboard/dashboard.js
node --check review/dashboard/demo_data.js
node review/verify_demo.mjs
```

The freeze and training commands preserve the existing frozen assignment and completed test output if invoked again. Use a separate working copy with an empty `results/fansense_review_seen` directory to replay both steps. Export requires the existing notebook score and audit artifacts listed in the [export script](review/export_demo.py). The exporter matched recordings to labels and saved scores, verified checkpoint hashes, recovered all 400 crop bounds and peaks against 28h, recomputed the operating-point metrics and matched the new score IDs to the test partition. All three archived 28f checkpoints also loaded into the experiment's fixed 73,873-parameter architecture.

The [browser verification](review/verify_demo.mjs) opened the launcher’s local HTML target in isolated Windows Edge with networking disabled and recorded zero HTTP(S) requests. It exercised navigation and browser Back, all four example outcomes, activity and fan filters, recording choice, both charts, playback and scrubbing, alternate saved scores, all three evaluation splits, one held-out-person fold, the confusion matrix and baseline, both threshold extremes, and restoration of the recorded operating point. I inspected the 1366×768 overview, recording view and evaluation captures and checked that a 700 px viewport had no horizontal page overflow. Windows reported no visible serial ports. The repository suite passed all 29 tests, and both browser scripts passed Node’s syntax checks.

## Remaining limitations

The data come from four people performing staged activities. Most trials are non-falls. The prototype expects a bounded recording to find its strongest motion peak. Continuous monitoring and event timing were outside these evaluations. The record-level fall label does not verify that the physical fall was inside a given crop. Person, capture conditions and room geometry can vary together. The tests cannot isolate the cause of Pratham’s weaker results. A new participant under a frozen protocol is needed for a new-person confirmation.
