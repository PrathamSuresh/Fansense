# Room access-point reconnection - 15 December 2026

Before Kowshik collection, three equipment checks received only BSSID
`0C:EF:15:FC:D3:BD` on channel 8. Windows reported the laptop associated with
the intended room AP `0C:EF:15:FC:D8:2E`, also on channel 8. Historical channel 9
is no longer the current channel. No Kowshik trials were recorded.

At the user's request, changed `firmware/esp32s3_csi/main/wifi_link.c` to set
`bssid_set = true` and pin the station to `0C:EF:15:FC:D8:2E`. All-channel scanning
remains enabled, so the AP can change channels. Existing Wi-Fi credentials
remain in ignored local settings. The station no longer chooses another AP
with the same SSID based on signal strength. Changing the intended BSSID
requires a firmware rebuild and flash.

ESP-IDF 5.5.6 build passed. Flashed the application at `0x10000` through COM3 at
921600 baud; esptool verified the written data hash and reset the board.
Bootloader, partition table and NVS were not rewritten. Application binary
SHA256: `DBF5B849D48692E46AC5F1765BDEAB1E2F9A00B38EE7C51D484310249B6053E7`.

Post-flash verification: `logs/receiver_validation_20261215_103119.*` (ignored
equipment-only CSV/JSON/LOG, not participant data), started 10:30:48 IST:

- All 3,103 packets used `0C:EF:15:FC:D8:2E`, channel 8.
- Receiver IP `192.168.0.11`; 30 seconds at 103.433 rows/s.
- Zero malformed rows, invalid first words, board restarts or queue drops.
- Maximum device gap 116.898 ms exceeds the unchanged 100 ms threshold;
  `capture_check_passed` is false. Connection identity passed; this is not a
  full capture-quality pass.

No participant trials were started, and no quality thresholds were relaxed.
When collection starts, every three-second attempt must still pass the
recorder's existing capture checks and conversion; failed attempts remain
flagged and repeat without advancing the trial. Activity review remains
separate. Firmware and documentation changes are local and uncommitted.

## Kowshik collection: sitting, fan off

A follow-up 15-second equipment check, `logs/receiver_validation_20261215_103244.*`,
passed all capture checks: 1,498 packets, 99.867 rows/s, maximum gap 55.511 ms,
zero malformed rows, invalid first words, restarts or queue drops. Every packet
used the intended AP `0C:EF:15:FC:D8:2E`, channel 8.

The user confirmed readiness and requested starting collection. Opened an
interactive recorder for Kowshik, sitting/fan off, session `implementation01`,
five three-second trials. Instructions matched the existing sitting procedure:
start standing, sit once at GO, remain seated until STOP, then reset between
trials. Actual activity and occupancy remain subject to human review.

All five trials001-005 succeeded on attempt01: 298, 301, 300, 298 and 298 packets
(1,495 total). Maximum device gap 69.693 ms. Each capture used only room AP
`0C:EF:15:FC:D8:2E`, channel 8, and retained exactly three seconds of acquisition.
Existing `validate_trial` verified native/export identity, packet correspondence
and 52-subcarrier mapping provenance. Companion raw-log packets and host
timestamps matched the native CSVs throughout. No retry or threshold change was
needed. All five activity reviews remain `pending_review`.

Audit: `logs/kowshik_sit_off_20261215_audit.json`. Interactive console transcript:
`logs/kowshik_sit_off_console_20261215_103500.log`. Recorder completed normally
with exit code 0 and released COM3/stopped traffic; its terminal remains open.
Kowshik now has five successful recordings. Next block: sitting/fan low under
the same session, after the fan is set. No low-fan recorder has been started.
Recordings and exports are local; no external backup or push was performed.

## Kowshik collection: sitting, fan low

On the user's request to continue, opened the sitting/fan-low recorder under
`implementation01` with the same movement instructions and acquisition settings.
The operator was instructed to set fan low before pressing Enter; physical fan
setting, activity and occupancy remain pending human review.

Trials001-005 all passed on attempt01: 298, 298, 297, 300 and 300 packets
(1,493 total), with maximum device gap 68.009 ms. Every packet used room AP
`0C:EF:15:FC:D8:2E`, channel 8. Native/export mapping and packet correspondence,
three-second durations, manifest/summary identity and companion raw logs were
verified for all five. No flagged attempt or retry was needed. Activity reviews
remain `pending_review`.

Audit: `logs/kowshik_sit_low_20261215_audit.json`; console transcript:
`logs/kowshik_sit_low_console_20261215_103838.log`. Recorder exited with code 0
and released COM3/stopped traffic. Kowshik now has 10 successful captures across
sitting/off and sitting/low (2,988 packets). Next block: sitting/fan medium,
after the fan is set; no medium-fan recorder has been started. Data remains
local and uncommitted, without an external backup or push in this step.

## Kowshik collection: sitting, fan medium

The user confirmed readiness for sitting/fan medium. Recorded under the same
`implementation01` session, with unchanged sitting instructions and acquisition
settings. The operator was instructed to set fan medium before pressing Enter;
physical fan setting, activity and occupancy remain pending human review.

