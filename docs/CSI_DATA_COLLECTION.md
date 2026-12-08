# FanSense CSI data collection

## Reviewed recordings to model inputs: 8 December 2026

Current participant folders are **Prady, Kowshik, Pratham and Vaseem**. The
recorder reads names from `collection_plan.json` and accepts case-insensitive
names, e.g. `--participant Prady`. The original ID0 participant is now Prady;
`--participant ID0` is an alias for Prady. The 80 earlier recording filenames
retain their original ID0 prefix as historical recording IDs, while active
manifest and summary participant fields/paths consistently identify Prady.
Their CSV contents were preserved. Other old-ID aliases were not guessed.

The FanSense loader is `src/data/load_fansense.py`. It uses the native
`trial_manifest.csv` to select records and follows each CSV's
`ID*/activity/fan/` path into the separate converted root. The existing WiFall
loader and baseline dataset remain separate.

Only manifest rows marked **approved** are included. Dry-run/equipment sessions
and data under `logs/` are excluded even if marked approved. Pending and rejected
attempts are skipped. An approved entry with quality flags, missing or mismatched
files, unknown conversion provenance, or different native/export values stops
the build. Two approved attempts of the same participant/activity/fan/session/
trial are an error; reject the superseded attempt explicitly.

The human review is about whether the intended movement occurred during the
capture. Successful packet checks alone do not approve an activity label.
Do not approve yesterday's dry runs. Stop the recorder before editing reviews.
After inspecting a real capture, substitute its exact filename stem below:

```powershell
python hardware/tools/review_trial.py --recording-id RECORDING_ID --status approved --note "Intended activity and timing checked"
```

Use `--status rejected` for a wrong movement or unusable trial; `pending_review`
can undo a review decision. This updates the manifest atomically, preserving
raw CSVs, exports and the capture-time JSON. The manifest is the current review
authority; JSON retains its original `pending_review` snapshot. Review notes
are appended to manifest notes. To inspect selection without writing model data:

```powershell
python src/build_fansense_dataset.py --check-only
```

For a one-person/small pilot evaluated with existing WiFall-trained checkpoints,
use the exact normalizer from the checkpoint's training dataset:

```powershell
python src/build_fansense_dataset.py --mode evaluation --normalizer data/processed/WiFall/normalization_stats.npz --output data/processed/FanSense_eval_pilot01
```

This writes `X_evaluation.npy` shaped `(windows, 100, 52)`,
`y_evaluation_encoded.npy` (fall=1, not-fall=0), window and recording metadata,
the selection report, normalization statistics, label map and dataset config.
The config records source paths, manifest/normalizer hashes and compatibility
limits. Evaluation **never fits normalization on the pilot/test recordings**.
This command prepares arrays; it does not run a model or produce accuracy.
If using a different checkpoint, supply that checkpoint's matching training
normalizer. No approved data means no arrays are created.

Later, with at least three people and both classes in each participant split:

```powershell
python src/build_fansense_dataset.py --mode training --output data/processed/FanSense_train_pilot01
```

Training mode keeps participants wholly in train/validation/test, fits statistics
on training packets only, and writes the existing dataloader's
`X_train.npy`, `X_val.npy`, `X_held_out_test.npy` and matching encoded labels.
Every window retains participant, activity, fan, session, trial, attempt and
source paths, plus its start/end packet indices. Own participant IDs are local
to `source_dataset=FanSense`; they are not the WiFall people with the same IDs.
An output directory must be empty: use a new run name rather than overwriting
an earlier build.

Windows use 100 packets with stride 50, without timestamp resampling. Trial
activity labels are inherited by windows and are not fall-onset annotations.
Exact WiFall physical subcarrier ordering and cross-environment accuracy remain
unverified. Raw and converted data directories are never overwritten by the
builder. All outputs under `data/` remain excluded from Git and need backup.

## Four-person pilot: 7 December 2026

### Acquisition fix and current commands

