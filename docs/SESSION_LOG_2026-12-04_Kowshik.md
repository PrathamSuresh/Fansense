# FanSense session log

4 December 2026 (Asia/Calcutta)

## Resume here next session

The ESP32-S3 now produces substantially more CSI after enabling promiscuous mode.
Keep the current firmware settings and measure a longer capture before changing
anything else. The last saved 60-second capture had 337 CSI rows, with samples
in every five-second interval. Live monitor output was also reported to continue.
The root cause of the earlier stall is not proven, and long-duration stability,
the intended 100 usable rows/s rate and WiFall CSV compatibility remain open.

Close any serial monitor with **Ctrl + ]** before opening another capture.
From PowerShell in `D:\desktop\Github\fansense`, run:

```powershell
& 'D:\Espressif\python_env\idf5.5_py3.11_env\Scripts\python.exe' hardware/tools/diagnose_csi_serial.py --port COM3 --seconds 180 --live
```

When `Listening` appears, press and release **RST/EN once**, then leave the board
untouched for the rest of the capture. Inspect CSI counts per five-second interval,
gaps, restarts, malformed rows and actual sample rate. Capture files are saved
under repository-root `logs/` and are ignored by Git.

## Starting point

Reviewed [3 December's hardware log](SESSION_LOG_2026-12-03_Kowshik.md), the earlier
[2-3 December model session](SESSION_LOG_2026-12-02_03_Pratham.md), project instructions
and current firmware. The immediate problem was intermittent hardware CSI:
router ping replies continued while CSI output stopped.

The active firmware project was
`D:\desktop\esp-csi\examples\get-started\csi_recv_router`, outside the FanSense
checkout. Verified ESP32-S3 target, CSI enabled, CH343 on COM3 and console baud
921600. Source inspection confirmed the handoff's `.htltf_en = false`.

## Diagnostic script and reset procedure

Created a timed laptop-side Python serial capture script, initially at
`src/diagnose_csi_serial.py`, then moved it to
`hardware/tools/diagnose_csi_serial.py` during organization.

It saves raw serial lines with host elapsed timestamps and a JSON summary of
ping replies/timeouts, CSI counts, first/last IDs, CSI formats, filter log messages
and five-second CSI counts. The initial quiet script displayed a summary only;
raw packets were still saved in its `.log` file. Later added `--live` to display
serial lines during recording and explicit zero counters in new summaries.

The script does not reset or flash the board. Startup must be captured by
pressing RST once after the port opens. Repeated pressing interrupted startup,
so a clean single-reset capture was used for the baseline comparison.

## Captures and firmware changes

Times below are filename timestamps in local time; raw files remain in `logs/`.
Compact evidence is tracked in
[hardware/diagnostics/session_2026-12-04.json](../hardware/diagnostics/session_2026-12-04.json).

| Capture timestamp | Duration | Test | Ping replies | CSI rows |
|---|---:|---|---:|---:|
| 13:09:06 | 45 s | Already-running board, HT-LTF off | 450 | 0 |
| 13:12:15 | 60 s | Same firmware, no restart observed | 600 | 0 |
| 13:13:47 | 60 s | Repeated manual resets | 311 | 0 |
| 13:17:24 | 60 s | Single-reset baseline | 504 | 7 |
| 13:26:47 | 60 s | HT-LTF enabled, rebuilt and flashed | 543 | 7 |
| 13:32:17 | 60 s | Promiscuous mode enabled, rebuilt and flashed | 523 | 337 |

The single-reset baseline produced CSI IDs 0-6 around 14.36-19.52 seconds of host
capture time, then stopped producing CSI while ping replies continued. No
source-filter skip messages appeared in that baseline.

First changed only `.htltf_en` to `true` inside `wifi_csi_init()`. The user built
and flashed successfully; CSI length changed from 128 to 256 values, confirming
the setting took effect. The stream still stopped after seven samples.

Next added the following line between CSI initialization and ping startup:

```c
wifi_csi_init();
ESP_ERROR_CHECK(esp_wifi_set_promiscuous(true));
wifi_ping_router_start();
```

The user rebuilt/flashed successfully. The following capture had 337 CSI rows,
523 ping replies, 11 filter log messages and one CSI row the parser could not
parse. Five-second counts were:

```text
1, 2, 10, 30, 75, 48, 69, 27, 8, 9, 51, 7
```

The full-capture average is about 5.6 rows/s, including startup/reset time. The
capture spans a reset, so first/last IDs cannot be subtracted to obtain the
total sample count. Filter log messages are not the number of rejected packets:
firmware logs only the first skip and every 50th afterward.

Promiscuous mode improved capture in this test. It can include AP traffic beyond
the board's ping replies, so a 10 Hz ping setting does not ensure a 10 Hz CSI
stream. Further testing is needed to establish the earlier stall's exact cause.

## ESP-IDF shell repair and live packet display

Running `cd /d` directly in PowerShell failed because `/d` is CMD syntax.
The generic `D:\Espressif\idf_cmd_init.bat` then selected a nonexistent
Python 3.14 environment and failed to activate ESP-IDF.

Recovered in CMD using the existing Python 3.11 environment:

```cmd
set "IDF_TOOLS_PATH=D:\Espressif"
set "IDF_PYTHON_ENV_PATH=D:\Espressif\python_env\idf5.5_py3.11_env"
set "PATH=D:\Espressif\python_env\idf5.5_py3.11_env\Scripts;%PATH%"
doskey idf.py=
call D:\Espressif\frameworks\esp-idf-v5.5.6\export.bat
```

Activation reported Python 3.11.2, dependencies OK and ESP-IDF ready. Builds
completed successfully, and flashes verified hashes and ended with a hard reset.
The reusable [hardware launcher](../hardware/esp_idf_shell.cmd) records this setup.
From PowerShell at the repository root, open it with:

```powershell
cmd.exe /k .\hardware\esp_idf_shell.cmd
```

To see the individual packets as in the previous session, used the ESP-IDF live
monitor from the activated firmware project directory:

```cmd
idf.py -p COM3 monitor
```

Press RST once to see startup; exit with Ctrl + ]. The user reported packets
arriving continuously. A 2-3 minute dry run was suggested, but its completed
duration and final CSI ID were not recorded.