Trials001-005 all passed on attempt01: 297, 299, 296, 303 and 299 packets
(1,494 total), maximum device gap 59.813 ms. All packets used room AP
`0C:EF:15:FC:D8:2E`, channel 8. Verified native/export correspondence and mapping
provenance, manifest/summary identity, three-second capture durations and raw
companion logs for every trial. No flagged attempt or retry was needed; activity
reviews remain `pending_review`.

Audit: `logs/kowshik_sit_medium_20261215_audit.json`; console transcript:
`logs/kowshik_sit_medium_console_20261215_104158.log`. Recorder exited normally
with code 0, releasing COM3 and stopping its traffic. Kowshik now has 15
successful sitting captures across off/low/medium (4,482 packets). Next block:
sitting/fan high, after the fan is set. No high-fan recorder has been started.
Data remains local; no external backup or push was performed.

## Kowshik collection: sitting, fan high; sitting complete

The user requested the next block. Recorded sitting/fan high under
`implementation01`, keeping the same instructions and acquisition settings.
The operator was instructed to set fan high before pressing Enter. Actual fan
setting, activity and occupancy still require human review.

Trials001-005 passed on attempt01: 299, 300, 300, 299 and 299 packets (1,497
total), maximum device gap 87.411 ms. All packets used room AP
`0C:EF:15:FC:D8:2E`, channel 8. Native/export mapping and packet correspondence,
manifest/summary identity, three-second durations and raw companion logs passed
for every trial. No flagged attempt or retry was needed. Activity reviews remain
`pending_review`.

Audit: `logs/kowshik_sit_high_20261215_audit.json`; console transcript:
`logs/kowshik_sit_high_console_20261215_104357.log`. Recorder exited with code 0
and released COM3/stopped traffic. Kowshik's sitting collection is complete:
exactly five successful captures per fan setting, 20 total, 5,979 packets. All
four blocks have passed native/export and log audits. Next proposed block:
standing up/fan off, starting seated and standing at GO, then remaining upright
until STOP. No standing recorder has been started. Data remains local and
uncommitted, with no external backup or push performed in this step.

## Kowshik collection: standing up, fan off

The user confirmed readiness to begin standing up/fan off. Recorded under
`implementation01` with five three-second captures. Instructions: turn fan off,
start seated, stand once at GO and remain upright until STOP; sit back down
between captures. Physical fan setting, activity and occupancy remain pending
human review.

Trials001-005 all passed on attempt01: 297, 300, 298, 300 and 299 packets
(1,494 total), maximum device gap 57.380 ms. Every packet used room AP
`0C:EF:15:FC:D8:2E`, channel 8. Verified native/export mapping and correspondence,
manifest/summary identity, three-second durations and companion raw logs for
all five. No flagged attempt or retry was needed. Activity reviews remain
`pending_review`.

Audit: `logs/kowshik_stand_off_20261215_audit.json`; console transcript:
`logs/kowshik_stand_off_console_20261215_104605.log`. Recorder exited with code 0
and released COM3/stopped traffic. Kowshik now has 25 successful recordings
(20 sitting, five standing up), totaling 7,473 packets. Next: standing up/fan
low after setting the fan; no low-fan standing recorder has been started. Data
remains local, without an external backup or push performed in this step.

## Kowshik collection: standing up, fan low

The user confirmed readiness for standing up/fan low. Recorded five
three-second trials under `implementation01`, with the same movement
instructions: start seated, stand once at GO, remain upright until STOP and
sit back down between captures. The operator was instructed to set fan low;
physical fan setting, activity and occupancy remain pending human review.

Trials001-005 all passed on attempt01: 297, 300, 298, 297 and 298 packets
(1,490 total), maximum device gap 45.766 ms. Every packet used room AP
`0C:EF:15:FC:D8:2E`, channel 8. Native/export correspondence and mapping
provenance, manifest/summary identity, three-second durations and companion raw
logs were verified for all five. No flagged attempt or retry was needed.
Activity reviews remain `pending_review`.

Audit: `logs/kowshik_stand_low_20261215_audit.json`; console transcript:
`logs/kowshik_stand_low_console_20261215_104818.log`. Recorder exited with code 0,
released COM3 and stopped traffic. Kowshik now has 30 successful recordings
(20 sitting, 10 standing up), totaling 8,963 packets. Next: standing up/fan
medium after setting the fan; no medium-fan standing recorder has been started.
Data remains local, without an external backup or push performed in this step.

## Kowshik collection: standing up, fan medium

The user confirmed readiness for standing up/fan medium. Recorded under
`implementation01`, using the same five three-second captures and movement
instructions. The operator was instructed to set fan medium, start seated,
stand once at GO and remain upright until STOP. Physical fan setting, activity
and occupancy remain pending human review.

Trials001-005 all passed on attempt01: 300, 297, 299, 299 and 301 packets
(1,496 total), maximum device gap 67.825 ms. Every packet used room AP
`0C:EF:15:FC:D8:2E`, channel 8. Verified native/export correspondence and mapping
provenance, manifest/summary identity, three-second durations and raw companion
logs for every trial. No flagged attempt or retry was needed. Activity reviews
remain `pending_review`.

