# FanSense hardware

One ESP32-S3 receiver connects to a 2.4 GHz router and prints CSI over CH343 USB
serial. This machine uses COM3 at 921600 baud, through the board's COM/UART
socket. A CSI sample begins with `CSI_DATA,`.

The station configuration in [wifi_link.c](firmware/esp32s3_csi/main/wifi_link.c) now pins connections to the
intended room AP BSSID **0C:EF:15:FC:D8:2E** (15 December). Other radios with
the same SSID are excluded. The channel is discovered automatically; it is
currently 8, rather than the historical channel 9. Changing the intended AP
requires updating that BSSID and rebuilding/flashing the firmware. Wi-Fi
credentials remain in the local ignored configuration.
See the [15 December connection verification](SESSION_LOG_2026-12-15_Kowshik.md).

Current active dataset after the user-requested cleanup on 15 December:
Prady, Pratham, Kowshik and Vaseem each have exactly 100 passing recordings,
20 per activity and five per activity/fan combination (400 total). All 15
failed extra attempts were removed from active files and the manifest, with
verified recovery copies under ignored `logs/archived_failed/`. The 2,000
surviving recording/export files retain their checksums. See the
[active dataset report](diagnostics/active_collection_2026-12-15.json) and
[current SHA256 inventory](diagnostics/active_collection_2026-12-15_checksums.csv).
The cleanup and final Vaseem blocks are local changes and have not been pushed.
Activity/event review and matched non-fall controls remain pending.

Earlier 15 December collection update, before cleanup: Kowshik completed all 100 planned
three-second recordings (five trials per activity/fan combination), with
29,948 packets passing capture checks. Three failed jumping attempts remain
saved and flagged alongside their successful retries. Native/export and raw-log
audits passed; activity/event review, matched mattress/occupancy non-fall
controls and a separate DataHub backup remain pending. The
[15 December session log](SESSION_LOG_2026-12-15_Kowshik.md) records the full audit.

The 15 December publication snapshot includes all 403 manifest attempts:
Kowshik 100 passing / 3 flagged, Prady 100 / 0, Pratham 100 / 5 and Vaseem
90 / 5. It includes native recordings, companion logs, converted exports and
mapping provenance, with a [verification report](diagnostics/collection_2026-12-15.json)
and [SHA256 inventory](diagnostics/collection_2026-12-15_checksums.csv).
All activity/event reviews remain pending; this snapshot is not approved
training data. Vaseem's remaining medium/high staged-fall blocks are absent.

Local completion before cleanup on 15 December: Vaseem's medium/high staged-fall blocks
are now recorded and verified, bringing him to 100 passing captures and seven
flagged attempts. All four participants now have their 100 planned passing
captures (400 total); no planned acquisition block remains missing. See the
[completion report](diagnostics/vaseem_completion_2026-12-15.json) and
[Vaseem checksum inventory](diagnostics/vaseem_completion_2026-12-15_checksums.csv).
These final blocks and the updated manifest are local changes following the
403-attempt Git publication snapshot above; they have not yet been pushed.
Activity/event review and matched surface/occupancy non-fall controls remain
pending.

The publication and completion reports above describe historical snapshots
that retain failed attempts. Use the active dataset report and inventory for
the current 400-recording collection after cleanup.

## Current collection workflow (7 December)

Today's handoff: [7 December session log](SESSION_LOG_2026-12-07_Kowshik.md), including
the user's dry-run results and commands to resume.

