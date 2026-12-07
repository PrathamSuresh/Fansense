"""Validate paced CSI reception without creating labelled participant trials."""

import argparse
import csv
import json
import re
import time
from datetime import datetime
from pathlib import Path

import serial

try:
    from .record_trials import SerialReader, analyze
    from .csi_traffic import CSITraffic
except ImportError:
    from record_trials import SerialReader, analyze
    from csi_traffic import CSITraffic


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", default="COM3")
    parser.add_argument("--seconds", type=float, default=60)
    parser.add_argument("--rate", type=float, default=100)
    parser.add_argument("--esp-ip")
    args = parser.parse_args()
    if not 1 <= args.seconds <= 600 or not 1 <= args.rate <= 200:
        parser.error("seconds must be 1..600 and rate must be 1..200")
    port = serial.Serial(port=None, baudrate=921600, timeout=0.05)
    port.dtr = port.rts = False
    port.port = args.port
    port.open()
    reader = SerialReader(port)
    reader.thread.start()
    traffic = None
    try:
        print("Detecting receiver IP from USB status...", flush=True)
        deadline = time.monotonic() + 12
        while not (args.esp_ip or reader.board_ip) and not reader.error and time.monotonic() < deadline:
            time.sleep(0.05)
        address = args.esp_ip or reader.board_ip
        if not address:
            raise RuntimeError(reader.error or "No CSI_LINK status; the board needs the updated firmware")
        traffic = CSITraffic(address, reader.udp_port, args.rate).start()
        print(f"Receiver {address}: warming up controlled traffic for 3 seconds", flush=True)
        time.sleep(3)
        start, started = reader.begin(args.seconds)
        print(f"Measuring {args.seconds:g} seconds; no human activity labels are being recorded", flush=True)
        next_report = start + 15
        reported_events = 0
        received_rows = 0
        while time.monotonic() < start + args.seconds:
            if reader.error or traffic.error:
                raise RuntimeError(reader.error or traffic.error)
            time.sleep(0.02)
            if time.monotonic() >= next_report:
                with reader.lock:
                    batch = reader.active[2][reported_events:]
                    reported_events = len(reader.active[2])
                received_rows += sum(line.startswith("CSI_DATA,") for _, _, line, _ in batch)
                elapsed = time.monotonic() - start
                print(f"Progress {elapsed:.0f}s: {received_rows} CSI rows ({received_rows / elapsed:.1f}/s)", flush=True)
                next_report += 15
        events = reader.finish()
        packets, summary = analyze(events, args.seconds, min_rate=80)
        dropped = [int(x) for _, _, line, _ in events
                   for x in re.findall(r'queue_dropped=(\d+)', line)]
        summary.update(purpose="equipment_validation_only_no_activity_labels",
                       started_utc=started, receiver_ip=address, rate_target_hz=args.rate,
                       duration_seconds=args.seconds, traffic_source="laptop_udp_via_router",
                       queue_dropped_since_boot=max(dropped) if dropped else None,
                       rate_check_passed=summary["host_rate_hz"] >= 80,
                       serial_integrity_passed=summary["malformed_csi_rows"] == 0,
                       full_model_compatibility_verified=False)
        summary["capture_check_passed"] = (
            summary["rate_check_passed"] and summary["serial_integrity_passed"]
            and summary["device_restarts"] == 0 and summary["invalid_first_word_rows"] == 0
            and summary["queue_dropped_since_boot"] == 0
            and summary["max_device_gap_ms"] is not None
            and summary["max_device_gap_ms"] <= 100
        )
        folder = Path(__file__).resolve().parents[2] / "logs"
        folder.mkdir(exist_ok=True)
        stem = folder / datetime.now().strftime("receiver_validation_%Y%m%d_%H%M%S")
        with stem.with_suffix(".log").open("x", encoding="utf-8") as stream:
            for elapsed, host_time, line, _ in events:
                stream.write(f"{elapsed:.6f} {host_time} {line}\n")
        if packets:
            with stem.with_suffix(".csv").open("x", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=list(packets[0]))
                writer.writeheader()
                writer.writerows(packets)
        summary["raw_log"] = str(stem.with_suffix(".log"))
        with stem.with_suffix(".json").open("x", encoding="utf-8") as stream:
            json.dump(summary, stream, indent=2)
        print(json.dumps(summary, indent=2), flush=True)
    finally:
        if traffic:
            traffic.close()
        reader.stop.set()
        reader.thread.join(timeout=2)
        port.close()


if __name__ == "__main__":
    main()