Audit: `logs/kowshik_stand_medium_20261215_audit.json`; console transcript:
`logs/kowshik_stand_medium_console_20261215_105041.log`. Recorder exited with
code 0, released COM3 and stopped traffic. Kowshik now has 35 successful
recordings (20 sitting, 15 standing up), totaling 10,459 packets. Next:
standing up/fan high after setting the fan; no high-fan standing recorder has
been started. Data remains local, without an external backup or push performed
in this step.

## Kowshik collection: standing up, fan high; standing complete

The user confirmed readiness for standing up/fan high. Recorded the same five
three-second captures under `implementation01`. Instructions: set fan high,
start seated, stand once at GO and remain upright until STOP. Physical fan
setting, activity and occupancy remain pending human review.

Trials001-005 all passed on attempt01: 300, 301, 300, 299 and 300 packets
(1,500 total), maximum device gap 53.582 ms. Every packet used room AP
`0C:EF:15:FC:D8:2E`, channel 8. Native/export mapping and packet correspondence,
manifest/summary identity, three-second durations and companion raw logs passed
for all five. No flagged attempt or retry was needed; activity reviews remain
`pending_review`.

Audit: `logs/kowshik_stand_high_20261215_audit.json`; console transcript:
`logs/kowshik_stand_high_console_20261215_105230.log`. Recorder exited with code
0, released COM3 and stopped traffic. Standing collection is complete: exactly
five successful captures per fan setting, 20 total, 5,980 packets. All four
standing blocks have passed native/export and log audits. Kowshik now has 40
successful captures (20 sitting and 20 standing up), totaling 11,959 packets.
Next proposed block: jumping/fan off, one jump at GO then stand still after
landing until STOP, matching the previous participant procedure. No jumping
recorder has been started. Data remains local; no external backup or push was
performed in this step.

## Kowshik collection: jumping, fan off

The user confirmed readiness for jumping/fan off. Recorded five three-second
captures under `implementation01`. Instructions: turn fan off, start standing
still, jump once at GO, then stand still after landing until STOP; return to
the same start position between captures. Actual fan setting, activity,
surface and occupancy remain pending human review.

Trials001-005 all passed on attempt01: 299, 300, 301, 300 and 299 packets
(1,499 total), maximum device gap 48.910 ms. All packets used room AP
`0C:EF:15:FC:D8:2E`, channel 8. Verified native/export correspondence and mapping
provenance, manifest/summary identity, three-second durations and companion raw
logs for all five. No flagged attempt or retry was needed. Activity reviews
remain `pending_review`.

Audit: `logs/kowshik_jump_off_20261215_audit.json`; console transcript:
`logs/kowshik_jump_off_console_20261215_105512.log`. Recorder exited with code 0,
released COM3 and stopped traffic. Kowshik now has 45 successful captures
(20 sitting, 20 standing up, five jumping), totaling 13,458 packets. Next:
jumping/fan low after setting the fan; no low-fan jumping recorder has been
started. Data remains local; no external backup or push was performed.

## Kowshik collection: jumping, fan low

The user confirmed readiness for jumping/fan low. Recorded five three-second
captures under `implementation01`, with unchanged movement instructions:
start standing still, jump once at GO, then stand still after landing until
STOP. The operator was instructed to set fan low. Actual fan setting, activity,
surface and occupancy remain pending human review.

Trials001-005 all passed on attempt01: 298, 299, 299, 301 and 295 packets
(1,492 total), maximum device gap 59.467 ms. Every packet used room AP
`0C:EF:15:FC:D8:2E`, channel 8. Native/export correspondence and mapping
provenance, manifest/summary identity, three-second durations and companion raw
logs passed for all five. No flagged attempt or retry was needed. Activity
reviews remain `pending_review`.

Audit: `logs/kowshik_jump_low_20261215_audit.json`; console transcript:
`logs/kowshik_jump_low_console_20261215_105718.log`. Recorder exited with code 0,
released COM3 and stopped traffic. Kowshik now has 50 successful captures
(20 sitting, 20 standing up, 10 jumping), totaling 14,950 packets. Next:
jumping/fan medium after setting the fan; no medium-fan jumping recorder has
been started. Data remains local; no external backup or push was performed.

## Kowshik collection: jumping, fan medium

The user requested starting jumping/fan medium. Recorded under
`implementation01`, with the same five three-second captures and movement
instructions: jump once at GO, then stand still after landing until STOP. The
operator was instructed to set fan medium; actual fan setting, activity,
surface and occupancy remain pending human review.

Five successful captures completed: trial001 attempt02, then trials002-005
attempt01, with 302, 298, 299, 300 and 301 packets (1,500 total). Maximum
successful device gap was 85.034 ms. All successful packets used room AP
`0C:EF:15:FC:D8:2E`, channel 8. Native/export mapping and packet correspondence,
manifest/summary identity, three-second durations and companion raw logs were
verified for every successful trial. Activity reviews remain `pending_review`.

