# Recording source audit and Prady archive - 11 December 2026

## Access-point audit

All 24,048 packets in Prady's 80 collection01 recordings used transmitter BSSID
0C:EF:15:FC:D3:BD, channel 9. All 25,022 packets in Vaseem's 83 attempts used
0C:EF:15:FC:D8:2E, channel 9; his 80 successful attempts contain 24,154 packets.
Native and converted files agree on MAC/channel throughout. Neither participant
has a different transmitter in the saved packets. This does not prove absence
of reconnection events or dropped packets between saved intervals.

A Windows Wi-Fi scan on 11 December mapped both BSSIDs to SSID `Ben Dover`,
2.4 GHz/channel 9. The laptop was associated with 0C:EF:15:FC:D8:2E. Recordings
do not store SSID, so this is a current scan mapping, not historical SSID proof.
The user identified the access point used by Vaseem as the room router intended
for implementation. Exact physical model/node mapping was not independently
verified. Different access points between participants are a dataset limitation.

## User-requested archive of Prady's original collection

The user requested keeping Prady's old data isolated for possible later use and
emptying his active participant folders before recollection. Archived 80 trials
and all 400 native/export files (34,341,233 bytes) to:

`logs/archived_recordings/20261211_Prady_collection01_410614d1dc/`

The archive contains:

- `native/FanSense/Prady/`: 80 native CSV/JSON/LOG sets.
- `converted/FanSense_packets/Prady/`: 80 converted CSV/mapping sets.
- Prady-only manifest, collection plan, full original active manifest snapshots.
- `checksums.csv`, `archive_summary.json`, restoration notes and a checksum
  inventory for other participants.

Every archived recording file matched its source SHA256 before source cleanup;
all 400 archive hashes were rechecked before final manifest replacement. Original
capture JSON and mapping provenance were preserved without rewriting historical
paths. Active Prady raw/export folders retain their empty activity/fan structure,
and no Prady rows remain in the active manifest. There are no generated FanSense
window datasets on this machine to clear; WiFall was not changed.

The other 83 active manifest rows (Vaseem) match their pre-archive field values.
All 415 Vaseem native/export files were retained, and their hashes were checked
around final manifest replacement. His three flagged attempts remain flagged;
human activity reviews remain pending. No activity was automatically approved.

The initial manifest replacement encountered a Windows path-handling error;
the corrected replacement required execution outside the sandbox after access
was denied. The original manifest, prepared replacement and archive remained
preserved during recovery, and final verification passed.

This is a local archive under ignored `logs/`, not an external backup or a
publication. The old active files appear deleted in Git's working tree because
those particular historical files were previously tracked; no commit or push
was performed. The existing notebook metadata change was left untouched.

## Next collection

Use participant `Prady` and a new session ID such as `implementation01` for
recollection on the intended room access point 0C:EF:15:FC:D8:2E. Verify the
actual BSSID, fixed layout and receiver quality before collecting. Keep the
archive out of active training selection. To reuse it later, follow its restore
notes and merge selected rows without replacing a newer active manifest.
No new participant recording or fall capture was started in this archive step.

## Pratham collection preparation

Pratham subsequently requested starting his recordings. His profile contained
no active manifest rows or files. Use session `implementation01`, starting with
five sitting trials at fan off, with the same three-second capture/countdown,
100 packets/s traffic target, 80 rows/s minimum and 100 ms maximum-gap check.

Two fresh 30-second equipment checks used only transmitter
0C:EF:15:FC:D8:2E and receiver IP 192.168.0.17. They received 3,008 and 3,029
packets, with no malformed rows, restarts, invalid first words or queue drops.
Both failed the strict long-capture gap check: maxima were 155.491 and
188.266 ms. Evidence: ignored logs `receiver_validation_20261211_192857.*` and
`receiver_validation_20261211_192942.*`. Do not report these as stability passes.

