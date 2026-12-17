# Vaseem collection session - 10 December 2026

Participant: Vaseem. Session: collection01. Settings match Prady's recorder:
three-second trials, three-second countdown, controlled UDP target 100 packets/s,
COM3 at 921600 baud, minimum rate 80 rows/s, maximum device gap 100 ms.
Native recordings and separate 52-subcarrier exports are retained.

The initial 60-second equipment check passed: 6,112 packets, 101.867 rows/s,
67.571 ms maximum device gap, zero malformed rows, restarts or queue drops.

## Validated progress

- Sitting: five successful trials at each of off, low, medium and high (20).
- Standing up: five successful trials at each fan setting (20).
- Walking: five successful trials at each fan setting (20).
- Jumping: five successful trials at each fan setting (20). All low, medium and
  high captures also preserve the confirmed one-jump procedure in their
  acquisition notes.

Each successful capture above passed the existing native/export correspondence
validator and had its raw companion log present. Activity reviews remain pending.
Capture validation does not approve human activity labels or establish accuracy.

Flagged attempts remain saved and do not count toward the successful totals:
standing/off trial004 attempts01 and02 (119.180 and 179.144 ms gaps; attempt03
passed), and walking/low trial002 attempt01 (126.603 ms gap; attempt02 passed).

## Jumping procedure clarification

After completing the five jumping/fan-off trials, Vaseem explicitly confirmed
that he performed **one jump per trial**. This clarification applies to
Vaseem_jump_collection01_fan_off_trial001_attempt01 through trial005_attempt01.
For the remaining jumping blocks: start standing still, initiate one jump at
GO, then remain standing after landing until STOP. Return to the same marked
position and settle between trials. Keep this procedure fixed across fan speeds.

Prady's jumping notes are empty. His one-jump versus repeated-jump procedure
has not been confirmed, so exact movement-procedure equivalence is unresolved.

Files are saved locally under data/raw/FanSense/Vaseem and
data/processed/FanSense_packets/Vaseem. New data remains ignored by Git;
this session has not uploaded Vaseem's recordings.

## Final verification and handoff

Vaseem completed all 80 planned non-fall recordings: four activities x four fan
settings x five successful trials. A final full validation found exactly trials
001-005 in every successful activity/fan block, with 24,154 packets across the
80 successful three-second recordings. All passed native/export correspondence
checks and had raw companion logs; no unflagged recording failed validation.
There are 83 total saved attempts, including the three flagged attempts above.
Storage contains 83 native CSV/JSON/LOG sets and 83 converted CSV/mapping sets.
All 83 manifest activity reviews remain pending; none was automatically approved.
Prady's 80 manifest entries remain present.

The user explicitly deferred fall collection. No Vaseem fall attempts exist,
and no fall recorder was started. Today's non-fall collection is complete;
human activity review, confirmation of Prady's jump procedure and a separate
data backup/publication remain outstanding.