Trial001 attempt01 contained 300 packets with a 338.629 ms gap and remains
saved with `gap_over_100ms` and `model_ready: false`; its manifest row and
companion files were retained. The recorder correctly repeated trial001 and
advanced only after attempt02 passed. No threshold was relaxed or data deleted.

Audit: `logs/kowshik_jump_medium_20261215_audit.json`; console transcript:
`logs/kowshik_jump_medium_console_20261215_105905.log`. Recorder exited with code
0, released COM3 and stopped traffic. Kowshik now has 55 successful captures
(20 sitting, 20 standing up, 15 jumping), totaling 16,450 successful packets,
plus one flagged attempt. Next: jumping/fan high after setting the fan; no
high-fan jumping recorder has been started. Data remains local; no external
backup or push was performed.

## Kowshik collection: jumping, fan high; jumping complete

The user confirmed readiness for jumping/fan high. Recorded under
`implementation01`, with the same five three-second captures and instructions:
jump once at GO, then stand still after landing until STOP. The operator was
instructed to set fan high; actual fan setting, activity, surface and occupancy
remain pending human review.

Five successful captures completed: trials001/003/005 attempt01 and
trials002/004 attempt02, with 300, 302, 298, 302 and 300 packets (1,502 total).
Maximum successful device gap 53.341 ms. Every successful packet used room AP
`0C:EF:15:FC:D8:2E`, channel 8. Native/export correspondence and mapping
provenance, manifest/summary identity, three-second durations and companion raw
logs passed for every successful trial. Activity reviews remain `pending_review`.

Trial002 attempt01 had 298 packets with a 109.013 ms gap; trial004 attempt01
had 295 packets with a 172.986 ms gap. Both remain saved and flagged
`gap_over_100ms`. Their retries passed; no threshold was relaxed or data removed.

Audit: `logs/kowshik_jump_high_20261215_audit.json`; console transcript:
`logs/kowshik_jump_high_console_20261215_110128.log`. Recorder exited with code
0, released COM3 and stopped traffic. Jumping is complete: exactly five
successful captures at each fan setting, 20 total, 5,993 successful packets,
plus three flagged attempts across medium/high. All four jumping blocks have
passed native/export and log audits. Kowshik now has 60 successful captures
(20 each sitting, standing up and jumping), totaling 17,952 successful packets,
plus three flagged attempts. Next proposed block: walking/fan off, keeping the
same path and pace across fan settings. No walking recorder has been started.
Data remains local; no external backup or push was performed.

## Kowshik collection: walking, fan off

The user confirmed readiness for walking/fan off. Recorded five three-second
captures under `implementation01`. Instructions: turn fan off, start walking
at GO and continue until STOP, using the same starting point, path and pace
across trials and fan settings. Actual fan setting, activity, path and occupancy
remain pending human review.

Trials001-005 all passed on attempt01: 298, 300, 299, 302 and 300 packets
(1,499 total), maximum device gap 97.719 ms, within the unchanged 100 ms limit.
Every packet used room AP `0C:EF:15:FC:D8:2E`, channel 8. Native/export mapping
and correspondence, manifest/summary identity, three-second durations and
companion raw logs passed for all five. No flagged attempt or retry was needed.
Activity reviews remain `pending_review`.

Audit: `logs/kowshik_walk_off_20261215_audit.json`; console transcript:
`logs/kowshik_walk_off_console_20261215_110633.log`. Recorder exited with code 0,
released COM3 and stopped traffic. Kowshik now has 65 successful captures
(20 sitting, 20 standing up, 20 jumping, five walking), totaling 19,451
successful packets, plus three flagged jumping attempts. Next: walking/fan low
after setting the fan; no low-fan walking recorder has been started. Data
remains local; no external backup or push was performed.

## Kowshik collection: walking, fan low

The user requested starting walking/fan low. Recorded five three-second
captures under `implementation01`, keeping the same instructions: walk from
GO until STOP and retain the same starting point, path and pace across trials
and fan settings. The operator was instructed to set fan low. Actual fan
setting, activity, path and occupancy remain pending human review.

Trials001-005 all passed on attempt01: 303, 303, 297, 298 and 297 packets
(1,498 total), maximum device gap 58.657 ms. Every packet used room AP
`0C:EF:15:FC:D8:2E`, channel 8. Native/export mapping and correspondence,
manifest/summary identity, three-second durations and companion raw logs passed
for all five. No flagged attempt or retry was needed. Activity reviews remain
`pending_review`.

Audit: `logs/kowshik_walk_low_20261215_audit.json`; console transcript:
`logs/kowshik_walk_low_console_20261215_110842.log`. Recorder exited with code 0,
released COM3 and stopped traffic. Kowshik now has 70 successful captures
(20 sitting, 20 standing up, 20 jumping, 10 walking), totaling 20,949 successful
packets, plus three flagged jumping attempts. Next: walking/fan medium after
setting the fan; no medium-fan walking recorder has been started. Data remains
local; no external backup or push was performed.

## Kowshik collection: walking, fan medium

