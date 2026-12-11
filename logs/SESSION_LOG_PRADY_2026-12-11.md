# Prady implementation recordings - 11 December 2026

Prady completed **100 new three-second recordings**, covering five activities,
four fan settings and five successful trials per combination. All 100 passed
the existing capture-quality and native/export correspondence checks. Human
activity/event reviews remain pending; no model accuracy is claimed.

## Purpose and separation from the old collection

We recollected Prady using the room access point used by Vaseem and Pratham.
The original collection used transmitter BSSID `0C:EF:15:FC:D3:BD`; the new
collection uses `0C:EF:15:FC:D8:2E`. A contemporaneous Wi-Fi scan mapped both to
the same SSID, but the different radio links represent different conditions.

At the user's request, the original 80-recording collection01 package and all
400 raw/export companion files were archived locally, with selected manifest,
original manifest backup, restoration notes and SHA256 inventory. Its active
files and manifest entries were cleared before recollection. The old data was
preserved for later research, not relabelled as new data.

Old archive: `logs/archived_recordings/20261211_Prady_collection01_410614d1dc/`.
All archive paths below refer to local ignored storage; their contents are not
included in this publication.

## Acquisition procedure

- Profile: `Prady`; session `implementation01`, except replacement medium falls
  under `implementation01_redo1`.
- ESP32-S3, CH343 COM3 at 921600 baud; paced laptop UDP through the router,
  targeting 100 packets/s.
- Expected and observed transmitter: `0C:EF:15:FC:D8:2E`, channel 9.
- Five successful trials at each of fan off, low, medium and high per activity.
- Three-second captures and a separate three-second countdown. Each countdown
  waits for readiness input. Failed capture checks repeat the trial number.
- Unchanged quality limits: minimum 80 rows/s, maximum device gap 100 ms,
  malformed-row/restart checks and documented separate 52-subcarrier conversion.
- Collection order: sitting, simulated falls, standing up, jumping, walking.
  The user moved jumping before walking.

Sitting starts standing and sits at GO; standing starts seated and stands at
GO; jumping uses one jump at GO then standing still after landing; walking uses
the same path/pace from GO until STOP. Getting up is excluded from simulated-fall
captures and occurs afterward without rushing.

For simulated falls, the user reported the same secured floor-level mattress
and room layout as Pratham. These are reported conditions, not independent
safety verification. Prady-specific occupancy and protective-surface conditions
for other activities were not newly confirmed. Music/occupancy effects were
discussed during the wider session; their absence cannot be inferred from
packet-quality checks.

## Equipment checks

| Check | Packets / duration | Rate | Maximum gap |
|---|---:|---:|---:|
| Before new sitting collection, `receiver_validation_20261211_195835` | 1,497 / 15 s | 99.800/s | 66.494 ms |
| Before falls, `receiver_validation_20261211_204525` | 1,498 / 15 s | 99.867/s | 33.590 ms |

Both checks passed, with zero malformed rows, restarts, invalid first words or
queue drops. Every packet used the intended room AP. Evidence is in the matching
ignored `logs/receiver_validation_*.csv/.json/.log` files. These are equipment
logs, not labelled participant trials.

## Final retained collection

The packet counts below are summed across five successful trials per cell.

| Activity | Fan off | Low | Medium | High | Successful trials |
|---|---:|---:|---:|---:|---:|
| Sitting | 1,496 | 1,499 | 1,503 | 1,502 | 20 |
| Simulated fall | 1,498 | 1,498 | 1,499 | 1,500 | 20 |
| Standing up | 1,500 | 1,478 | 1,504 | 1,494 | 20 |
| Jumping | 1,500 | 1,497 | 1,504 | 1,509 | 20 |
| Walking | 1,500 | 1,497 | 1,497 | 1,498 | 20 |

Total: **100 captures / 29,973 packets / 300 seconds of recorded signal**.
The largest device gap among retained captures is **97.652 ms**, within the
unchanged 100 ms limit. Retained capture-start times span **19:59:15 to 21:16:43
IST on 11 December 2026**. This includes breaks and participant switching;
acquisition was not continuous.

## Retries and user-requested cleanup

Four failed attempts were removed from active folders/manifest after their five
companion files and manifest rows were archived. Successful retries were kept.
Archive copies matched source SHA256 values before cleanup; all other active
recording files were checked for unchanged hashes.

| Activity / fan | Archived attempt | Gap | Retained retry | Archive under `logs/archived_failed/` |
|---|---|---:|---|---|
| Sit / off | trial002 attempt01 | 103.421 ms | trial002 attempt02 | `20261211_Prady_sit_off_26a26e1d5f/` |
| Fall / low | trial001 attempt01 | 108.456 ms | trial001 attempt02 | `20261211_Prady_fall_low_63f7a3c582/` |
| Stand / high | trial004 attempt01 | 136.125 ms | trial004 attempt02 | `20261211_Prady_stand_high_0605a2e7a7/` |
| Jump / medium | trial001 attempt01 | 133.211 ms | trial001 attempt02 | `20261211_Prady_jump_medium_58ffc64425/` |

The user also requested redoing all medium falls after four captures had been
saved. Those four had clear capture flags: they are **superseded by request,
not quality failures**. Only the matching recorder was stopped. All 20 companion
files and four manifest rows were archived, with original manifest and checksums:
`logs/archived_replaced/20261211_Prady_fall_medium_07e853d53a/`.

Medium falls restarted at trial001 under `implementation01_redo1` so replacement
IDs cannot be confused with archived files. All five replacements passed.
Exactly five medium-fall entries remain active. Future selection must include
this replacement session rather than filtering exclusively to implementation01.

## Final validation and observations

- Exactly trials001-005 exist in every retained activity/fan block, without
  missing blocks or duplicate successful trials.
- Each native CSV matches its converted export under the documented mapping;
  all JSON/LOG companions and conversion provenance files are present.
- Every retained packet uses the intended transmitter MAC. This verifies saved
  packet sources, not unobserved reconnects between recordings.
- Current storage has 100 native CSV/JSON/LOG sets and 100 converted CSV/mapping
  sets: 500 recording companion files.
- Every requested/captured duration is three seconds. All 100 activity reviews
  remain pending. No flagged attempt remains in Prady's active profile.
- Failed/superseded evidence and the original collection remain archived.
- Some retained gaps were close to the limit: standing/low reached 97.652 ms.
  Passing capture checks is not proof of uniform sampling or a correct movement
  label, and does not establish model accuracy.

## Remaining work and publication boundary

1. Back up native data, exports, manifest/plan, conversion provenance and relevant
   archives to the project DataHub. No external backup was performed here.
2. Review activity labels, staged-fall intervals, notes and movement mistakes
   before approving manifest rows. Do not automatically label still periods as
   fall events.
3. Collect/review matched non-fall controls with the protective surface and other
   background conditions held consistent.
4. Build evaluation arrays after review, using the matching training normalizer
   and participant-separated evaluation protocol. No new accuracy result exists.

This Git publication contains this report only. It does not upload raw data,
exports, manifests, private logs or archives. New recordings remain ignored by
Git. Historical force-added data already on GitHub is not removed by this report.
Other local hardware/documentation edits and the existing notebook metadata
change are outside this commit.