Use the [current hardware workflow](../hardware/README.md#current-collection-workflow-7-december).
The final collection path uses laptop-generated, paced UDP forwarded by the
router to one ESP32-S3. The router remains the measured 2.4 GHz transmitter.
This avoids the observed legacy-rate ICMP reply problem without requiring
router admin access. The two USB-C sockets are interfaces on one board, not two
ESP32 devices. Use COM/UART, currently COM3.

The final 180-second equipment capture measured 100.261 CSI rows/s (18,047
packets), zero malformed rows, zero queue drops and zero board restarts. One
752 ms gap remains; the recorder saves and retries any three-second attempt
that fails its gap or other capture checks instead of counting it toward five.
The subsequent full recorder workflow saved 301 packets in three seconds and
created the 52-subcarrier export with no capture-quality flags. These are
equipment checks, not labelled participant recordings. See
[the session evidence](../hardware/diagnostics/session_2026-12-07.json).

The recorder automatically discovers the board IP, starts the traffic source,
checks reception, then runs the prompted countdown/trials. Native 128-value
LLTF CSVs remain under `data/raw/FanSense/ID*/activity/fan/`; documented
104-value exports go separately under `data/processed/FanSense_packets/` with
the same relative paths. Acquisition validation uses only `logs/`, never fake
activity recordings. The exported packets pass the existing 52-subcarrier
decoder; exact WiFall acquisition-side ordering and model transfer performance
must still be assessed on the labelled pilot.

The sections below retain the original pilot counts and historical notes;
current commands above supersede the earlier router-ping diagnostics.

Use `hardware/tools/record_trials.py` from the repository root. Full commands,
outputs and controls are in [the hardware guide](../hardware/README.md#record-the-four-person-pilot).

- Participants: ID0, ID1, ID2, ID3 (collection IDs, distinct from WiFall people).
- Each person: five trials each of fall, jump, sit, stand and walk = 25 trials.
- Initial fan-off pilot: 4 x 5 x 5 = 100 three-second recordings (five minutes of
  recorded signal, excluding preparation, rest and repeats).
- All four fan conditions, if the pilot works: 4 x 5 x 5 x 4 = 400 recordings.
- Five repetitions of each activity means 20 fall and 80 not-fall recordings per
  fan setting. This is a 1:4 binary class ratio, not an evenly balanced dataset.
  Keep the five activity labels; report recall and false alarms rather than
  relying on accuracy (always predicting not-fall would score 80%).

This is a collection/process pilot, not evidence that four people are enough
for training a robust model. Check packet quality, activity timing and fan
effects first; decide expansion from those results. For later generalization
experiments, add participants and separate sessions, and keep every person's
recordings together when splitting data. Never split overlapping windows from
one trial randomly between training and test.

Preparation happens outside each three-second interval. Operator presses Enter,
calls out the countdown/GO, and the participant performs one agreed movement.
For sit/stand/fall, finish and hold the final position until STOP, then return to
the start position outside the recording. Falls require the planned controlled
procedure and mattress. Use consistent instructions, and record mistakes or
movement timing in the manifest's notes/review fields. The program does not
detect movement onset or verify that the participant performed the right action.
Recordings retain an activity-level label; any window-level event labelling
still needs review, especially preparation/stillness around a fall.

Initialization creates `data/raw/FanSense/ID0` through `ID3`, with five activity
folders under each. Every activity has `off`, `low`, `medium` and `high`
subfolders (80 fan folders total). `--fan` selects the folder automatically,
for example `ID0/sit/off/`. It creates a header-only `trial_manifest.csv` and a plan,
without empty trial CSVs or fabricated data. One recording creates a CSV, raw
serial log and JSON diagnostics. The recorder preserves native CSI payloads
and exports a separate 104-value copy from the LLTF-only firmware.
Do one equipment trial before asking everyone to complete the pilot.

Research reference: the [WiFall collection description](https://github.com/RS2002/KNN-MMD/blob/main/WiFall/README.md)
specifies about 100 Hz and 52 complex subcarriers. Inspection of all 928 local
released recordings found a median device-timestamp span of 2.988063 seconds,
252 packet rows and about 84.11 received rows/s. Our three-second trial duration
follows the released files; the proposed countdown is our procedure. The
[paper](https://arxiv.org/html/2412.04783v3#S4.SS1) describes nominal one-second,
100-point model inputs. Host serial receipt times and RF arrival times differ;
retain device timestamps for rate analysis.

The earlier notes below describe historical sessions and the original plan.

## Update: 4 December 2026

Firmware and laptop capture tools are now under [hardware/](../hardware/README.md).
HT-LTF and promiscuous mode are enabled. The saved 60-second capture after enabling
promiscuous mode contains 337 CSI rows, with samples in every five-second interval;
the user also reported continuous live output. Long-duration stability and the
intended 100-row/s rate remain unverified. HT payloads are now typically 256 values;
conversion to the pipeline's 104-value input still needs validation. See the
[4 December session log](../hardware/SESSION_LOG_2026-12-04.md).

The sections below preserve the 3 December baseline and collection plan.

## How one sample reaches the laptop

One ESP32-S3 connects to the home router on 2.4 GHz and pings its gateway. The router transmits Wi-Fi frames back over the air. On the ESP32, the CSI callback receives channel measurements for eligible frames and checks the source address against the connected access point. Each accepted measurement is printed over USB serial as one line beginning with `CSI_DATA,`. A long row can wrap across several lines on screen. Count complete CSI rows when measuring sample rate. A green `PING: router replied` message records a successful ping and carries no CSI values.

## Working setup on 3 December 2026

- **Receiver and serial link:** One ESP32-S3, connected to the Windows laptop by USB. The CH343 serial port was COM3.
- **Firmware:** ESP-IDF v5.5.6, Espressif's `csi_recv_router` example. The working project was `D:\desktop\esp-csi\examples\get-started\csi_recv_router`.
- **Diagnostic settings:** 10 pings per second, 512-byte payload, Wi-Fi power saving disabled. The capture target for the study is about 100 usable CSI rows per second.
- **Observed output:** The final pasted log contained 69 ping replies and 13 CSI rows, with no ping timeouts or source-filter skips logged. Capture was intermittent. Labelled participant recording has yet to begin.

## Planned trial procedure

1. Fix the router and ESP32 approximately 2-3 m apart at the same height. Record their positions and the participant's activity area so the layout can be repeated.
2. For each participant, record separate trials of fall, jump, sit, stand and walk under fan-off, low, medium and high conditions. Keep the geometry fixed between fan settings. The planned fall trials use a mattress.
3. Use a serial recorder with a countdown and save one CSV per trial. Preserve the original activity label. For binary evaluation, fall maps to fall; jump, sit, stand and walk map to not-fall.
4. Keep a trial manifest with participant ID, session, activity, fan setting, device positions and a unique recording filename. The filename links the fan condition to the recording across repeated trials.

## Compatibility check before recording participants

The preprocessing guide describes a participant folder beginning with `ID`, an activity subfolder and one CSV per recording. A proposed path is `ID1/walk/session01_fan_off_trial01.csv`. The activity stays in the folder name while the filename and manifest preserve the fan condition.

The observed firmware rows reported a 128-value CSI payload. The WiFall pipeline expects 104 values representing 52 complex subcarriers. Verify the subcarrier selection and ordering against a WiFall sample before writing the recorder. Test a short capture with the unchanged preprocessing script and measure actual CSI rows per second from packet timestamps. Both compatibility and sustained capture remain open.

**Next session:** Measure a longer capture and validate subcarrier conversion
before labelled recording. See the [4 December handoff](../hardware/SESSION_LOG_2026-12-04.md),
the [3 December log](log_session_3rd_Dec.md) for earlier history, and the
[WiFall dataset guide](BUILD_WIFALL_DATASET_GUIDE.md) for the preprocessing layout.
