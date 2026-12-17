# FanSense session log: 7 December 2026

Local session, Asia/Calcutta. Previous hardware session:
[4 December](SESSION_LOG_2026-12-04_Kowshik.md). Current instructions:
[hardware guide](README.md) and [collection plan](../docs/CSI_DATA_COLLECTION.md).

## Position at the end of this session

The repository firmware was built and flashed onto the single ESP32-S3.
Controlled laptop traffic through the router now produces about 100 CSI
measurements per second. The three-second recorder, file saving, capture checks,
retry handling and separate 52-subcarrier export were exercised on real hardware.
The user completed a successful dry run. Labelled participant collection and
model evaluation on the new dataset have not started.

Two USB-C sockets are interfaces on one ESP32 board, not two boards. Use the
COM/UART socket, currently CH343 **COM3**, at **921600 baud**. The laptop and ESP32
must remain on the same LAN. No router administrator login or second board is
required for this acquisition path.

## Setup and troubleshooting

- Identified the router as a TP-Link Archer C5. ESP32-S3 uses its 2.4 GHz network;
  a network name ending in `5g` alone does not verify the actual band.
- Initial firmware still targeted the example SSID `myssid`, producing repeated
  Wi-Fi disconnect reason 201. The local menuconfig was changed to the actual
  network, and the board subsequently connected. Credentials remain in ignored
  `sdkconfig`; passwords are not included in this log or source defaults.
- A successful build creates firmware binaries; it does not itself flash the
  board. The earlier `CSI_DATA,` text was output to expect, not a shell command.
- COM4 disappeared during the earlier native-USB diagnostic attempt. The COM/UART
  CH343 interface on COM3 worked. Device descriptions such as
  `USB-Enhanced-SERIAL CH343 (COM3)` are not commands.
- An earlier flash command was mistyped as `sidf.py`; the correct tool is
  `idf.py` in the activated ESP-IDF shell. ESP-IDF 5.5.6 and its Python 3.11
  environment were used for builds and flashing from this repository.
- The project's separate `.venv` lacked pyserial. Installed **pyserial 3.5**
  using `python -m pip install -r hardware/requirements.txt`, then verified its
  import and COM3 enumeration. The user's PowerShell `.venv` can now run the
  recorder directly.

## Acquisition diagnosis and changes

Successful ping replies were not a reliable measure of CSI reception. Earlier
60-second captures contained only 18-31 CSI rows (about 0.30-0.52/s), despite
roughly 600 ping replies. Radio diagnostics showed the router's generated
replies overwhelmingly used legacy 802.11b rates. A GN-only station protocol
bitmap was rejected by this ESP-IDF configuration; forcing the board's own
transmit rate did not force the router's reply rate.

The working traffic source is paced **laptop UDP -> router -> ESP32**, targeting
100 packets/s on UDP port 5555. The router remains the radio transmitter whose
channel the ESP32 measures. This changes WiFall's traffic-generation method;
it is not an identical reproduction of its ping setup.

Firmware changes in `firmware/esp32s3_csi/`:

- Added explicit Wi-Fi connection/radio setup in `main/wifi_link.c`.
- Select associated-AP CSI addressed to this ESP32, excluding other clients.
- Capture native integer LLTF-only payloads of 128 values on a 20 MHz channel.
- Queue 128 samples and serialize complete CSV rows in a buffered UART task on
  core 1, outside the Wi-Fi callback; yield between rows.
- Disable the secondary native-USB console mirror and per-ping success chatter.
- Disable promiscuous mode and optional gain-compensation processing in the
  final tested application. Intermediate versions had output drops and crashes;
  the final combination passed the measured three-minute restart/drop checks.
  This does not independently establish which removed feature caused a crash.
- Emit periodic IP/UDP/CSI status for automatic discovery and diagnostics.

Laptop tools added/updated in `tools/`: `csi_traffic.py`, `record_trials.py`,
`validate_receiver.py`, `convert_lltf.py` and `diagnose_csi_serial.py`.
The recorder starts traffic, discovers the board IP, performs a five-second
reception check, waits for Enter, counts down, captures three seconds, and saves
CSV/serial log/JSON plus an Excel-readable manifest. Failed capture attempts
remain saved, but the trial number advances only after capture checks and
conversion pass. Human review of activity labels remains necessary.

## Measured verification