The [8 December review and dataset workflow](../docs/CSI_DATA_COLLECTION.md#reviewed-recordings-to-model-inputs-8-december-2026)
now connects approved recordings to model-input arrays. Run
`python src/build_fansense_dataset.py --check-only` from the repository root to
inspect selection; dry runs are excluded.

The old router-ping path delivered only 0.3-0.52 CSI rows/s. Radio diagnostics
showed almost all router-to-board ping traffic at legacy 802.11b rates. IDF
5.5.6 rejects a GN-only station protocol bitmap, and forcing board TX to OFDM
did not force the router's reply rate. The working alternative is **paced
unicast UDP from the laptop, through the router, to the ESP32**. The router
remains the measured radio transmitter. No second board or router admin login
is required; the laptop and ESP32 must be on the same LAN. This is a documented
change to WiFall's traffic-generation procedure, not an identical reproduction
of its ping setup.

Firmware now provides a UDP receiver on port 5555, LLTF-only / 20 MHz capture,
a 128-sample queue and a dedicated buffered UART output task on core 1. Only CSI from
the associated AP addressed to this receiver is queued, excluding other
clients' traffic. The output task yields between rows. It prints each
CSV row in one write outside the Wi-Fi callback. Per-ping success logging is
disabled; router ping generation is not used in the current application.
The final firmware captures directed traffic with promiscuous mode disabled
and preserves native integer CSI without the optional gain-compensation calls.
The COM/UART console has no secondary native-USB mirror. Wi-Fi credentials
remain in local, ignored menuconfig settings, never in source control.

Run the **single command** below from the repository root for one sitting pilot
trial; use the existing ESP-IDF Python environment on this machine:

```powershell
& 'D:\Espressif\python_env\idf5.5_py3.11_env\Scripts\python.exe' hardware/tools/record_trials.py --participant ID0 --activity sit --trials 1 --fan off --session pilot01 --port COM3
```

The program discovers the board IP from its periodic USB status, starts UDP at
100 packets/s, checks reception for five seconds, then prompts the operator.
Enter starts the countdown and three-second capture; it stops automatically.
Omit `--activity sit --trials 1` for all five activities, five trials each.
An attempt with a failed capture check is saved but does not advance the trial
number. The next readiness prompt repeats that trial; press Enter when ready.
Closing the recorder also stops its traffic generator. The laptop should remain
connected to this router throughout. `--esp-ip` overrides discovery, `--rate`
changes the target and `--no-traffic` is for independently generated traffic.

Raw recordings: `data/raw/FanSense/ID0/sit/off/`. A separate export under
`data/processed/FanSense_packets/ID0/sit/off/` contains 104 values / 52 complex
subcarriers, with conversion provenance in a mapping JSON. The converter
selects LLTF bins +1..+26,-26..-1 and swaps native imaginary/real pairs to the
decoder's real/imaginary convention. DC and 11 guard bins were zero in all
5,752 real packets inspected. All 5,752 exports passed the existing validator
and decoder, yielding `(5752, 52)` amplitudes. WiFall's exact acquisition-side
bin mapping is unpublished; this is documented shape compatibility, not proof
of equal model accuracy across environments. Activity labels and capture gaps
still require pilot review. No validation traffic is placed in the labelled
participant dataset.

For an automatic equipment check without participant labels:

```powershell
python hardware/tools/validate_receiver.py --port COM3 --seconds 60
```

It starts/stops controlled traffic itself and saves native packets and a quality
summary under ignored `logs/`. The final three-minute run received **18,047 rows
at 100.261 rows/s**, with zero malformed rows, queue drops or board restarts.
It contained a 752 ms device-timestamp gap, so the strict gap check failed.
The recorder rejects affected three-second attempts and prompts a retry.
An end-to-end three-second equipment trial then saved 301 packets, exported
52 subcarriers, and passed every capture check (maximum gap 38.85 ms).
See [the measured session evidence](diagnostics/session_2026-12-07.json).

```text
hardware/
  README.md
  esp_idf_shell.cmd                Windows environment launcher
  requirements.txt                Laptop serial dependency
  firmware/esp32s3_csi/
    CMakeLists.txt
    sdkconfig.defaults            Configuration without router credentials
    dependencies.lock             Versions from the flashed project
    LICENSE                       Upstream ESP-CSI license
    main/
      app_main.c                  Current board firmware source snapshot
      wifi_link.c                 Connection and pre-start radio configuration
      CMakeLists.txt
      idf_component.yml
  tools/diagnose_csi_serial.py     Timed capture; optional live output
  tools/record_trials.py           Countdown, three-second trials and manifest
  tools/csi_traffic.py             Paced laptop unicast UDP source
  tools/validate_receiver.py       Automatic equipment-only rate/stability test
  tools/convert_lltf.py            Documented 128-to-104-value export
  diagnostics/                    Compact diagnostic evidence
  SESSION_LOG_2026-12-04_Kowshik.md        Troubleshooting results and next steps
```

## Open ESP-IDF on Windows

From PowerShell at the FanSense repository root:

```powershell
cmd.exe /k .\hardware\esp_idf_shell.cmd
```

The launcher activates ESP-IDF 5.5.6 with the installed Python 3.11 environment
and enters this repository's firmware folder. Verify with `idf.py --version`.
Defaults use `D:\Espressif`. For a different installation, set `IDF_TOOLS_PATH`,
`FANSENSE_IDF_PATH` and `FANSENSE_IDF_PYTHON_ENV` before launching. Git must be
installed; this machine's ESP-IDF Git directory is also added to PATH.

If capturing with a separate Python environment, install pyserial from the
repository root with `python -m pip install -r hardware/requirements.txt`.
The existing ESP-IDF environment already includes it.

## First build of the repository copy

The board is now built and flashed from this repository. The older Desktop
`esp-csi` example remains separate. The commands below are for a fresh setup;
the current machine already has its target and local Wi-Fi credentials set.

Run one command at a time in the CMD shell opened above:

```cmd
idf.py set-target esp32s3
idf.py menuconfig
idf.py build
idf.py -p COM3 -b 921600 flash
```

In menuconfig, enter the 2.4 GHz router SSID/password under **Example Connection
Configuration**, save and exit. Continue only when each command succeeds.
Generated `sdkconfig` and `sdkconfig.old` contain credentials and are ignored.
The safe defaults contain no router credentials. Component Manager downloads
dependencies declared in `main/idf_component.yml`; ESP-IDF supplies the connection
helper from its `examples/common_components/protocol_examples_common` directory.
The current connection code reuses its menuconfig credential definitions and
performs radio setup in `main/wifi_link.c` before starting the Wi-Fi driver.

## See individual packets

In the activated CMD shell in the firmware folder:

```cmd
idf.py -p COM3 monitor
```

Press RST/EN **once** to observe startup, then leave the board untouched. Samples
look like `CSI_DATA,<id>,...,"[values]"`; long rows may wrap on screen.
Exit with **Ctrl + ]**. Close the monitor before capturing or flashing because
only one program can own COM3 at a time.
The monitor alone does not generate the paced UDP stream. Use
`validate_receiver.py` for an automatic rate test, or the recorder for trials.

