# ESP32-S3 troubleshooting: 4 December 2026

Local India session. Earlier history: [3 December](../docs/SESSION_LOG_2026-12-03_Kowshik.md).

For the full session record, including shell repair, live monitoring, repository
organization and the push, see [docs/SESSION_LOG_2026-12-04_Kowshik.md](../docs/SESSION_LOG_2026-12-04_Kowshik.md).

## Results

| Capture | Configuration / action | Ping replies | CSI rows |
|---|---|---:|---:|
| 130906 (45 s) | Already-running board, HT-LTF off | 450 | 0 |
| 131215 (60 s) | Same firmware, no restart observed | 600 | 0 |
| 131347 (60 s) | Repeated manual resets interrupted startup | 311 | 0 |
| 131724 (60 s) | One-reset baseline, HT-LTF off | 504 | 7 |
| 132647 (60 s) | HT-LTF enabled, rebuilt/flashed | 543 | 7 |
| 133217 (60 s) | Promiscuous mode enabled, rebuilt/flashed | 523 | 337 |

The baseline produced IDs 0-6 around host elapsed 14.36-19.52 seconds, then no
more CSI while ping replies continued. Enabling HT-LTF changed CSI length from
128 to 256 but did not prevent the stall.

Added `ESP_ERROR_CHECK(esp_wifi_set_promiscuous(true));` immediately after
`wifi_csi_init()` and before `wifi_ping_router_start()`. The next capture had
five-second counts `[1, 2, 10, 30, 75, 48, 69, 27, 8, 9, 51, 7]`, 11 filter log
messages and one CSI row the parser could not parse. This capture spans a reset,
so first/last IDs alone cannot measure total samples. Its full-duration average
is about 5.6 rows/s including startup/reset time. Compact source evidence is in
[diagnostics/session_2026-12-04.json](diagnostics/session_2026-12-04.json).

The user subsequently opened `idf.py -p COM3 monitor` and reported continuous
packets. A 2-3 minute dry run was suggested, but its completed duration/final ID
are not recorded. Promiscuous mode improved this test; the underlying driver or
router cause and long-duration stability are still unproven.

## Current settings

ESP32-S3, ESP-IDF 5.5.6, COM3, console 921600 baud. Firmware uses 10 pings/s,
512-byte payload, power saving off, ping callbacks, AP MAC filtering and skip
logging, LLTF/HT-LTF enabled, STBC-HT-LTF2 disabled, promiscuous mode on.

## Windows environment repair

The generic `idf_cmd_init.bat` selected a nonexistent Python 3.14 environment.
Setting the existing `idf5.5_py3.11_env`, `IDF_TOOLS_PATH` and Python Scripts PATH,
clearing the stale `idf.py` DOSKEY macro, then calling ESP-IDF `export.bat`
activated Python 3.11.2 and ESP-IDF 5.5.6. The [launcher](esp_idf_shell.cmd)
preserves this procedure.

## Repository handoff

Current board firmware source, manifest and dependency lock are copied into
`hardware/firmware/esp32s3_csi/`, with upstream headers/license preserved. Added a
standalone CMake entry point and credential-free defaults. Moved the laptop
capture script from `src/` to `hardware/tools/`, keeping outputs in root `logs/`;
added optional live output and explicit zero counters. Raw logs remain ignored.

The Desktop project and running board were left unchanged. This repository copy
still needs its first build/flash from its new location; enter router credentials
through menuconfig. See [the run guide](README.md).

## Next checkpoint

Close any monitor with Ctrl + ], then capture 180 seconds using current firmware.
Check gaps, resets, malformed rows, AP filter activity and actual CSI rate before
changing ping frequency. Validate subcarrier selection and WiFall CSV structure
before recording labelled trials. No labelled dataset or recorder was completed.