The user requested the next block, walking/fan medium. Recorded five
three-second captures under `implementation01`, retaining the same starting
point, path and pace instructions. The operator was instructed to set fan
medium and walk from GO until STOP. Actual fan setting, activity, path and
occupancy remain pending human review.

Trials001-005 all passed on attempt01: 306, 300, 299, 300 and 298 packets
(1,503 total), maximum device gap 55.619 ms. Every packet used room AP
`0C:EF:15:FC:D8:2E`, channel 8. Verified native/export mapping and correspondence,
manifest/summary identity, three-second durations and raw companion logs for
all five. No flagged attempt or retry was needed. Activity reviews remain
`pending_review`.

Audit: `logs/kowshik_walk_medium_20261215_audit.json`; console transcript:
`logs/kowshik_walk_medium_console_20261215_111035.log`. Recorder exited with code
0, released COM3 and stopped traffic. Kowshik now has 75 successful captures
(20 sitting, 20 standing up, 20 jumping, 15 walking), totaling 22,452 successful
packets, plus three flagged jumping attempts. Next: walking/fan high after
setting the fan; no high-fan walking recorder has been started. Data remains
local; no external backup or push was performed.

## Kowshik collection: walking, fan high; non-fall collection complete

The user requested the next block, walking/fan high. Recorded five
three-second captures under `implementation01`, retaining the same starting
point, path and pace instructions. The operator was instructed to set fan high
and walk from GO until STOP. Actual fan setting, activity, path and occupancy
remain pending human review.

Trials001-005 all passed on attempt01: 305, 300, 299, 302 and 303 packets
(1,509 total), maximum device gap 76.145 ms. Every packet used room AP
`0C:EF:15:FC:D8:2E`, channel 8. Native/export mapping and correspondence,
manifest/summary identity, three-second durations and companion raw logs passed
for every trial. No flagged attempt or retry was needed. Activity reviews
remain `pending_review`.

Audit: `logs/kowshik_walk_high_20261215_audit.json`; console transcript:
`logs/kowshik_walk_high_console_20261215_111231.log`. Recorder exited with code
0, released COM3 and stopped traffic. Walking is complete: exactly five
successful captures at each fan setting, 20 total, 6,009 packets. All four
walking blocks have passed native/export and log audits.

Kowshik now has 80 successful non-fall captures (20 each sitting, standing up,
jumping and walking), totaling 23,961 successful packets, plus three flagged
jumping attempts. The remaining planned activity is staged falls, five trials
per fan setting, with three-second acquisition excluding getting up. No fall
recorder has been started. Protective-surface and assisting-person/occupancy
conditions have not yet been confirmed for this participant; confirm and record
them before collection, and retain matched non-fall controls for the same
surface/occupancy setup. Event interval review remains pending. Data remains
local; no external backup or push was performed.

## Kowshik collection: staged falls, fan off

After the walking block, asked whether a secured floor-level mattress and an
assisting person were ready. The user replied "ok ready", taken as readiness
confirmation for that reported setup; neither surface nor occupancy was
independently observed. Opened staged falls/fan off under `implementation01`,
five fixed three-second captures. Instructions: begin a controlled staged
movement at GO without rushing for the timer, stay down through STOP, then
recover/get up afterward at a comfortable pace. Keep layout, mattress and
helper positions consistent. Actual activity/event intervals, fan setting,
surface and occupancy remain pending human review. Matched non-fall controls
with the same surface/occupancy setup remain pending.

Trials001-005 all passed on attempt01: 297, 300, 300, 299 and 300 packets
(1,496 total), maximum device gap 57.451 ms. Every packet used room AP
`0C:EF:15:FC:D8:2E`, channel 8. Native/export mapping and correspondence,
manifest/summary identity, three-second acquisition and companion raw logs
passed for all five. No flagged attempt or retry was needed. Capture quality
does not verify the event label or prove getting up was excluded in practice.
Activity reviews remain `pending_review`.

Audit: `logs/kowshik_fall_off_20261215_audit.json`; console transcript:
`logs/kowshik_fall_off_console_20261215_111629.log`. Recorder exited with code 0,
released COM3 and stopped traffic. Kowshik now has 85 successful captures
(80 non-fall, five staged falls), totaling 25,457 successful packets, plus three
flagged jumping attempts. Next: staged falls/fan low using the same reported
setup, after setting the fan; no low-fan fall recorder has been started. Data
remains local; no external backup or push was performed.

## Kowshik collection: staged falls, fan low

The user requested starting staged falls/fan low with the same reported
secured floor-level mattress and assisting-person setup. Recorded five fixed
three-second captures under `implementation01`. Instructions: set fan low,
begin the controlled staged movement at GO without rushing for the timer,
stay down through STOP, then recover/get up afterward at a comfortable pace.
The reported setup has not been independently observed. Actual event intervals,
activity, fan setting and occupancy review, and matched surface/occupancy
non-fall controls remain pending.

