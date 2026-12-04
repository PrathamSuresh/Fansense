# FanSense CSI data collection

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
