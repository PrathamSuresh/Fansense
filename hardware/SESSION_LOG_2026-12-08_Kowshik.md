# FanSense integration session: 8 December 2026

Continuation of the [7 December hardware session](SESSION_LOG_2026-12-07_Kowshik.md).
No firmware changes or reflashing. Initial integration checks preceded the
user's subsequent sitting captures described below.

Implemented the previously missing connection from reviewed activity recordings
to model inputs:

- `src/data/load_fansense.py`: manifest-selected native/export pairs in
  participant/activity/fan folders; preserve activity/fan/session/attempt context.
- Only `approved` real activity records are selected. Dry runs/equipment/log
  folders, pending reviews and rejected attempts are excluded. Invalid approved
  files or duplicate approved retries stop the build.
- Verify 104-value exports against actual native packets and mapping provenance;
  use relative paths so recordings can move between computers.
- `hardware/tools/review_trial.py`: explicitly approve/reject/restore pending
  review in the manifest, preserving acquisition files and JSON snapshots.
- `src/build_fansense_dataset.py`: prepare `(N, 100, 52)` arrays. Small-pilot
  evaluation requires the existing model's training normalizer. Training mode
  splits by person and fits only training statistics. Metadata, selection and
  source hashes are saved. Existing output datasets cannot be overwritten.
- Shared preprocessing now preserves optional FanSense metadata; existing
  WiFall loading and packet processing are unchanged.

Validation uses synthetic protocol fixtures only for approval/filtering,
tampering, missing files, duplicate retries, fan metadata, portable paths,
evaluation normalization, participant separation and output preservation.
These fixtures are not participant recordings or model-performance results.

All **24 tests passed** with `.venv\Scripts\python.exe -m unittest discover
-s tests -v`, including the 12 existing tests. `git diff --check` passed.

At the initial integration checkpoint the participant manifest had zero entries. Read-only checks
against yesterday's dry-run manifest found two entries and excluded both as
equipment/log-directory data. No real data was approved, relabelled or copied
into training. Model predictions and transfer accuracy remain untested.