Trials001-005 all passed on attempt01: 298, 298, 299, 301 and 296 packets
(1,492 total), maximum device gap 61.111 ms. Every packet used room AP
`0C:EF:15:FC:D8:2E`, channel 8. Native/export mapping and correspondence,
manifest/summary identity, three-second acquisition and companion raw logs
passed for all five. No flagged attempt or retry was needed. Activity reviews
remain `pending_review`; technical checks do not verify the event label.

Audit: `logs/kowshik_fall_low_20261215_audit.json`; console transcript:
`logs/kowshik_fall_low_console_20261215_111858.log`. Recorder exited with code 0,
released COM3 and stopped traffic. Kowshik now has 90 successful captures
(80 non-fall, 10 staged falls), totaling 26,949 successful packets, plus three
flagged jumping attempts. Next: staged falls/fan medium using the same reported
setup, after setting the fan; no medium-fan fall recorder has been started.
Data remains local; no external backup or push was performed.

## Kowshik collection: staged falls, fan medium

The user requested the next staged-fall block, fan medium, with the same
reported secured floor-level mattress and assisting-person setup. Recorded
five fixed three-second captures under `implementation01`. Instructions:
set fan medium, begin the controlled movement at GO without rushing for the
timer, stay down through STOP, then recover/get up afterward comfortably.
Actual event intervals, activity, fan setting and occupancy review, and
matched surface/occupancy non-fall controls remain pending; reported setup
was not independently observed.

Trials001-005 all passed on attempt01: 301, 300, 300, 300 and 302 packets
(1,503 total), maximum device gap 47.777 ms. Every packet used room AP
`0C:EF:15:FC:D8:2E`, channel 8. Native/export mapping and correspondence,
manifest/summary identity, three-second acquisition and raw companion logs
passed for all five. No flagged attempt or retry was needed. Activity reviews
remain `pending_review`; technical checks do not verify the event label.

Audit: `logs/kowshik_fall_medium_20261215_audit.json`; console transcript:
`logs/kowshik_fall_medium_console_20261215_112133.log`. Recorder exited with code
0, released COM3 and stopped traffic. Kowshik now has 95 successful captures
(80 non-fall, 15 staged falls), totaling 28,452 successful packets, plus three
flagged jumping attempts. Next: staged falls/fan high, the final planned block,
using the same reported setup after setting the fan. No high-fan fall recorder
has been started. Data remains local; no external backup or push was performed.

## Kowshik collection: staged falls, fan high; planned collection complete

The user requested the final planned block, staged falls/fan high, using the
same reported secured floor-level mattress and assisting-person setup.
Recorded five fixed three-second captures under `implementation01`. Instructions:
set fan high, begin the controlled movement at GO without rushing for the timer,
stay down through STOP, then recover/get up afterward comfortably. Actual event
intervals, activity, fan setting and occupancy review, and matched
surface/occupancy non-fall controls remain pending; the reported setup was not
independently observed.

Trials001-005 all passed on attempt01: 300, 297, 300, 299 and 300 packets
(1,496 total), maximum device gap 48.393 ms. Every packet used room AP
`0C:EF:15:FC:D8:2E`, channel 8. Native/export mapping and correspondence,
manifest/summary identity, three-second acquisition and companion raw logs
passed for all five. No flagged attempt or retry was needed.

Block audit: `logs/kowshik_fall_high_20261215_audit.json`; console transcript:
`logs/kowshik_fall_high_console_20261215_112401.log`. Recorder exited with code
0, released COM3 and stopped traffic. Staged falls are complete: five
successful captures per fan setting, 20 total, 5,987 packets.

### Final participant audit

`logs/kowshik_collection_20261215_final_audit.json` verifies all 100 successful
captures against the current files and manifest. Exactly five successful
trials exist for every activity/fan combination, under `implementation01`:
20 each sitting, standing up, jumping, walking and staged falls. All captures
are three seconds. The 29,948 successful packets all use
`0C:EF:15:FC:D8:2E`, channel 8; maximum successful gap 97.719 ms. Native/export
mapping, manifest/summary identity, packet correspondence and raw companion
logs were checked throughout. All 100 activity reviews remain `pending_review`
with `model_ready: false`; technical capture checks do not approve event labels.

Three flagged jumping attempts remain saved: medium trial001 attempt01
(300 packets, 338.629 ms gap); high trial002 attempt01 (298 packets, 109.013 ms
gap); high trial004 attempt01 (295 packets, 172.986 ms gap). Each has a passing
retry. Their files and manifest rows were preserved without threshold changes.

Current participant storage contains 103 native CSV/JSON/LOG sets (309 files)
and 103 export CSV/mapping sets (206 files), including those flagged attempts.
`logs/kowshik_collection_20261215_checksums.csv` contains SHA256/size inventory
for all 515 participant files plus the current full manifest and collection
plan (517 entries). This inventory is local verification, not an external backup.

Planned participant acquisition is complete. Remaining work: human activity/event
review, matched non-fall controls for the mattress/occupancy setup, and a full
data backup including native files, exports, manifest, plan and provenance.
No additional recorder was opened. Data and documentation changes remain local
and uncommitted; no external backup or push was performed.

## Verification and Git publication snapshot