## Current hardware settings

- One ESP32-S3 receiver and a 2.4 GHz router; CH343 USB serial on COM3.
- ESP-IDF 5.5.6; console 921600 baud.
- 10 pings/s and 512-byte payload; Wi-Fi power saving disabled.
- LLTF and HT-LTF enabled; STBC-HT-LTF2 disabled.
- Promiscuous mode enabled after CSI initialization.
- Connected-AP MAC filter retained, with periodic skip diagnostics.
- Ping reply and timeout callbacks retained.

## Repository organization and push

At the user's request, organized the hardware work under `hardware/`:

- `firmware/esp32s3_csi/`: current Desktop firmware source, component manifest,
  dependency lock, upstream license, standalone CMake project and safe defaults.
- `tools/diagnose_csi_serial.py`: moved serial diagnostic script with `--live`.
- `esp_idf_shell.cmd`: Windows ESP-IDF/Python 3.11 environment launcher.
- `requirements.txt`: pyserial dependency for separate laptop environments.
- `README.md`: setup, first build, flash, live monitor, timed capture and limitations.
- `SESSION_LOG_2026-12-04_Kowshik.md`: focused hardware handoff.
- `diagnostics/session_2026-12-04.json`: compact evidence from all six captures.

Updated the main README, [collection notes](CSI_DATA_COLLECTION.md) and
[next steps](NEXT_STEPS.md). Added ignore rules for credential-bearing generated
configuration and managed components; existing rules exclude builds and raw logs.
The original Desktop firmware project and board were unchanged by organization.

The repository firmware source was checked against the Desktop source; only
trailing whitespace was subsequently cleaned up. Python syntax/help, documentation
links, diagnostic counts, ignore rules and staged whitespace checks passed.
The repository firmware copy has not yet been built or flashed from its new
location. For its first build, set the target to ESP32-S3 and enter router
credentials through menuconfig as described in the hardware README.

Committed and pushed the organization to `origin/main` as
[`b2f3229`](https://github.com/PrathamSuresh/Fansense/commit/b2f3229),
"Organize ESP32-S3 firmware and CSI diagnostic tools under hardware".
The working directory was clean and synchronized after that push.

## Outstanding work

1. Measure a longer capture and quantify rate, gaps, resets and malformed rows.
2. Validate subcarrier selection/order and CSV schema. Current HT rows typically
   contain 256 signed values; WiFall expects 104 values for 52 complex subcarriers.
3. Implement a labelled trial recorder with countdown, participant/activity/fan
   metadata and separate output files.
4. After capture and conversion are validated, collect the planned activities
   across fan conditions with fixed hardware positions.

No labelled participant recordings, compatible CSV converter or trial recorder
were completed today. No model training rerun was performed in this session.