| Capture | Duration | CSI rows | Host rows/s | Result |
|---|---:|---:|---:|---|
| Final receiver validation | 180 s | 18,047 | 100.261 | No malformed rows, restarts or queue drops; maximum gap 752.083 ms |
| Equipment-only recorder workflow | 3 s | 301 | 100.333 | No capture flags; 52-subcarrier export created; maximum gap 38.85 ms |
| User dry run, attempt 1 | 3 s | 300 | 100.000 | Rejected because maximum gap was 200.951 ms |
| User dry run, attempt 2 | 3 s | 296 | 98.667 | Capture checks passed; export created; maximum gap 59.654 ms |

The long capture passed rate and serial-integrity checks but **failed the strict
100 ms gap check**. Occasional network pauses remain; the recorder prompts a
repeat for affected three-second attempts. Neither this average rate nor a
three-minute run proves uniform sampling or indefinite stability.

Raw evidence is local under ignored `../logs/`:

- `receiver_validation_20261207_193058.{csv,log,json}`: final three-minute test.
- `recorder_workflow_check/`: equipment-only end-to-end check.
- `dry_run/native/ID0/sit/off/ID0_sit_dryrun01_fan_off_trial001_attempt01.*`
  and `...attempt02.*`: the user's two attempts.
- `dry_run/converted/ID0/sit/off/`: converted CSVs and mapping provenance.

Compact evidence suitable for the repository is in
[diagnostics/session_2026-12-07.json](diagnostics/session_2026-12-07.json).
All **12 tests** passed using `.venv\Scripts\python.exe -m unittest discover
-s tests -v`; `git diff --check` also passed. Tests of temporary folders required
execution outside the filesystem sandbox. Source changes are local and have
not been committed or pushed in this session.

## Format conversion and model limits

Native CSI is preserved. A separate export selects 52 complex LLTF subcarriers
(104 numbers), excluding DC/guard bins and swapping native imaginary/real pairs
to the existing decoder's real/imaginary convention. On a real 5,752-packet
capture, all exports passed the existing packet validator and decoder, yielding
an amplitude array of shape `(5752, 52)`.

WiFall's exact acquisition-side bin ordering is unpublished. Decoder/shape
compatibility is verified; model transfer accuracy is not. No models were
retrained or evaluated on today's recordings. `sit` in the dry-run filenames
is a supplied label, not a model prediction or verified action. These dry runs
are explicitly excluded from training and marked `model_ready: false`.

## Dataset plan and storage

Prepared four participant IDs (`ID0`-`ID3`), each with five activities (`fall`,
`jump`, `sit`, `stand`, `walk`), each with fan folders `off`, `low`, `medium`,
`high`: **80 fan folders** under `data/raw/FanSense/`.

Start with fan off: five successful three-second trials per activity per person
= 25/person, **100 recordings total**. Repeating at all four fan settings gives
**400 recordings**, excluding failed attempts. Per fan condition this means
20 fall and 80 non-fall recordings. Four people with five repetitions is a
collection pilot, not evidence of sufficient data for robust generalization.

Actual raw trials go to `data/raw/FanSense/ID*/activity/fan/`; separate exports
go to `data/processed/FanSense_packets/` with matching paths. The manifest is
`data/raw/FanSense/trial_manifest.csv`. Today it remains header-only: equipment
checks are under `logs/`, not inserted into the labelled dataset. Raw logs and
recordings are ignored by Git and require a separate backup.

## Commands to resume

From PowerShell at `D:\desktop\Github\fansense`, with `.venv` activated and
other serial monitors closed, repeat the equipment dry run:

```powershell
python hardware\tools\record_trials.py --port COM3 --participant ID0 --activity sit --trials 1 --fan off --session dryrun01 --root logs\dry_run\native --converted-root logs\dry_run\converted --notes "Dry run only - exclude from training"
```

For the first actual labelled sitting trial, with the participant ready:

```powershell
python hardware\tools\record_trials.py --port COM3 --participant ID0 --activity sit --trials 1 --fan off --session pilot01
```

Wait for reception checks, press Enter, perform the intended activity on GO,
and wait for STOP. Return to the start position outside the recorded interval.
Inspect the saved summary and review the performed activity before training.
Do not reflash or reset between trials. The recorder stops its traffic source
on exit; the flashed board firmware continues running.

Next: collect and inspect the first labelled sitting trial, then proceed with
the fan-off pilot. Keep participant/session recordings together in later train
and test splits; never randomly separate overlapping windows from one trial.