The user requested another full check and a Git push. Rechecked all 403 active
manifest attempts across all four participants, including the pre-existing
unpublished Vaseem fall/off and fall/low blocks. The 390 passing captures
passed native/export validation and companion-log correspondence. All 13
flagged attempts retain their flags; recomputing packet counts, rates, gaps,
malformed rows and restarts from the logs agreed with capture summaries.
Existing manifest rows were unchanged from `08d0415`. Kowshik's 515 participant
files, the manifest and plan still match the SHA256 inventory from collection
completion. His 100 passing captures still cover every planned activity/fan/
trial combination, with 29,948 packets and three separate flagged attempts.

Full repository unit tests passed: 29 tests. The initial sandboxed test attempt
could not access Windows temporary directories; the rerun with normal access
passed. The flashed firmware binary still matches its recorded SHA256. No
credential-pattern findings were found in the new recording files.

This publication snapshot adds 575 previously ignored data/provenance files
(48,918,047 bytes): 515 Kowshik files and 60 files for Vaseem's 12 fall attempts
(five passing captures at off and five at low, plus two flagged attempts).
The full manifest covers Kowshik 100 passing / 3 flagged, Prady 100 / 0,
Pratham 100 / 5 and Vaseem 90 / 5. Vaseem's medium/high fall blocks remain
uncollected. Historical manifest backups, equipment logs, local archives,
ESP-IDF build outputs and credential-bearing local configuration are excluded.
The unrelated evaluation notebook interpreter-metadata edit remains local.

Published verification artifacts:

- `diagnostics/collection_2026-12-15.json`: integrity report for all 403 attempts.
- `diagnostics/collection_2026-12-15_checksums.csv`: SHA256/size inventory for
  all 2,017 files: recordings, companion logs, exports, mapping provenance,
  manifest and plan.

The selected data paths retain byte-preserving Git attributes. Activity/event
review and matched mattress/occupancy non-fall controls remain pending; this
publication does not approve labels or claim model readiness. A separate
DataHub package and local archives are outside this Git publication.

## Vaseem remaining staged-fall blocks: preparation

After reconnecting the board, equipment check
`logs/receiver_validation_20261215_161320.*` passed: 1,497 packets in 15 seconds,
99.8 rows/s, maximum gap 78.638 ms, zero malformed rows, restarts, invalid
first words or queue drops. Every packet used room AP `0C:EF:15:FC:D8:2E`,
channel 8, with receiver IP `192.168.0.11`.

The user asked to get ready for Vaseem's falls. Verified the existing
`implementation01` fall/off and fall/low blocks each contain five successful
trials, with one retained flagged attempt per block. No medium/high native or
export files or manifest entries exist, and no Python recorder is running.
Vaseem has 90 passing captures plus five flagged attempts overall. Prepare
medium next, then high: five fixed three-second captures per fan setting.

Prepared and syntax-checked local launcher
`logs/start_vaseem_fall_block_20261215.ps1`. It requires explicit setup notes,
keeps participant/session identity, waits for operator Enter, separates recovery
from capture and refuses to start another full block over existing attempts.
Asked whether the same secured floor-level mattress/room layout is in place
and whether someone is present to assist; current setup response is pending.
The older Vaseem report confirmed a floor-level mattress but did not establish
occupancy. No participant recorder was opened and no new Vaseem data was
recorded during this preparation. Activity/event review and matched
surface/occupancy non-fall controls remain pending.

## Vaseem remaining falls: recorder opened

The user subsequently requested starting the remaining trials without providing
new surface/occupancy details. Continue the previously reported secured
floor-level mattress and layout, recording current surface/occupancy/assistance
as unconfirmed rather than assuming another person is present. The terminal
instructs the operator to use that mattress setup and quit if it is unavailable.

Opened `logs/start_vaseem_remaining_falls_20261215.ps1`. It starts medium first
under `implementation01`, five three-second captures with operator Enter and
recovery after STOP. After five passing medium trials, it prompts the operator
to set fan high and opens the high block, which also waits for Enter. Stopping
before medium is complete prevents high from starting. Original off/low data
is retained; no existing medium/high attempts were present at launch.

Console transcript: `logs/vaseem_fall_medium_console_20261215_163130.log`.
The recorder is active and waiting for operator input; no new medium/high
attempts were saved as of the initial readiness check. No capture has been
automatically triggered, and no completion or quality pass is claimed yet.

## Vaseem medium/high falls complete; all planned participant blocks collected

The user requested the next block after completing medium. Verified medium
trials001-005 attempt01: 298, 298, 296, 301 and 300 packets (1,493 total),
maximum device gap 91.775 ms. All passed three-second acquisition, room-AP,
native/export correspondence and companion-log checks. Audit:
`logs/vaseem_fall_medium_20261215_audit.json`; console:
`logs/vaseem_fall_medium_console_20261215_163130.log`.

