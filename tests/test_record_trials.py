"""Protocol fixtures only: these simulated packets are not activity recordings."""

import csv
import io
import json
import tempfile
import time
import unittest
from pathlib import Path
from queue import Empty, Queue

from hardware.tools.record_trials import (
    FIRMWARE_HEADER, SerialReader, analyze, initialize, parse_packet, save_trial, wait_until_ready,
    configured_participants, resolve_participant,
)


def fixture_line(packet_id=1, timestamp=10000, length=256, first_word=0):
    fields = dict.fromkeys(FIRMWARE_HEADER, "0")
    fields.update(type="CSI_DATA", id=str(packet_id), local_timestamp=str(timestamp),
                  len=str(length), first_word=str(first_word), data=str([1, -2] * (length // 2)))
    stream = io.StringIO()
    csv.writer(stream).writerow([fields[key] for key in FIRMWARE_HEADER])
    return stream.getvalue().strip()


def event(packet_id, timestamp, length=256):
    return (0.1, "2026-12-07T00:00:00+00:00", fixture_line(packet_id, timestamp, length), FIRMWARE_HEADER)


class FakeSerial:
    def __init__(self):
        self.chunks = Queue()
        self.consumed = 0

    @property
    def in_waiting(self):
        return 65536

    def read(self, size):
        try:
            chunk = self.chunks.get(timeout=0.005)
            self.consumed += 1
            return chunk
        except Empty:
            return b""


class TrialRecorderTests(unittest.TestCase):
    def test_prepare_is_idempotent_and_has_no_fake_recordings(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            manifest = initialize(root)
            initialize(root)
            self.assertEqual(len(list(root.glob("ID*/*"))), 20)
            self.assertEqual(len(list(root.glob("ID*/*/*"))), 80)
            self.assertEqual({p.name for p in (root / "ID0" / "sit").iterdir()},
                             {"off", "low", "medium", "high"})
            self.assertEqual(list(root.rglob("ID*_*_trial*.csv")), [])
            self.assertEqual(len(manifest.read_text().splitlines()), 1)
            plan = json.loads((root / "collection_plan.json").read_text())
            self.assertEqual(plan["initial_planned_trials"], 100)

    def test_named_participants_follow_plan_without_recreating_id_folders(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            plan = {"participants": ["Prady", "Kowshik", "Pratham", "Vaseem"],
                    "participant_aliases": {"ID0": "Prady"}}
            (root / "collection_plan.json").write_text(json.dumps(plan))
            initialize(root)
            self.assertEqual(configured_participants(root), plan["participants"])
            self.assertTrue((root / "Prady/fall/off").is_dir())
            self.assertFalse((root / "ID0").exists())
            self.assertEqual(resolve_participant(root, "prady"), "Prady")
            self.assertEqual(resolve_participant(root, "ID0"), "Prady")
            with self.assertRaises(ValueError):
                resolve_participant(root, "UnknownPerson")
            plan["participants"] = ["../escape"]
            (root / "collection_plan.json").write_text(json.dumps(plan))
            with self.assertRaises(ValueError):
                initialize(root)

    def test_parse_preserves_256_values_and_rejects_bad_rows(self):
        self.assertEqual(parse_packet(fixture_line())["len"], "256")
        self.assertIsNone(parse_packet("I (100) PING: router replied"))
        with self.assertRaises(ValueError):
            parse_packet("CSI_DATA,1,broken")
        with self.assertRaises(ValueError):
            parse_packet(fixture_line().replace(',256,0,', ',104,0,'))
        with self.assertRaises(ValueError):
            parse_packet(fixture_line(first_word=2))

    def test_quality_distinguishes_timer_wrap_from_board_restart(self):
        _, wrapped = analyze([event(1, 2**32 - 5000), event(2, 5000)], 3)
        self.assertEqual(wrapped["device_restarts"], 0)
        self.assertEqual(wrapped["device_rate_hz"], 100)
        _, restarted = analyze([event(10, 20000), event(0, 5000)], 3)
        self.assertEqual(restarted["device_restarts"], 1)
        self.assertIsNone(restarted["device_rate_hz"])

    def test_zero_packet_and_104_payload_are_never_claimed_model_ready(self):
        _, empty = analyze([], 3)
        self.assertIn("no_packets", empty["quality_flags"])
        _, sized = analyze([event(1, 10000, 104)], 3)
        self.assertFalse(sized["model_ready"])
        self.assertIn("subcarrier_mapping_unverified", sized["quality_flags"])
        self.assertNotIn("needs_104_value_conversion", sized["quality_flags"])

    def test_traffic_rejects_non_lan_targets_and_invalid_rates(self):
        from hardware.tools.csi_traffic import CSITraffic
        for host in ("8.8.8.8", "127.0.0.1", "not-an-address"):
            with self.assertRaises(ValueError):
                CSITraffic(host)
        for rate in (0, 201):
            with self.assertRaises(ValueError):
                CSITraffic("192.168.0.15", rate=rate)

    def test_lltf_selection_excludes_dc_and_guards_and_preserves_iq_pairs(self):
        from hardware.tools.convert_lltf import convert_packet
        row = {"len": "128", "bandwidth": "0", "first_word": "0", "data": str(list(range(128)))}
        result = convert_packet(row)
        values = json.loads(result["data"])
        self.assertEqual(len(values), 104)
        self.assertEqual(values[:2], [3, 2])  # Native bin +1, real then imaginary.
        self.assertEqual(values[50:54], [53, 52, 77, 76])  # +26 followed by -26.
        self.assertEqual(values[-2:], [127, 126])
        self.assertEqual(row["len"], "128")  # Source dictionary is unchanged.
        with self.assertRaises(ValueError):
            convert_packet({**row, "first_word": "1"})
        with self.assertRaises(ValueError):
            convert_packet({**row, "bandwidth": "1"})
        with self.assertRaises(ValueError):
            convert_packet({**row, "len": "256"})

    def test_save_retries_without_overwrite_and_marks_interruption(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            manifest = initialize(root)
            metadata = dict(participant_id="ID0", activity="sit", binary_label=0,
                            session_id="test", fan_setting="off", trial=1,
                            started_utc="2026-12-07T00:00:00+00:00", requested_seconds=3,
                            notes="Protocol fixture, not a real trial")
            first = save_trial(root, manifest, [event(1, 10000)], metadata, 3, 80)
            original = (root / first["csv_path"]).read_bytes()
            retry = save_trial(root, manifest, [], metadata, 1, 80, interrupted=True)
            self.assertEqual(first["attempt"], 1)
            self.assertEqual(Path(first["csv_path"]).parent, Path("ID0/sit/off"))
            self.assertEqual(retry["attempt"], 2)
            self.assertIn("interrupted", retry["quality_flags"])
            self.assertEqual((root / first["csv_path"]).read_bytes(), original)
            with manifest.open(newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]["packet_count"], "1")
            with (root / first["csv_path"]).open(newline="") as stream:
                self.assertEqual(list(csv.DictReader(stream))[0]["len"], "256")
            low = save_trial(root, manifest, [], {**metadata, "fan_setting": "low"}, 3, 80)
            self.assertEqual(Path(low["csv_path"]).parent, Path("ID0/sit/low"))
            self.assertEqual(low["attempt"], 1)

    def test_native_export_and_manifest_agree(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "raw"
            manifest = initialize(root)
            metadata = dict(participant_id="ID0", activity="sit", binary_label=0,
                            session_id="fixture", fan_setting="off", trial=1,
                            started_utc="2026-12-07T00:00:00+00:00", requested_seconds=3,
                            notes="Protocol fixture only")
            result = save_trial(root, manifest, [event(1, 10000, 128)], metadata, 3, 80,
                                converted_root=Path(temporary) / "converted")
            self.assertTrue(result["shape_compatible_export_created"])
            self.assertFalse(result["model_ready"])
            with Path(result["converted_csv"]).open(newline="") as stream:
                packet = next(csv.DictReader(stream))
            self.assertEqual(packet["len"], "104")
            self.assertEqual(len(json.loads(packet["data"])), 104)
            self.assertNotIn("needs_104_value_conversion", result["quality_flags"])
            with manifest.open(newline="") as stream:
                saved = next(csv.DictReader(stream))
            self.assertNotIn("needs_104_value_conversion", saved["quality_flags"])

    def test_shell_command_at_readiness_does_not_start_capture(self):
        responses = iter(["python hardware/tools/record_trials.py --session collection01", "q"])
        self.assertFalse(wait_until_ready("ready", lambda _: next(responses)))
        self.assertTrue(wait_until_ready("ready", lambda _: ""))

    def test_attempt_ids_remain_reserved_after_native_files_are_removed(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "native"
            converted = Path(temporary) / "converted"
            manifest = initialize(root)
            metadata = dict(participant_id="ID0", activity="sit", binary_label=0,
                            session_id="fixture", fan_setting="off", trial=1,
                            started_utc="2026-12-08T00:00:00+00:00", requested_seconds=3,
                            notes="Protocol fixture only")
            first = save_trial(root, manifest, [event(1, 10000, 128)], metadata, 3, 80,
                               converted_root=converted)
            for path in (root / first["csv_path"]).parent.glob("*attempt01.*"):
                path.unlink()
            second = save_trial(root, manifest, [event(2, 20000, 128)], metadata, 3, 80,
                                converted_root=converted)
            self.assertEqual(second["attempt"], 2)
            self.assertTrue(second["shape_compatible_export_created"])
            for path in (root / second["csv_path"]).parent.glob("*attempt02.*"):
                path.unlink()
            for path in (converted / second["csv_path"]).parent.glob("*attempt02.*"):
                path.unlink()
            third = save_trial(root, manifest, [event(3, 30000, 128)], metadata, 3, 80,
                               converted_root=converted)
            self.assertEqual(third["attempt"], 3)

    def test_existing_converted_filename_is_reserved_without_manifest_entry(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary) / "native"
            converted = Path(temporary) / "converted"
            manifest = initialize(root)
            existing = converted / "ID0/sit/off/ID0_sit_fixture_fan_off_trial001_attempt01.mapping.json"
            existing.parent.mkdir(parents=True)
            existing.write_text("{}")
            metadata = dict(participant_id="ID0", activity="sit", binary_label=0,
                            session_id="fixture", fan_setting="off", trial=1,
                            started_utc="2026-12-08T00:00:00+00:00", requested_seconds=3,
                            notes="Protocol fixture only")
            summary = save_trial(root, manifest, [event(1, 10000, 128)], metadata, 3, 80,
                                 converted_root=converted)
            self.assertEqual(summary["attempt"], 2)
            self.assertEqual(existing.read_text(), "{}")

    def test_background_reader_excludes_idle_partial_and_late_packets(self):
        port = FakeSerial()
        reader = SerialReader(port)
        reader.thread.start()

        def wait_for_chunks(count):
            deadline = time.monotonic() + 2
            while port.consumed < count and time.monotonic() < deadline:
                time.sleep(0.005)
            self.assertGreaterEqual(port.consumed, count)
            # Let the reader process the bytes after read() returns.
            with reader.lock:
                pass
            time.sleep(0.015)

        try:
            partial = fixture_line(0).encode()
            port.chunks.put(b'I (1000) receiver: CSI_LINK ip=192.168.0.15 udp_port=5555 udp_received=0\n' + partial[:30])
            wait_for_chunks(1)
            self.assertEqual(reader.board_ip, "192.168.0.15")
            self.assertEqual(reader.udp_port, 5555)
            start, _ = reader.begin(0.2)
            port.chunks.put(partial[30:] + b"\n")
            port.chunks.put((fixture_line(1) + "\n").encode())
            wait_for_chunks(3)
            while time.monotonic() < start + 0.21:
                time.sleep(0.005)
            port.chunks.put((fixture_line(2) + "\n").encode())
            wait_for_chunks(4)
            packets, _ = analyze(reader.finish(), 0.2)
            self.assertEqual([packet["id"] for packet in packets], ["1"])
        finally:
            reader.stop.set()
            reader.thread.join(timeout=2)


if __name__ == "__main__":
    unittest.main()
