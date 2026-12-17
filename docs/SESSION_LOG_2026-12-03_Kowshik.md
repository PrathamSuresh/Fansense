# FanSense ESP32-S3 session log

3 December 2026

## Resume here next session

Open main\app_main.c in the Desktop firmware project listed below. In Notepad, press Ctrl + F and search for .htltf_en inside wifi_csi_init(). Report whether it reads true or false before editing. The last source inspection showed false. This is a diagnostic checkpoint; the cause of the intermittent CSI stream is still open.

## Recording objective

Collect fall, jump, sit, stand and walk trials with the fan off, low, medium and high. Use one ESP32-S3 receiver and a 2.4 GHz home router, with both positions fixed. The intended dataset has binary fall labels and WiFall-compatible CSVs for build_wifall_dataset.py. The target is about 100 packets/s and 52 usable subcarriers. Sustained capture and CSV compatibility still need verification.

## Windows and firmware setup

Windows detected USB-Enhanced-SERIAL CH343 on COM3. Installed ESP-IDF v5.5.6 under D:\Espressif and verified it with idf.py --version in ESP-IDF 5.5 CMD.

Cloned Espressif esp-csi. An initial PowerShell clone treated %USERPROFILE% literally. The successful builds and edits used the Desktop copy. From ESP-IDF CMD, return to the project with:

~~~cmd
cd /d "D:\desktop\esp-csi\examples\get-started\csi_recv_router"
~~~

Ran idf.py set-target esp32s3. In idf.py menuconfig, entered the router credentials under Example Connection Configuration and saved. Built, flashed and opened the USB serial monitor with:

~~~cmd
idf.py -p COM3 -b 921600 flash monitor
~~~

Ctrl + ] exits the monitor. To reopen it, run idf.py -p COM3 monitor. The RST button restarts the board.

## CSI troubleshooting record

**Initial stream.** CSI_DATA appeared after flashing and resetting, then paused around IDs 10-15. IDs later advanced in occasional bursts, including to 29. The selected example requests continuous pings.

**Network checks.** The board reported IP 192.168.0.9 and gateway 192.168.0.1. The laptop received 10/10 replies from the gateway and 18/20 from the board, with 4-1004 ms round trips. The CSI counter stayed still during the laptop-to-board ping test.

**Rate and power saving.** Reduced CONFIG_SEND_FREQUENCY from 100 to 10. Added esp_wifi_set_ps(WIFI_PS_NONE). An edit accidentally removed example_connect(), causing ESP_ERR_WIFI_NOT_INIT and repeated restarts. Restored example_connect() before the power-saving call. CSI resumed in short bursts.

**Ping instrumentation.** Added ping_replied and ping_timed_out callbacks. The board repeatedly reported router replies while CSI output paused. Increasing ping_config.data_size from 1 to 512 bytes produced another brief burst. Visible CSI rows reported 114-byte frames, so they could not contain a full 512-byte ping payload.

**Router address filter.** Kept the access-point MAC filter and added a counter that logs the first skipped sample and every 50th afterward. The final pasted log contained 13 CSI rows (IDs 0-12), 69 ping-reply messages, zero ping-timeout messages and zero filter-skip messages. These counts describe the pasted interval.

**Current state.** The firmware still uses 10 pings/s, a 512-byte ping payload, disabled Wi-Fi power saving, ping callbacks and the filter counter. The board can return CSI, but steady sampling has not been demonstrated. No labelled recordings or WiFall-format recorder were completed.

## FanSense repository and notebook

The main checkout at D:\desktop\Github\fansense matched GitHub main at 66839c5 for tracked files. Local-only items included .venv, data and an esp-csi clone. The two other Desktop project copies differed from the main checkout.

The saved CNN-LSTM notebook uses two classes and binary_run2 in code. Its stored binary_run1 output reports 77.49% test accuracy and 91.74% fall recall. VS Code showed an unsaved five-class run2_diff_augment tab; File > Revert File was the step given to reload the saved binary version.