## Save a timed capture

This low-level tool only listens. With the current UDP firmware it needs a
separate traffic source. Prefer `validate_receiver.py`, which starts and stops
that source automatically; the commands below remain useful for passive debug.

From that CMD shell in `hardware/firmware/esp32s3_csi`:

```cmd
python ..\..\tools\diagnose_csi_serial.py --port COM3 --seconds 60 --live
```

Or from PowerShell at the repository root, using this machine's installed Python:

```powershell
& 'D:\Espressif\python_env\idf5.5_py3.11_env\Scripts\python.exe' hardware/tools/diagnose_csi_serial.py --port COM3 --seconds 60 --live
```

When `Listening` appears, keep the board running without pressing RST. For a
steady-state test, allow Wi-Fi to reconnect after flashing before starting.
`--live` displays
raw serial lines while saving; omit it for a quiet capture with a final summary.
The script does not reset or flash the board. It finishes after the requested
duration (default 45 seconds).

Outputs are repository-root `logs/csi_diagnostic_<date>_<time>.log` and `.json`.
The raw log prefixes each line with host elapsed seconds; the JSON contains CSI
counts, ping replies/timeouts, filter messages, formats and five-second counts.
Filter messages are not a count of skipped packets: firmware logs the first
skip and every 50th. Logs are ignored by Git and may contain network identifiers.

## Diagnostic history and remaining work

7 December equipment check: COM3/CH343 completed a 60.14-second capture with
518 ping replies, zero ping timeouts and only 20 CSI rows. The capture includes
a restart; after reconnecting, the source filter's rejected counter reached
950. Twenty-two filter log messages are not a count of rejected packets.
The board connected to the intended AP on channel 9 / 20 MHz and obtained IPv4.
Raw evidence is in ignored `logs/csi_diagnostic_20261207_183336.*`.

Added diagnostic fields to the existing rate-limited filter message: rejected
source MAC, expected AP MAC, rate, signal mode and payload length, plus the
selected AP at CSI initialization. The AP filter and acquisition settings are
unchanged. This instrumentation must be flashed and measured before drawing a
conclusion about why the accepted CSI rate is low. It is not a rate fix.

