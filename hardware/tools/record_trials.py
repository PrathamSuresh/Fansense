"""Record labelled, timed FanSense trials from the existing ESP32-S3 firmware.

Run --init-only to prepare the pilot folders without connecting to hardware.
Native CSI is preserved; the LLTF-only firmware also gets a separate 104-value export.
"""

import argparse
import ast
import csv
import json
import math
import re
import threading
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

try:
    from .csi_traffic import CSITraffic
    from .convert_lltf import convert_file
except ImportError:
    from csi_traffic import CSITraffic
    from convert_lltf import convert_file


ROOT = Path(__file__).resolve().parents[2]
ACTIVITIES = ("fall", "jump", "sit", "stand", "walk")
PARTICIPANTS = ("ID0", "ID1", "ID2", "ID3")
FANS = ("off", "low", "medium", "high")
FALL_CAPTURE_SECONDS = 3.0
FIRMWARE_HEADER = tuple(
    "type,id,mac,rssi,rate,sig_mode,mcs,bandwidth,smoothing,not_sounding,"
    "aggregation,stbc,fec_coding,sgi,noise_floor,ampdu_cnt,channel,"
    "secondary_channel,local_timestamp,ant,sig_len,rx_format,len,first_word,data"
    .split(",")
)
MANIFEST_HEADER = (
    "recording_id", "participant_id", "session_id", "activity", "binary_label",
    "fan_setting", "trial", "attempt", "started_utc", "requested_seconds",
    "captured_seconds", "packet_count", "host_rate_hz", "device_rate_hz",
    "max_device_gap_ms", "malformed_csi_rows", "device_restarts",
    "payload_lengths", "quality_flags", "review_status", "csv_path",
    "summary_path", "notes",
)


def configured_participants(root):
    plan = Path(root) / "collection_plan.json"
    names = json.loads(plan.read_text(encoding="utf-8-sig")).get("participants", []) if plan.exists() else list(PARTICIPANTS)
    if (not isinstance(names, list) or not names
            or any(not isinstance(name, str) or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,63}", name) for name in names)
            or len({name.lower() for name in names}) != len(names)):
        raise ValueError("Collection plan needs distinct, safe participant names or IDs")
    return names


def resolve_participant(root, value):
    names = configured_participants(root)
    plan = Path(root) / "collection_plan.json"
    aliases = json.loads(plan.read_text(encoding="utf-8-sig")).get("participant_aliases", {}) if plan.exists() else {}
    aliases = {key.lower(): target for key, target in aliases.items()}
    requested = aliases.get(value.lower(), value)
    for name in names:
        if name.lower() == requested.lower():
            return name
    raise ValueError("Unknown participant. Choose: " + ", ".join(names))


def initialize(root):
    """Create participant/activity/fan folders without pretend packet recordings."""
    root = Path(root)
    for participant in configured_participants(root):
        for activity in ACTIVITIES:
            for fan in FANS:
                (root / participant / activity / fan).mkdir(parents=True, exist_ok=True)
    manifest = root / "trial_manifest.csv"
    if not manifest.exists():
        with manifest.open("x", newline="", encoding="utf-8") as stream:
            csv.writer(stream).writerow(MANIFEST_HEADER)
    else:
        with manifest.open(newline="", encoding="utf-8-sig") as stream:
            if next(csv.reader(stream), None) != list(MANIFEST_HEADER):
                raise ValueError(f"Unexpected manifest header: {manifest}")
    plan = root / "collection_plan.json"
    if not plan.exists():
        with plan.open("x", encoding="utf-8") as stream:
            json.dump({
                "participants": list(PARTICIPANTS), "activities": list(ACTIVITIES),
                "trials_per_activity_per_person_per_fan": 5,
                "seconds_per_trial": 3, "initial_fan_setting": "off",
                "initial_planned_trials": 100, "all_four_fan_settings_trials": 400,
                "status": "pilot; acquisition rate and subcarrier conversion need validation",
            }, stream, indent=2)
    return manifest