Proceed through the existing pilot recorder at its readiness prompt; every
three-second attempt remains subject to the unchanged capture checks. Attempts
with gaps over 100 ms are preserved, flagged and repeated without advancing the
trial number. No threshold was relaxed and no equipment capture was labelled as
participant data. The participant was instructed to pause Wi-Fi music and keep
the setup still; compliance and room occupancy have not been independently
verified and must not be inferred from packet-quality checks.

Pratham sitting/fan-off trials001-005 attempt01 completed and passed native/export
and companion-log checks. Packet counts: 300, 301, 298, 298, 300 (1,497 total).
Every packet used room AP 0C:EF:15:FC:D8:2E; maximum device gap was 89.340 ms.
No retry was required. Activity reviews remain pending. Next block: sitting/low.

Pratham sitting/low trials001-005 attempt01 subsequently passed native/export,
companion-log and transmitter checks: 301, 300, 299, 300, 300 packets (1,500).
All used 0C:EF:15:FC:D8:2E; maximum gap 67.461 ms. No retry was required.
Activity reviews remain pending. Next block: sitting/medium.

Pratham sitting/medium trials001-005 attempt01 passed native/export,
companion-log and transmitter checks: 300, 307, 303, 308, 309 packets (1,527).
All used 0C:EF:15:FC:D8:2E; maximum gap 74.840 ms. No retry was required.
Activity reviews remain pending. Next block: sitting/high.

Pratham sitting/high completed five successful trials with 301, 299, 305, 301,
301 packets (1,507); maximum successful gap 76.344 ms. Trial001 attempt01 had
a 139.778 ms gap and remains saved/flagged; attempt02 passed. Final sitting
validation confirmed trials001-005 at all four fan settings: 20 successful
captures, 6,031 packets, all using room AP 0C:EF:15:FC:D8:2E, with valid
native/export correspondence and companion logs. Activity reviews remain pending.
Next block: standing up/fan off, starting seated and standing at GO.

Pratham standing/off trials001-005 attempt01 passed native/export,
companion-log and transmitter checks: 301, 300, 300, 302, 299 packets (1,502).
All used 0C:EF:15:FC:D8:2E; maximum gap 61.140 ms. No retry was required.
Activity reviews remain pending. Next block: standing up/low.

Pratham standing/low trials001-005 attempt01 passed native/export,
companion-log and transmitter checks: 301, 296, 301, 301, 298 packets (1,497).
All used 0C:EF:15:FC:D8:2E; maximum gap 67.856 ms. No retry was required.
Activity reviews remain pending. Next block: standing up/medium.

Pratham standing/medium trials001-005 attempt01 passed native/export,
companion-log and transmitter checks: 301, 298, 299, 295, 298 packets (1,491).
All used 0C:EF:15:FC:D8:2E; maximum gap 57.763 ms. No retry was required.
Activity reviews remain pending. Next block: standing up/high.

Pratham standing/high completed five successful trials with 300, 301, 301, 300,
299 packets (1,501); maximum successful gap 49.613 ms. Trial005 attempt01 had
a 106.188 ms gap and remains saved/flagged; attempt02 passed. Final standing
validation confirmed trials001-005 at all four fan settings: 20 successful
captures, 5,991 packets, all using room AP 0C:EF:15:FC:D8:2E, with valid
native/export correspondence and companion logs. Activity reviews remain pending.
Sitting and standing total 40 successful captures. Next block: walking/fan off.

Pratham walking/off trials001-005 attempt01 passed native/export,
companion-log and transmitter checks: 301, 302, 300, 300, 300 packets (1,503).
All used 0C:EF:15:FC:D8:2E; maximum gap 93.503 ms. No retry was required.
Activity reviews remain pending. Next block: walking/low.

Pratham walking/low completed five successful trials with 299, 300, 297, 298,
299 packets (1,493), all passing native/export, companion-log and transmitter
checks using 0C:EF:15:FC:D8:2E. Maximum successful gap: 79.152 ms.
Trial003 attempt01 had a 145.346 ms gap and remains saved/flagged; attempt02
passed. Activity reviews remain pending. Next block: walking/medium.