The follow-up `183925` capture recorded 31 CSI rows in 60.12 seconds, 600 ping
replies and one timeout. The rejected-source samples included multiple different
MACs. These sampled messages cannot establish the identity or distribution of
all rejected sources, and removing the AP filter would mix wireless links.
Added an ESP32-S3 `CSI_RX_DIAG` report every five seconds. A lightweight
promiscuous callback counts unicast data frames transmitted by the selected AP
to this station, grouped into CCK, legacy OFDM and HT. It also reports AP and
other-source CSI callback counts. Radio frame counts include retries and cannot
be treated as unique ping replies. AP CSI counts include more than the selected
unicast frame population, so the counters are not one-to-one matches. No
packet payloads are copied by this additional callback. Flash and capture this
instrumentation to determine whether the ping traffic arrives using a radio
format that does not yield the expected CSI. The driver/router cause remains
unproven; ping frequency, CSI configuration and source filtering are unchanged.

The `184608` follow-up captured 18 CSI rows / 60.08 seconds, 600 ping replies
and no timeouts. Across 12 five-second radio reports, totals were 607 AP-to-STA
unicast data frames: 601 at legacy 802.11b rates (the `cck` counter, which also
includes 1/2 Mbps DSSS), zero legacy OFDM and six HT. AP CSI callbacks totaled
18, other-source callbacks 1935. Reports straddle the capture boundaries, so
their frame totals are not an exact count of that capture's unique ping replies.
Nevertheless, about 99% of the selected radio frames using legacy 11b rates is
strong evidence for the missing OFDM CSI on this link.