The existing launcher had already opened the high block and was waiting for
operator Enter. Instructed the operator to set fan high before proceeding.
Five successful high captures completed: trials001/005 attempt02 and
trials002-004 attempt01, with 307, 300, 296, 302 and 299 packets (1,504 total),
maximum successful gap 97.848 ms. Trial001 attempt01 had 296 packets with a
142.935 ms gap; trial005 attempt01 had 300 packets with a 102.179 ms gap. Both
remain saved and flagged `gap_over_100ms`; their retries passed. No thresholds
were changed or attempts deleted.

All successful new captures used `0C:EF:15:FC:D8:2E`, channel 8. Native/export
mapping, manifest/summary identity, three-second durations and companion raw
logs passed for both blocks. High audit: `logs/vaseem_fall_high_20261215_audit.json`;
console: `logs/vaseem_fall_high_console_20261215_163624.log`. The high recorder
exited with code 0, releasing COM3 and stopping traffic. Current physical
surface/occupancy/assistance was not independently observed or freshly confirmed;
the capture notes retain that uncertainty and the prior reported mattress setup.

Completion report: `diagnostics/vaseem_completion_2026-12-15.json`. Vaseem now
has 100 successful captures (30,166 successful packets) and seven flagged
attempts. The two completed blocks add 10 passing captures plus two flagged
attempts, 60 native/export/provenance files in total. His active storage holds
107 native CSV/JSON/LOG sets and 107 export CSV/mapping sets (535 files).
`diagnostics/vaseem_completion_2026-12-15_checksums.csv` inventories those files
plus the current manifest and plan (537 entries).

Checked global coverage against the plan: every participant/activity/fan/trial
combination has exactly one passing capture. Prady, Pratham, Kowshik and Vaseem
each have 100, for 400 passing captures and 120,124 successful packets overall,
with 15 flagged attempts retained separately. All 403 previously published
manifest rows are unchanged, and all 2,016 previously published data/plan files
other than the intentionally extended manifest retain their original checksums.

No planned acquisition block is missing. Activity/event review and matched
non-fall controls for the mattress/occupancy setup remain pending; technical
checks do not establish model readiness. These new blocks, updated manifest
and completion reports are saved locally and have not been committed or pushed.

## User-requested failed-attempt cleanup: Vaseem, Kowshik and Pratham

The user requested checking all five activities for Vaseem, Kowshik and
Pratham and removing extra failed attempts above their 100 planned captures.
Before cleanup: Vaseem 107 attempts (100 passing, seven flagged), Kowshik 103
(100 passing, three flagged), Pratham 105 (100 passing, five flagged). Every
flagged attempt had a passing replacement for its participant/session/activity/
fan/trial key. Prady already had exactly 100 passing recordings.

Archived all 15 flagged attempts before removing them from active storage:
75 files, including native CSV/JSON/LOG and export CSV/mapping pairs. Recovery
archive: `logs/archived_failed/20261215_three_participants_d5e6785e0a/`. It
contains byte-verified file copies at their original repository-relative paths,
the original full 415-attempt manifest and collection plan, the 15 removed
manifest rows, a prepared 400-row manifest, checksum inventory and restoration
instructions. Only after every backup matched SHA256 were the 75 active files
removed and the manifest replaced. No passing recording was renumbered or
rewritten; surviving attempt IDs and provenance are preserved.

Verified the resulting active storage and manifest: exactly 400 passing
recordings, 100 per participant, 20 per activity and five per activity/fan
combination. No flagged rows or orphan recording/export files remain in the
active participant folders. All 2,000 surviving files match their pre-cleanup
SHA256 checksums, including Prady's unchanged profile. The collection plan is
unchanged and all surviving manifest row field values match the originals.

Current evidence:

- `diagnostics/active_collection_2026-12-15.json`: cleanup totals and archive
  provenance.
- `diagnostics/active_collection_2026-12-15_checksums.csv`: all 2,000 active
  recording/export files plus the current manifest and plan (2,002 entries).

Older publication/completion audits and inventories describe their original
snapshots, including failed attempts; they are historical evidence rather
than the current active inventory. This cleanup does not rewrite published
Git history. The working-tree removals, updated manifest, remaining Vaseem
captures and new reports have not been committed or pushed. The unrelated
notebook metadata edit remains untouched. Activity/event review and matched
surface/occupancy non-fall controls remain pending.

## Active recording router-source audit after cleanup

At the user's request, checked every active native CSV, converted CSV and
companion raw log against router BSSID `0C:EF:15:FC:D8:2E`. All 400 recordings
(100 per participant) and 120,124 native packets use that same source. Packet
counts, IDs and source MACs agree between native files, exports and raw logs;
the active native/export CSV inventory exactly matches the manifest. No
source mismatch was found.

Kowshik: 29,948 packets on channel 8. Prady: 29,973 packets on channel 9.
Pratham: 30,037 packets on channel 9. Vaseem: 27,169 packets on channel 9 and
2,997 on channel 8 (30,166 total). The router channel changed between sessions;
the measured BSSID stayed the same. Historical local archives and removed
failed attempts were outside this active-dataset audit.

Evidence: `diagnostics/active_router_source_audit_2026-12-15.json`. No recording
files were changed. Audit and cleanup changes remain local and unpushed.
