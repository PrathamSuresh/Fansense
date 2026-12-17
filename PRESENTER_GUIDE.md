# FanSense final review

From the repository root on Windows, run `.\Launch_FanSense_Review.cmd`. The launcher opens the [dashboard](review/dashboard/index.html) in your default browser. It plays back saved CSI traces and decisions using local files. Python, internet, CUDA and an ESP32 are unnecessary for playback.

## Three minutes

**0:00–0:45 · Overview.** “When someone moves, the Wi-Fi channel changes. The ESP32-S3 records CSI from the router. FanSense crops 100 packets around the strongest change, mean-centers each subcarrier, applies training-derived scaling, and passes the crop to a residual CNN.” The collection includes fall, jump, sit, stand and walk at four fan settings. The classifier predicts fall or non-fall.

**0:45–1:30 · Recordings.** Click **Open a detected fall**. On Vaseem’s low-fan fall, the shaded band covers packets 27–126 and the motion peak is at packet 77, using zero-based indices. Click **Play recording** or drag the packet cursor. Point to the separate activity label and model score (**0.97759**). Then click **Missed fall**. The same activity and fan setting on Pratham scored **0.00046** under the frozen holdout model. Then click **Same fall, new method**: notebook 31 scores the same recording **0.93** (caught). The peak is measured from CSI. The physical fall interval was unavailable.

**1:30–3:00 · Evaluation.** Click **Evaluation** and select **Familiar people, new recordings**. Show **12/15 falls caught**, **7/60 false alarms**, and **84.2% balanced accuracy** against the 50.0% all-non-fall baseline. Select **New person: Pratham**, where the frozen model caught **0/20 falls** with **1/80 false alarms** and **49.4% balanced accuracy**. Raw accuracy on Pratham was 79%; the always-non-fall classifier gets 80%. Then select **New person, fan-off calibration** (notebook 31): **48/60 falls caught** with **12/240 false alarms** across all four people in turn. If time permits, show that moving the threshold changes TP, FP, FN and TN, then click **Reset threshold** before citing results.

**One sentence on the split.** “The seen-participant test holds out capture blocks from people the model already trained on, while the Pratham holdout measures transfer to a person excluded from training, where the frozen cutoff missed all 20 falls.”

## Verified recording shortcuts

| Dashboard button | Trial | Saved evaluation | Fall score | Binary decision |
|---|---|---|---:|---|
| **Fall caught** | Vaseem · fall · fan low · 1 | 28f fold with Vaseem held out | 0.97759 | Fall |
| **Missed fall** | Pratham · fall · fan low · 2 | 28g historical holdout | 0.00046 | Non-fall |
| **Same fall, new method** | Pratham · fall · fan low · 2 | Notebook 31, fan-off calibration | 0.92759 | Fall |
| **Correct non-fall** | Vaseem · sit · fan off · 3 | 28f fold with Vaseem held out | 0.00040 | Non-fall |
| **False alarm** | Pratham · walk · fan off · 1 | 28g historical holdout | 0.58213 | Fall |

The first four use the recorded threshold `0.2327459305524826`; the last uses notebook 31's threshold `0.5`. The 28f development benchmark at that threshold caught **47/60 falls** with **50/240 false alarms**, **78.75% balanced accuracy** and **0.629 mean fold AP**. Its held-out-person scores were also used for development checkpoint and threshold selection. See the [review session log](REVIEW_SESSION_LOG_2026-12-17_Kowshik.md) for exact counts and methods.