An earlier proposed controlled test was to select the router's `11n only` mode if
available, retain 20 MHz and the existing SSID/password, then let the board
reconnect and repeat a 60-second capture. The
[standard Archer C5 V2 guide](https://static.tp-link.com/resources/document/Archer_C5_V2_UG.pdf)
lists this mode; ISP firmware may differ. This remains an experiment until
measured. That proposed comparison would keep firmware at 10 pings/s. If AP radio traffic
becomes OFDM/HT and CSI follows the controlled traffic, then separately raise
the traffic target toward 100/s and address serialization throughput. Do not
expect 100 controlled ping-derived CSI measurements/s while configured for only
10 pings/s. Unrelated promiscuous traffic is not a replacement for this link.

- Earlier baseline: 10 pings/s, 512-byte payload; Wi-Fi power saving disabled.
- Earlier baseline: LLTF and HT-LTF enabled; STBC-HT-LTF2 disabled.
- Promiscuous mode enabled after CSI initialization; the AP MAC filter remains.
- C firmware runs on the ESP32. Python runs on the laptop.
- The latest saved 60-second capture contains 337 CSI rows, with samples in
  every five-second interval. The user later reported continuous live output.
  Long-duration stability remains unverified; the full capture averaged about
  5.6 rows/s including startup/reset, below the intended 100 usable rows/s.
- Promiscuous capture may include AP traffic beyond ping replies, so the ping
  frequency does not establish a controlled CSI sampling rate.
- Earlier HT rows typically contained 256 signed CSI values. The WiFall pipeline
  expects 104 values (52 complex subcarriers); selection, ordering and CSV schema
  required a conversion. Current LLTF-only exports are described above.

A labelled trial recorder and documented LLTF converter are now available.
Review pilot quality and cross-environment model performance before expanding
collection. See the
[4 December handoff](SESSION_LOG_2026-12-04_Kowshik.md) and the
[collection plan](../docs/CSI_DATA_COLLECTION.md).

## Record the four-person pilot

Protocol update, 11 December 2026: fall captures are fixed at **three seconds**
for every participant in `record_trials.py`, including when all activities are
selected. `--seconds` controls non-fall captures only (default three seconds).
This controls acquisition duration, not the speed of the staged movement.
The staged-fall capture excludes getting up; recovery happens afterward without
rushing. Keep recovery/getting up separate from the staged-fall interval. All activity
labels remain pending human review; mark the actual event interval before
using still portions of fall trials as event-labelled model windows.
Record protective-surface and occupancy conditions, and collect matched non-fall
controls with the same setup. Historical captures are not rewritten.

Local collection status, 11 December: Pratham and Prady each have 100
capture-quality-passing recordings across all five activities and four fan
settings. Pratham's five failed attempts remain flagged separately. Prady's
failed/superseded attempts and old 80-recording session are archived locally;
his replacement medium-fall block uses session `implementation01_redo1` and
his other new blocks use `implementation01`.
Vaseem has 80 successful non-fall recordings and three flagged attempts.
Activity/event review remains pending, including matched protective-surface
controls for staged falls. See [the session handoff](SESSION_LOG_2026-12-11_Kowshik.md).

New raw captures, exports and local archives are ignored by Git by default.
Selected recording snapshots are explicitly added for publication; ignore rules
do not untrack published files. The 15 December snapshot includes all files
referenced by its manifest, plus the collection plan and conversion provenance.
Future captures and local archives still need separate backup/publication.
Store a full package in the shared DataHub as well; historical local archives
and equipment-only diagnostics are not part of the published recording snapshot.

Run from the repository root, in a Python environment with pyserial installed:

```powershell
python hardware/tools/record_trials.py --init-only
python hardware/tools/record_trials.py --participant ID0 --fan off --session pilot01
```

Use the participant names in `collection_plan.json` (currently Prady, Kowshik,
Pratham and Vaseem); `--participant ID0` is a legacy alias for Prady. Defaults are five trials of each
activity (fall, jump, sit, stand, walk), three seconds each. This is 25 trials per
person and 100 trials total for fan off. Repeating the same plan at low, medium
and high gives 400 trials across four fan settings. Start with fan off as the
pilot; these counts do not establish sufficient data for a generalizable model.

Use `--activity sit --trials 1` for the first single-trial equipment check. The
operator presses Enter when the participant is ready; the program counts down,
prints GO and sounds the terminal bell, records, then prints STOP. Bell sound
depends on terminal settings. The operator can call out the visible cues.
The serial reader continuously drains input during preparation/countdown, so
only complete lines received inside the recording interval are retained. Keep
the receiver running; do not reset between trials. Close ESP-IDF monitor first.

Only a blank Enter starts recording. To change session or run another command,
type q at the readiness prompt and wait for the PowerShell `PS ...>` prompt.
Pasting a command into readiness is rejected. Attempt IDs remain reserved by
manifest history and existing exports even if native files have been moved.

Each activity contains `off`, `low`, `medium` and `high` folders. The `--fan`
argument selects the destination automatically. Files go under
`data/raw/FanSense/ID0/sit/off/`, for example:

```text
ID0_sit_pilot01_fan_off_trial001_attempt01.csv
ID0_sit_pilot01_fan_off_trial001_attempt01.log
ID0_sit_pilot01_fan_off_trial001_attempt01.json
```

CSV contains parsed CSI rows with untouched payloads and firmware metadata,
plus UTC host timestamps and elapsed receipt times. LOG preserves serial lines
within the interval. JSON records trial metadata and quality diagnostics.
The Excel-readable `data/raw/FanSense/trial_manifest.csv` indexes all attempts;
`collection_plan.json` records the default pilot plan. Raw data remains ignored
by Git; back it up to the team's DataHub.

`--start-trial 3 --trials 3` records trials 3 through 5. Repeating a trial creates
a new attempt instead of overwriting the previous files. Use `--notes` to record
room/layout, fan model, activity instructions and mistakes. Keep the exact same
session ID when resuming. Press q at the readiness prompt to exit. Ctrl+C during
recording saves the partial attempt with an `interrupted` flag.

The recorder flags low rate (default threshold 80 rows/s), fewer than 100 packets,
long device gaps, resets and malformed rows. A failed startup reception check
stops before participant trials. Every saved attempt starts as `pending_review`,
with `model_ready: false`, until its activity label and capture quality are
reviewed. A zero-packet attempt is flagged and never treated as successful.
Only attempts passing capture checks and conversion advance the trial counter;
failed attempts remain saved for diagnosis. Human activity-label review is
still required before training. Native 128-value packets
are preserved; successful 104-value exports have separate files and mapping
provenance. Older 256-value captures are not silently cropped by this converter.

## Attribution

Adapted from Espressif ESP-CSI `examples/get-started/csi_recv_router`, local
upstream commit `8633d67152db2808f141cc1595970aa9cf406045`. Original source headers,
including the example's public-domain notice, are preserved. The upstream
repository's Apache 2.0 license is included. The top-level CMake file was
simplified for this standalone copy, and safe defaults were reconstructed from
the working build without router credentials. The original dependency lock
records ESP-IDF 5.5.6, `esp_csi_gain_ctrl` 0.1.5 and `cmake_utilities` 0.5.3.