def parse_packet(line, header=FIRMWARE_HEADER):
    """Parse complete CSI rows only, validating shape without changing values."""
    if not line.startswith("CSI_DATA,"):
        return None
    row = next(csv.reader([line], strict=True))
    if len(row) != len(header):
        raise ValueError("CSI row/header column count differs")
    fields = dict(zip(header, row))
    values = ast.literal_eval(fields["data"])
    if not isinstance(values, list) or not values:
        raise ValueError("CSI data must be a nonempty list")
    if any(type(value) not in (int, float) or not math.isfinite(value) for value in values):
        raise ValueError("CSI values must be finite numbers")
    if int(fields["len"]) != len(values) or len(values) % 2:
        raise ValueError("CSI declared length does not match complete I/Q pairs")
    timestamp = int(fields["local_timestamp"])
    if not 0 <= timestamp < 2**32:
        raise ValueError("Device timestamp is outside uint32 range")
    int(fields.get("id", fields.get("seq", "0")))
    if int(fields.get("first_word", fields.get("first_word_invalid", "0"))) not in (0, 1):
        raise ValueError("Unexpected first-word validity flag")
    return fields


class SerialReader:
    """Drain serial even during input/countdown so old buffered trials aren't saved."""

    def __init__(self, port):
        self.port = port
        self.lock = threading.Lock()
        self.stop = threading.Event()
        self.active = None
        self.error = None
        self.board_ip = None
        self.udp_port = 5555
        self.thread = threading.Thread(target=self.run, daemon=True)

    def run(self):
        pending = b""
        pending_started = None
        header = FIRMWARE_HEADER
        try:
            while not self.stop.is_set():
                chunk = self.port.read(max(1, min(self.port.in_waiting, 65536)))
                received = time.monotonic()
                if chunk and not pending:
                    pending_started = received
                pending += chunk
                while b"\n" in pending:
                    raw, pending = pending.split(b"\n", 1)
                    line_started = pending_started
                    pending_started = received if pending else None
                    stamp = time.monotonic()
                    line = raw.decode("utf-8", errors="replace").rstrip("\r")
                    link = re.search(r'CSI_LINK ip=(\d+\.\d+\.\d+\.\d+) udp_port=(\d+)', line)
                    if link:
                        self.board_ip = link.group(1)
                        self.udp_port = int(link.group(2))
                    if line.startswith(("type,id,", "type,seq,")):
                        header = tuple(next(csv.reader([line])))
                    with self.lock:
                        if self.active is not None:
                            start, deadline, events = self.active
                            if line_started is not None and start <= line_started <= stamp < deadline:
                                events.append((stamp - start, datetime.now(timezone.utc).isoformat(), line, header))
                # A missing newline must not grow memory indefinitely.
                if len(pending) > 1024 * 1024:
                    raise ValueError("Serial line exceeded 1 MiB; check baud/firmware")
        except Exception as exc:
            self.error = str(exc)

    def begin(self, seconds):
        with self.lock:
            start = time.monotonic()
            events = []
            self.active = (start, start + seconds, events)
            return start, datetime.now(timezone.utc).isoformat()

    def finish(self):
        with self.lock:
            events = self.active[2]
            self.active = None
            return events


def analyze(events, seconds, min_rate=80, interrupted=False):
    packets, gaps = [], []
    lengths = Counter()
    malformed = restarts = invalid_words = 0
    previous_time = previous_id = None
    for elapsed, host_time, line, header in events:
        try:
            fields = parse_packet(line, header)
        except (ValueError, SyntaxError, TypeError, KeyError, csv.Error):
            malformed += 1
            continue
        if fields is None:
            continue
        packets.append({"host_timestamp_utc": host_time, "host_elapsed_s": round(elapsed, 6), **fields})
        lengths[int(fields["len"])] += 1
        invalid_words += int(fields.get("first_word", fields.get("first_word_invalid", "0"))) != 0
        current = int(fields["local_timestamp"])
        packet_id = int(fields.get("id", fields.get("seq", "0")))
        restarted = previous_id is not None and packet_id < previous_id
        if previous_time is not None:
            delta = current - previous_time
            if delta < 0 and previous_time > 2**31 and current < 2**31 and not restarted:
                delta += 2**32  # ESP microsecond timer wraps about every 72 minutes.
            elif delta < 0:
                restarted = True
            if not restarted:
                gaps.append(delta)
        restarts += bool(restarted)
        previous_time, previous_id = current, packet_id
    flags = ["subcarrier_mapping_unverified"]
    rate = len(packets) / seconds if seconds > 0 else 0
    if not packets:
        flags.append("no_packets")
    if rate < min_rate:
        flags.append("low_rate")
    if packets and len(packets) < 100:
        flags.append("fewer_than_100_packets")
    if set(lengths) != {104}:
        flags.append("needs_104_value_conversion")
    if len(lengths) > 1:
        flags.append("mixed_payload_lengths")
    if malformed:
        flags.append("malformed_csi")
    if invalid_words:
        flags.append("invalid_first_word")
    if restarts:
        flags.append("device_restart")
    if gaps and max(gaps) > 100000:
        flags.append("gap_over_100ms")
    if interrupted:
        flags.append("interrupted")
    summary = {
        "packet_count": len(packets), "host_rate_hz": round(rate, 3),
        "device_rate_hz": round((len(packets) - 1) * 1e6 / sum(gaps), 3)
        if gaps and sum(gaps) > 0 and not restarts else None,
        "max_device_gap_ms": round(max(gaps) / 1000, 3) if gaps else None,
        "malformed_csi_rows": malformed, "device_restarts": restarts,
        "invalid_first_word_rows": invalid_words,
        "payload_lengths": dict(lengths), "quality_flags": flags,
        "model_ready": False, "review_status": "pending_review",
    }
    return packets, summary