Pratham walking/medium completed five successful trials with 297, 300, 298, 300,
299 packets (1,494), all passing native/export, companion-log and transmitter
checks using 0C:EF:15:FC:D8:2E. Maximum successful gap: 70.066 ms.
Trial002 attempt01 had a 111.185 ms gap and remains saved/flagged; attempt02
passed. Activity reviews remain pending. Next block: walking/high.

Pratham walking/high completed five successful trials with 306, 301, 301, 304,
299 packets (1,511); maximum successful gap 78.579 ms. Trial005 attempt01 had
a 136.815 ms gap and remains saved/flagged; attempt02 passed. Full walking
validation confirmed trials001-005 at all four fan settings: 20 successful
captures, 6,001 packets, all using room AP 0C:EF:15:FC:D8:2E, with valid
native/export correspondence and companion logs. Activity reviews remain pending.
Sitting, standing and walking total 60 successful captures. Next: jumping/off,
one jump at GO per trial, then stand still after landing until STOP, matching
Vaseem's confirmed procedure. Fall collection remains deferred.

## Participant switch: Pratham stopped, Prady restarting

The user explicitly stopped Pratham and requested Prady's first sitting block.
At the switch, Pratham had 60 successful captures and five flagged attempts
(65 manifest rows); no jumping rows existed. Process inspection found no running
trial recorder. Pratham's data remains preserved and jumping was not started.

Prady had zero active rows/files after the archive. Restart under participant
`Prady`, session `implementation01`, sitting/fan off, trials001-005. A fresh
15-second equipment check passed: 1,497 packets, 99.8 rows/s, 66.494 ms maximum
gap, zero malformed rows, restarts, invalid words or queue drops. All packets
used room AP 0C:EF:15:FC:D8:2E. Evidence:
`logs/receiver_validation_20261211_195835.*`. Retain the existing per-trial
quality checks and pending activity-review status. The archived collection01
remains isolated and was not restored or modified.

Prady implementation01 sitting/off completed five successful trials with 299,
299, 299, 299, 300 packets (1,496). Native/export, companion-log and transmitter
checks passed using room AP 0C:EF:15:FC:D8:2E; maximum successful gap 56.087 ms.
Trial002 attempt01 had a 103.421 ms gap and remains saved/flagged; attempt02
passed. Activity reviews remain pending. Next block: Prady sitting/low.

Prady implementation01 sitting/low trials001-005 attempt01 passed native/export,
companion-log and transmitter checks: 299, 300, 300, 300, 300 packets (1,499).
All used 0C:EF:15:FC:D8:2E; maximum gap 78.201 ms. No retry was required.
Activity reviews remain pending. Next block: Prady sitting/medium.

Prady sitting/medium trials001-005 attempt01 passed native/export,
companion-log and transmitter checks: 304, 299, 300, 300, 300 packets (1,503).
All used 0C:EF:15:FC:D8:2E; maximum gap 73.292 ms. No retry was required.

The user requested removing the extra sitting/off recording. Identified failed
trial002 attempt01 (103.421 ms gap) and archived its five companion files and
manifest row under `logs/archived_failed/20261211_Prady_sit_off_26a26e1d5f/`, with
the original manifest backup and SHA256 inventory. All archive copies matched
before active cleanup; every other active recording file retained its checksum.
Five sitting/off recordings remain and validate, including trial002 attempt02.
No data was permanently discarded. Next block: Prady sitting/high. Reviews pending.

Prady sitting/high trials001-005 attempt01 passed with 301, 301, 299, 302, 299
packets (1,502), maximum gap 71.069 ms. Final sitting validation confirms exactly
five successful recordings at each of off/low/medium/high: 20 captures, 6,000
packets, all using room AP 0C:EF:15:FC:D8:2E. Native/export correspondence and
companion logs passed for all 20. No flagged attempt remains in the active sitting
set after the requested fan-off archive. Activity reviews remain pending.

## Pratham resumes jumping

Pratham requested resuming jumping after Prady completed sitting. Pratham still
has 60 successful captures and five flagged attempts, with no prior jumping
files/rows. No trial recorder was running. Resume session `implementation01`
with jumping/off, five trials, one jump at GO then stand still until STOP.