Full commands and review semantics:
[collection guide](../docs/CSI_DATA_COLLECTION.md#reviewed-recordings-to-model-inputs-8-december-2026).
Next: collect the first actual activity trial, review its movement/timing,
prepare evaluation arrays and run the existing checkpoint before scaling up.

## Recorder interaction and filename recovery

The user entered the new `collection01` command at the old recorder's readiness
prompt. The old implementation treated any non-q text as readiness, so it
continued `pilot01` instead of launching a new process. Only a blank Enter now
starts capture; nonempty text is rejected with instructions to quit before
running shell commands.

Native attempt01/02 names had become available while their earlier exports and
manifest history remained. Reusing those names caused conversion FileExistsError
and duplicate manifest IDs. Reservation now checks manifest history, native
files, converted CSVs and mapping JSONs before choosing an attempt number.
Three regression tests were added; the full **27-test suite passed**.

The latest pilot01 attempt03 captured 300 packets in three seconds (100 rows/s),
maximum device gap 31.439 ms, no malformed rows or restarts, successful export,
and no capture flags. It remains pending human activity review. Attempts01/02
retained native packets but failed conversion due to the existing export names.
No capture was automatically approved or relabelled as collection01.

Before reconciling the manifest, a complete original backup was saved under
`data/raw/FanSense/manifest_backups/`. The two explicitly rejected setup-test
history rows sharing reused IDs were archived there with an explanation. The
three current rows were selected by matching their capture JSON start times
and packet counts and remain pending review. Current selection check: three
entries, zero included. All existing native/export files were preserved.

Confirmed collection01 trial001 attempt01 was unused in both storage roots.
To start it, run the recorder command only at the PowerShell `PS ...>` prompt,
then press blank Enter at the program's readiness prompt.

## First completed activity block: ID0 sitting, fan off

The user completed collection01 trials001-005, each attempt01. Packet counts:
300, 305, 300, 303, 303. All five have clear capture flags and native/export
correspondence verified by the new loader's validation. Reviews remain pending;
capture-quality checks are not automatic human activity approval.

At the user's request, removed the three old pilot01 test recordings from the
active raw/converted directories by archiving their 15 companion files under
`logs/archived_setup/20261208_ID0_sit_off_ddc489db9c/`. That archive also contains
the pre-cleanup manifest and the three removed manifest rows. The active
manifest now contains exactly the five collection01 recordings. Checksums
confirmed the retained native files were unchanged. Each retained recording
has CSV/JSON/LOG files (15 files total for five recordings); converted storage
has five CSVs and five mapping JSONs. No recording data was permanently deleted.

## ID0 sitting, fan low: five successful trials

Completed collection01 trials001-005 with packet counts 298, 299, 299, 299,
301. Trial003 attempt01 had a 101.027 ms gap and failed the strict 100 ms
capture-gap check; trial003 attempt02 passed with a 34.758 ms maximum gap.
At the user's request, archived the failed attempt's raw CSV/JSON/LOG and
converted CSV/mapping under
`logs/archived_failed/20261208_ID0_sit_low_beefdeeddb/`, along with its manifest
row and the original manifest backup. The five successful low-speed captures
and exports were validated before and after cleanup; hashes confirmed retained
files were unchanged. Trial003 remains attempt02, preserving its retry history.
The active manifest now has ten recordings: five sitting/fan-off and five
sitting/fan-low for ID0. Reviews remain pending. Next fan condition: medium.

## Subsequent collection and walking/fan-low cleanup

The user subsequently completed sitting at medium/high, standing-up at all
four fan settings, and walking at off/low. There are now 50 active recordings
in the manifest (all ID0): 20 sit, 20 stand and 10 walk.

Walking/fan-low trial005 attempt01 failed with a 103.324 ms maximum gap.
At the user's request, its five raw/converted companion files were moved to
`logs/archived_failed/20261208_ID0_walk_low_da00456aec/`, preserving the original
manifest and removed row there. Trial005 attempt02 was retained. All five
remaining walking/low native/export pairs passed validation before and after
cleanup; retained file hashes were unchanged. Other manifest entries were
preserved, and no capture was automatically approved. Next: walking/fan medium.

## ID0 non-fall activity collection complete

Walking medium/high and jumping off/low/medium/high were subsequently collected.
The active manifest now has **80 ID0 recordings**: 20 sit, 20 stand, 20 walk,
20 jump, with no remaining capture-quality flags in the active rows.
Human activity reviews remain pending; this is collection progress, not model
performance or review approval.

Jump/high trial003 attempt01 failed with a 151.055 ms gap; attempt02 passed.
The failed attempt's five companion files and manifest row were archived under
`logs/archived_failed/20261208_ID0_jump_high_23b165469b/`, with a complete
pre-cleanup manifest backup. The five retained high-speed jump native/export
pairs were validated before and after cleanup; retained file hashes were
unchanged. Packet counts: 300, 301, 299, 304, 304. Remaining ID0 activity: fall
under the planned controlled simulation procedure, five trials per fan setting.

## Participant folder renamed by the operator

The operator renamed raw ID0 to Prady and the other empty raw participant
folders to Kowshik, Pratham and Vaseem. Updated the recorder to use validated
participant names from the collection plan (case-insensitive), with ID0 as a
legacy alias for Prady. Initialization now follows the plan rather than
recreating ID0-ID3 directories. The loader accepts safe named identifiers.
All **29 tests passed**, including named-participant initialization and loading.

Moved the converted ID0 folder to Prady after checking resolved paths. Updated
all 80 active manifest/summary participant references and relative/absolute
paths, plus mapping provenance source paths. Historical recording IDs and CSV
filenames retain the ID0 prefix; capture summaries retain
`participant_id_at_capture=ID0`. All 160 native/export CSV checksums were
unchanged. Metadata backups and migration plan are under
`logs/participant_rename_20261208_f99ac6a15b/`. The four named participants are
now configured; no ID mapping was guessed for the other empty named folders.

Fall recordings have not begun at this checkpoint. They require a rehearsed,
controlled staged-fall procedure on suitable protective matting with a helper;
uncontrolled falls or rushing to fit the timer were not recommended.

## End-of-session handoff and publication

Prady has 80 active non-fall recordings: five trials of sit, stand, walk and
jump under each of off/low/medium/high. All 80 native/export pairs passed file,
mapping and capture-summary checks. Activity reviews remain pending; no model
predictions or accuracy on these readings have been claimed. Fall recording
was deferred while discussing a properly supervised simulation and matched
non-fall controls with the same protective-surface/helper setup.

The user explicitly requested publishing today's readings and session work to
origin/main. The selected data package contains 402 files (about 32.78 MiB):
80 native CSV/JSON/LOG sets, 80 converted CSV/mapping sets, the active manifest
and collection plan. This explicit request overrides the usual dataset ignore
policy for these selected files only; `.gitignore` remains unchanged. Failed
attempts, setup tests, temporary migration scripts, metadata backups and local
Wi-Fi credentials remain excluded. Today's code, tests and documentation are
included; existing model/checkpoint/experiment files are outside this change.