def save_trial(root, manifest, events, metadata, captured_seconds, min_rate, interrupted=False, converted_root=None):
    packets, summary = analyze(events, captured_seconds, min_rate, interrupted)
    folder = root / metadata["participant_id"] / metadata["activity"] / metadata["fan_setting"]
    base = (f'{metadata["participant_id"]}_{metadata["activity"]}_'
            f'{metadata["session_id"]}_fan_{metadata["fan_setting"]}_trial{metadata["trial"]:03d}')
    with Path(manifest).open(encoding="utf-8-sig", newline="") as stream:
        reserved_ids = {row["recording_id"] for row in csv.DictReader(stream)}
    attempt = 1
    while True:
        stem = folder / f"{base}_attempt{attempt:02d}"
        # Raw files may have been moved/deleted while history or exports remain.
        # Never reuse an ID found in either storage root or in the manifest.
        converted_stem = Path(converted_root) / stem.relative_to(root) if converted_root is not None else None
        if (stem.name in reserved_ids or stem.with_suffix(".csv").exists()
                or stem.with_suffix(".json").exists()
                or (converted_stem is not None and
                    (converted_stem.with_suffix(".csv").exists()
                     or converted_stem.with_suffix(".mapping.json").exists()))):
            attempt += 1
            continue
        try:
            raw_stream = stem.with_suffix(".log").open("x", encoding="utf-8")
            break
        except FileExistsError:
            attempt += 1
    with raw_stream:
        for elapsed, host_time, line, _ in events:
            raw_stream.write(f"{elapsed:.6f} {host_time} {line}\n")
    columns = list(dict.fromkeys(key for packet in packets for key in packet))
    if not columns:
        columns = ["host_timestamp_utc", "host_elapsed_s", *FIRMWARE_HEADER]
    with stem.with_suffix(".csv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(packets)
    csv_path = stem.with_suffix(".csv").relative_to(root).as_posix()
    summary_path = stem.with_suffix(".json").relative_to(root).as_posix()
    summary.update(metadata, attempt=attempt, captured_seconds=round(captured_seconds, 6),
                   recording_id=stem.name, csv_path=csv_path, summary_path=summary_path,
                   min_rate_hz=min_rate, port_timestamp_note="Host time marks complete-line receipt, not RF arrival.")
    if converted_root is not None and packets and not interrupted:
        destination = Path(converted_root) / csv_path
        try:
            convert_file(stem.with_suffix(".csv"), destination)
            summary["converted_csv"] = str(destination.resolve())
            summary["shape_compatible_export_created"] = True
            summary["quality_flags"] = [flag for flag in summary["quality_flags"]
                                        if flag not in ("needs_104_value_conversion", "subcarrier_mapping_unverified")]
            summary["mapping_note"] = "Documented LLTF map applied; exact WiFall acquisition-side ordering is unpublished. Validate on the labelled pilot."
        except (ValueError, OSError) as exc:
            summary["shape_compatible_export_created"] = False
            summary["conversion_error"] = str(exc)
    with stem.with_suffix(".json").open("x", encoding="utf-8") as stream:
        json.dump(summary, stream, indent=2)
    row = {key: summary.get(key, "") for key in MANIFEST_HEADER}
    row["payload_lengths"] = json.dumps(summary["payload_lengths"], sort_keys=True)
    row["quality_flags"] = ";".join(summary["quality_flags"])
    with manifest.open("a", encoding="utf-8", newline="") as stream:
        csv.DictWriter(stream, fieldnames=MANIFEST_HEADER).writerow(row)
    return summary


def wait_until_ready(prompt, input_fn=None):
    """Only a blank Enter starts capture; pasted shell commands are rejected."""
    input_fn = input_fn or input
    while True:
        response = input_fn(prompt).strip()
        if not response:
            return True
        if response.lower() == "q":
            return False
        print("Not started. Press Enter with no text to record, or type q to exit. "
              "Run Python commands only after the PowerShell PS ...> prompt returns.", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "data/raw/FanSense")
    parser.add_argument("--converted-root", type=Path, default=ROOT / "data/processed/FanSense_packets",
                        help="Separate 104-value exports; raw recordings are always preserved")
    parser.add_argument("--init-only", action="store_true", help="Create folders and empty manifest; no serial connection")
    parser.add_argument("--participant", help="Participant name/ID from collection_plan.json (case-insensitive)")
    parser.add_argument("--activity", choices=ACTIVITIES, help="Omit to collect all five activities")
    parser.add_argument("--fan", choices=FANS, default="off")
    parser.add_argument("--session", default=datetime.now().strftime("%Y%m%d_session01"))
    parser.add_argument("--trials", type=int, default=5)
    parser.add_argument("--start-trial", type=int, default=1, help="First trial number when resuming")
    parser.add_argument("--seconds", type=float, default=3,
                        help="Non-fall capture duration; fall captures are fixed at three seconds for all participants")
    parser.add_argument("--countdown", type=int, default=3)
    parser.add_argument("--port", default="COM3")
    parser.add_argument("--baud", type=int, default=921600)
    parser.add_argument("--esp-ip", help="Receiver LAN IPv4; detected from USB status when omitted")
    parser.add_argument("--rate", type=float, default=100, help="Controlled UDP packet target per second (1..200)")
    parser.add_argument("--no-traffic", action="store_true", help="Use an independently running traffic source")
    parser.add_argument("--min-rate", type=float, default=80, help="Pilot low-rate flag threshold, not a guarantee of WiFall compatibility")
    parser.add_argument("--notes", default="", help="Room/layout, fan model, movement instructions or other session notes")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.session):
        parser.error("--session must contain only letters, digits, underscores or hyphens")
    if (not math.isfinite(args.seconds) or args.seconds <= 0 or args.trials < 1
            or args.start_trial < 1 or args.countdown < 0 or args.baud < 1
            or not math.isfinite(args.min_rate) or args.min_rate <= 0
            or not math.isfinite(args.rate) or not 1 <= args.rate <= 200):
        parser.error("seconds/trials/start-trial/baud/min-rate must be positive; countdown must be nonnegative")
    if not args.init_only and not args.participant:
        parser.error("--participant is required to record")
    args.root = args.root.resolve()
    if args.participant:
        try:
            args.participant = resolve_participant(args.root, args.participant)
        except ValueError as exc:
            parser.error(str(exc))
    manifest = initialize(args.root)
    print(f"Collection folder: {args.root}")
    if args.init_only:
        print("Prepared 4 participants x 5 activities x 4 fan folders. Plan: 100 trials per fan setting.")
        return
    try:
        import serial
    except ImportError:
        raise SystemExit("Install pyserial: python -m pip install -r hardware/requirements.txt")
    port = serial.Serial(port=None, baudrate=args.baud, timeout=0.05)
    port.dtr = port.rts = False
    port.port = args.port
    try:
        port.open()
    except serial.SerialException as exc:
        raise SystemExit(f"Cannot open {args.port}: {exc}. Close the ESP-IDF monitor and retry.")
    reader = SerialReader(port)
    reader.thread.start()
    traffic = None
    print("Receiver stays on. Do not reset between trials. Close other serial monitors.")
    print("Raw values are preserved; a separate 52-subcarrier copy is exported. Review activity labels before training.")
    try:
        if not args.no_traffic:
            if not args.esp_ip:
                print("Detecting receiver IP from USB status (up to 12 seconds)...", flush=True)
                deadline = time.monotonic() + 12
                while not reader.board_ip and not reader.error and time.monotonic() < deadline:
                    time.sleep(0.05)
            address = args.esp_ip or reader.board_ip
            if not address:
                raise RuntimeError("No receiver IP status found. Use the updated firmware or supply --esp-ip with its LAN address.")
            traffic = CSITraffic(address, reader.udp_port, args.rate).start()
            print(f"Controlled traffic running at {args.rate:g} packets/s through the router to {address}", flush=True)
        print("Checking reception for five seconds before participant trials...", flush=True)
        check_start, _ = reader.begin(5)
        while time.monotonic() < check_start + 5:
            if reader.error or (traffic and traffic.error):
                raise RuntimeError(reader.error or traffic.error)
            time.sleep(0.02)
        _, check = analyze(reader.finish(), 5, args.min_rate)
        print(f'Reception check: {check["host_rate_hz"]} CSI rows/s', flush=True)
        if (check["host_rate_hz"] < args.min_rate or check["malformed_csi_rows"]
                or check["device_restarts"] or set(check["payload_lengths"]) != {128}):
            raise RuntimeError("Reception check failed; no participant trials recorded. Check the laptop's router connection and receiver status.")
        for activity in (args.activity,) if args.activity else ACTIVITIES:
            seconds = FALL_CAPTURE_SECONDS if activity == "fall" else args.seconds
            print(f"{activity}: {seconds:g}-second captures", flush=True)
            if activity == "fall":
                print("Getting up is outside the capture. Do not rush the staged movement or recovery for the timer.", flush=True)
            trial = args.start_trial
            while trial < args.start_trial + args.trials:
                prompt = f"{args.participant} | {activity} | fan {args.fan} | trial {trial}: Enter when ready, or q to quit: "
                if not wait_until_ready(prompt):
                    return
                for number in range(args.countdown, 0, -1):
                    print(number, flush=True)
                    time.sleep(1)
                if reader.error:
                    raise RuntimeError(reader.error)
                if traffic and traffic.error:
                    raise RuntimeError(f"Traffic source failed: {traffic.error}")
                print("\aGO - perform the activity", flush=True)
                start, started_utc = reader.begin(seconds)
                interrupted = False
                try:
                    while time.monotonic() < start + seconds:
                        if reader.error:
                            interrupted = True
                            break
                        time.sleep(min(0.02, max(0, start + seconds - time.monotonic())))
                except KeyboardInterrupt:
                    interrupted = True
                events = reader.finish()
                captured = min(seconds, time.monotonic() - start)
                if activity == "fall":
                    print("\aSTOP - recording finished; recover when comfortable, without rushing", flush=True)
                else:
                    print("\aSTOP - recording finished; return to the start position", flush=True)
                metadata = dict(participant_id=args.participant, activity=activity,
                                binary_label=int(activity == "fall"), fan_setting=args.fan,
                                session_id=args.session, trial=trial, started_utc=started_utc,
                                requested_seconds=seconds, notes=args.notes,
                                traffic_source="laptop_udp_via_router" if traffic else "external",
                                traffic_target_hz=args.rate if traffic else None,
                                receiver_ip=traffic.target[0] if traffic else None)
                summary = save_trial(args.root, manifest, events, metadata, captured, args.min_rate,
                                     interrupted, converted_root=args.converted_root)
                if summary.get("converted_csv"):
                    print(f'52-subcarrier export: {summary["converted_csv"]}')
                elif summary.get("conversion_error"):
                    print(f'Raw saved; conversion needs review: {summary["conversion_error"]}')
                print(f'Saved {summary["csv_path"]}: {summary["packet_count"]} packets, {summary["host_rate_hz"]} rows/s')
                print("Review: " + (", ".join(summary["quality_flags"]) or "capture checks passed; verify the activity label"))
                if reader.error:
                    raise RuntimeError(reader.error)
                if interrupted:
                    return
                if summary["quality_flags"] or not summary.get("shape_compatible_export_created"):
                    print("Capture quality failed: this trial does not count. Press Enter at the next prompt to repeat the same trial number, or q to stop.", flush=True)
                else:
                    trial += 1
    except (KeyboardInterrupt, EOFError):
        print("\nStopped before the next trial.")
    except RuntimeError as exc:
        raise SystemExit(f"Serial capture stopped: {exc}")
    finally:
        if traffic:
            traffic.close()
        reader.stop.set()
        reader.thread.join(timeout=2)
        port.close()


if __name__ == "__main__":
    main()