Pratham reports Pradhyumna sitting on the floor without moving in the room.
Document this reported occupancy in the new capture notes; it was not directly
observed. He was instructed to remain in the same position/posture outside the
activity area across all jumping fan blocks. Occupancy in earlier Pratham blocks
is unconfirmed; stationary occupancy can still change the CSI background.

Fresh equipment check `logs/receiver_validation_20261211_201357.*` passed:
1,486 packets in 15 s, 99.067 rows/s, 75.152 ms maximum gap, zero malformed rows,
restarts, invalid words or queue drops. All packets came from room access point
0C:EF:15:FC:D8:2E. Participant activity reviews remain pending.

Before the first jumping trial, Pratham corrected the occupancy report:
Pradhyumna had left the room. Manifest inspection showed zero jumping attempts.
The waiting jumping/off recorder was restarted with corrected acquisition notes
and an `UPDATED` window title. Do not describe Pradhyumna as present during these
upcoming captures. Other room occupancy was not confirmed.

Pratham jumping/off trials001-005 attempt01 passed native/export,
companion-log, transmitter and corrected occupancy-note checks: 302, 300, 300,
301, 300 packets (1,503). All used 0C:EF:15:FC:D8:2E; maximum gap 46.355 ms.
No retry was required. Activity reviews remain pending. Next: jumping/low.

Pratham jumping/low trials001-005 attempt01 passed native/export,
companion-log, transmitter and occupancy-note checks: 300, 301, 299, 299, 300
packets (1,499). All used 0C:EF:15:FC:D8:2E; maximum gap 65.924 ms.
No retry was required. Activity reviews remain pending. Next: jumping/medium.

Pratham jumping/medium trials001-005 attempt01 passed native/export,
companion-log, transmitter and occupancy-note checks: 300, 299, 300, 300, 300
packets (1,499). All used 0C:EF:15:FC:D8:2E; maximum gap 60.895 ms.
No retry was required. Activity reviews remain pending. Next: jumping/high.

## Pratham non-fall collection complete

Jumping/high trials001-005 attempt01 passed with 301, 301, 301, 299, 300 packets
(1,502); maximum gap 55.672 ms. Final full validation confirmed 80 successful
three-second recordings: exactly trials001-005 for each of four activities and
four fan settings. All 24,026 successful-capture packets used room access point
0C:EF:15:FC:D8:2E. Native/export correspondence and raw companion logs passed
for every successful recording, with no unflagged validation errors. All jumping
captures retain the corrected occupancy note and one-jump procedure.

There are 85 saved attempts including five flagged gap failures: sitting/high
trial001 attempt01, standing/high trial005 attempt01, walking/low trial003
attempt01, walking/medium trial002 attempt01 and walking/high trial005 attempt01.
Each has a successful attempt02. They remain saved and flagged, outside the
80 successful count; no failed attempt was automatically approved or removed.
All 85 activity reviews remain pending. No Pratham fall recordings exist.
The active manifest also retains Vaseem's 83 attempts and Prady's 20 successful
new sitting captures. This completion step only read recording data; no other
participant's files were modified. No new recorder or fall block was launched.

## Pratham requests fall collection

The user subsequently requested proceeding with Pratham's staged-fall captures
and explicitly selected five seconds for all participants. The recorder now
fixes fall capture duration to 5.0 seconds for every participant/activity loop;
non-fall durations remain controlled by --seconds (three-second default).
All 29 existing tests pass. Historical non-fall files were not changed.

Pratham reports being alone, with a large mattress on the floor secured against
movement. These are participant-reported conditions, not independently verified
safety assurances. Supervision and a rehearsed procedure were recommended;
the user declined further helper questions and requested starting. The user was
instructed not to rush or increase impact for the recording timer, and to keep
getting up separate after STOP. Do not describe the setup as supervised.

