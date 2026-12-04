# FanSense hardware

One ESP32-S3 receiver connects to a 2.4 GHz router and prints CSI over CH343 USB
serial. This machine uses COM3 at 921600 baud. A `PING: router replied` message
is a network diagnostic; a CSI sample begins with `CSI_DATA,`.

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
      CMakeLists.txt
      idf_component.yml
  tools/diagnose_csi_serial.py     Timed capture; optional live output
  diagnostics/                    Compact diagnostic evidence
  SESSION_LOG_2026-12-04.md        Troubleshooting results and next steps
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

The board was last flashed from
`D:\desktop\esp-csi\examples\get-started\csi_recv_router`.
Its current `main/app_main.c` is copied here; the Desktop project is left intact.
This new project has its own build/configuration and has not yet been built or
flashed from this location.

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

## See individual packets

In the activated CMD shell in the firmware folder:

```cmd
idf.py -p COM3 monitor
```

Press RST/EN **once** to observe startup, then leave the board untouched. Samples
look like `CSI_DATA,<id>,...,"[values]"`; long rows may wrap on screen.
Exit with **Ctrl + ]**. Close the monitor before capturing or flashing because
only one program can own COM3 at a time.

## Save a timed capture

From that CMD shell in `hardware/firmware/esp32s3_csi`:

```cmd
python ..\..\tools\diagnose_csi_serial.py --port COM3 --seconds 60 --live
```

Or from PowerShell at the repository root, using this machine's installed Python:

```powershell
& 'D:\Espressif\python_env\idf5.5_py3.11_env\Scripts\python.exe' hardware/tools/diagnose_csi_serial.py --port COM3 --seconds 60 --live
```

When `Listening` appears, press RST once for a startup capture. `--live` displays
raw serial lines while saving; omit it for a quiet capture with a final summary.
The script does not reset or flash the board. It finishes after the requested
duration (default 45 seconds).

Outputs are repository-root `logs/csi_diagnostic_<date>_<time>.log` and `.json`.
The raw log prefixes each line with host elapsed seconds; the JSON contains CSI
counts, ping replies/timeouts, filter messages, formats and five-second counts.
Filter messages are not a count of skipped packets: firmware logs the first
skip and every 50th. Logs are ignored by Git and may contain network identifiers.

## Current firmware and remaining work

- 10 pings/s, 512-byte payload; Wi-Fi power saving disabled.
- LLTF and HT-LTF enabled; STBC-HT-LTF2 disabled.
- Promiscuous mode enabled after CSI initialization; the AP MAC filter remains.
- C firmware runs on the ESP32. Python runs on the laptop.
- The latest saved 60-second capture contains 337 CSI rows, with samples in
  every five-second interval. The user later reported continuous live output.
  Long-duration stability remains unverified; the full capture averaged about
  5.6 rows/s including startup/reset, below the intended 100 usable rows/s.
- Promiscuous capture may include AP traffic beyond ping replies, so the ping
  frequency does not establish a controlled CSI sampling rate.
- Current HT rows typically contain 256 signed CSI values. The WiFall pipeline
  expects 104 values (52 complex subcarriers); selection, ordering and CSV schema
  still need validation.

No labelled trial recorder or model-compatible converter has been implemented.
Next: a longer timed capture and rate/gap analysis, then validated conversion and
a labelled recorder. See [today's handoff](SESSION_LOG_2026-12-04.md) and the
[collection plan](../docs/CSI_DATA_COLLECTION.md).

## Attribution

Adapted from Espressif ESP-CSI `examples/get-started/csi_recv_router`, local
upstream commit `8633d67152db2808f141cc1595970aa9cf406045`. Original source headers,
including the example's public-domain notice, are preserved. The upstream
repository's Apache 2.0 license is included. The top-level CMake file was
simplified for this standalone copy, and safe defaults were reconstructed from
the working build without router credentials. The original dependency lock
records ESP-IDF 5.5.6, `esp_csi_gain_ctrl` 0.1.5 and `cmake_utilities` 0.5.3.