No existing fall files/manifest entries were found. Prepare fall/off trials001-005
under session implementation01 with five-second captures and existing strict
packet-quality checks. Label these as simulated falls in the notes and retain
pending review/model_ready false. The actual event interval needs review before
building event-labelled windows; matching non-fall controls with the same
protective surface are still outstanding. No real-world fall accuracy is claimed.

## Fall duration revised back to three seconds

The five-second recorder-window launch was declined; no fall capture was saved.
The user then explicitly changed the protocol to three seconds for everyone,
with only the staged-fall movement recorded and getting up excluded. The recorder
now fixes fall captures to 3.0 seconds for all participants, even if --seconds
specifies another duration. Non-fall default remains three seconds. Fall STOP
text no longer directs an immediate return to the starting position; it says
to recover when comfortable without rushing. No historical data was rewritten.
Manifest verification found zero fall recordings before this change. No recorder
is launched by this configuration update. The five-second plan above is superseded.

The user subsequently requested starting Pratham's three-second fall block.
No fall files/rows or running participant recorder were found. Equipment check
`logs/receiver_validation_20261211_203013.*` passed: 1,500 packets in 15 seconds,
100 rows/s, 63.509 ms maximum gap, zero malformed rows, restarts, invalid words
or queue drops. All packets used room AP 0C:EF:15:FC:D8:2E. Prepare fall/off
trials001-005 under implementation01, with reported solo floor-mattress setup
and getting up excluded from the capture, pending event/activity review.

Pratham simulated-fall/off trials001-005 attempt01 passed native/export,
companion-log, duration and transmitter checks: 300, 301, 302, 301, 302 packets
(1,506). Every requested/captured duration is three seconds; all packets used
0C:EF:15:FC:D8:2E; maximum gap 47.786 ms. No retry was required. These are
capture-quality passes only; staged-event labels/intervals and matched controls
remain pending review. Next block: simulated fall/low, same reported setup.

Pratham simulated-fall/low trials001-005 attempt01 passed native/export,
companion-log, duration and transmitter checks: 300, 299, 300, 304, 300 packets
(1,503). All captures lasted three seconds using 0C:EF:15:FC:D8:2E; maximum
gap 64.325 ms. No retry was required. Event/activity reviews and matched controls
remain pending. Next block: simulated fall/medium, same reported setup.

Pratham simulated-fall/medium trials001-005 attempt01 passed native/export,
companion-log, duration and transmitter checks: 303, 300, 301, 300, 299 packets
(1,503). All captures lasted three seconds using 0C:EF:15:FC:D8:2E; maximum
gap 35.828 ms. No retry was required. Event/activity reviews and matched controls
remain pending. Next block: simulated fall/high, same reported setup.

## Final Pratham verification and publication scope

Pratham simulated-fall/high trials001-005 attempt01 passed with 300, 299, 300,
300, 300 packets (1,499), maximum gap 56.909 ms. All 20 staged-fall captures
passed three-second duration, native/export, companion-log and transmitter
checks; they contain 6,011 packets. Getting up is excluded by the recorded
protocol; actual event/label review has not been independently completed.

A full final data audit verified Pratham's 100 successful captures, exactly five
per activity/fan combination, with 30,037 packets using 0C:EF:15:FC:D8:2E.
His five earlier non-fall gap failures remain saved/flagged, for 105 attempts.
All 105 activity reviews remain pending; matched mattress non-fall controls are
still outstanding. Prady has 20 successful new sitting captures (6,000 packets),
and Vaseem has 80 successful non-fall captures (24,154 packets) plus three flagged
attempts. No unflagged recording failed the audit. Capture-quality validation
does not establish event labels, human safety or model performance.

The user authorized pushing only hardware and necessary documentation to main.
Selected files: record_trials.py, hardware/README.md and the 10/11 December
session logs. The latest recorder revision passed all 29 existing tests and
the whitespace check. No notebook, checkpoint, result, manifest or recording
file is selected. Local raw/export files remain ignored; old force-added data
remains in the published repository because untracking it is outside this push.
Prady's archived-file deletions and the active-manifest changes remain local.
No external backup of the new data has been performed during this publication.
