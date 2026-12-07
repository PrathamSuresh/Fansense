"""Capture existing ESP-CSI firmware output without flashing or resetting it."""

import argparse
import ast
import csv
import json
import math
import re
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

import serial


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', default='COM3')
    parser.add_argument('--baud', type=int, default=921600)
    parser.add_argument('--seconds', type=int, default=45)
    parser.add_argument('--live', action='store_true', help='Display raw serial lines while saving the capture')
    args = parser.parse_args()
    if args.seconds <= 0:
        parser.error('--seconds must be positive')
    folder = Path(__file__).resolve().parents[2] / 'logs'
    folder.mkdir(exist_ok=True)
    stem = folder / datetime.now().strftime('csi_diagnostic_%Y%m%d_%H%M%S')
    counts = Counter(lines=0, csi_rows=0, ping_replies=0, ping_timeouts=0,
                     filter_log_messages=0, unparsed_csi_rows=0, valid_csi_rows=0)
    radio_totals = Counter()
    radio_reports = 0
    queue_dropped = 0
    serial_error = None
    device_times = []
    formats = Counter()
    header = None
    bins = Counter()
    ids = []
    port = serial.Serial(port=None, baudrate=args.baud, timeout=0.25)
    port.dtr = False
    port.rts = False
    port.port = args.port
    try:
        port.open()
    except serial.SerialException as exc:
        raise SystemExit(f'Cannot open {args.port}: {exc}. Close other serial monitors and retry.')
    print(f'Listening on {args.port} at {args.baud} for {args.seconds}s; keep the board running and connected (do not press RST)', flush=True)
    start = time.monotonic()
    pending = b''
    with port, stem.with_suffix('.log').open('w', encoding='utf-8') as log:
        while time.monotonic() - start < args.seconds:
            try:
                pending += port.read(max(1, min(port.in_waiting, 65536)))
            except (serial.SerialException, OSError) as exc:
                serial_error = str(exc)
                break
            while b'\n' in pending:
                raw, pending = pending.split(b'\n', 1)
                line = raw.decode('utf-8', errors='replace').rstrip('\r')
                elapsed = time.monotonic() - start
                log.write(f'{elapsed:09.3f} {line}\n')
                if args.live:
                    print(line, flush=True)
                counts['lines'] += 1
                if 'CSI_RX_DIAG window_ms=' in line:
                    report = {key: int(value) for key, value in re.findall(r'(\w+)=(\d+)', line)}
                    radio_reports += 1
                    queue_dropped = max(queue_dropped, report.pop('queue_dropped', 0))
                    radio_totals.update(report)
                for marker, key in [('PING: router replied', 'ping_replies'),
                                    ('PING: request timed out', 'ping_timeouts'),
                                    ('CSI filter skipped', 'filter_log_messages')]:
                    if marker in line:
                        counts[key] += 1
                if line.startswith('type,id,'):
                    header = next(csv.reader([line]))
                if line.startswith('CSI_DATA,'):
                    counts['csi_rows'] += 1
                    bins[int(elapsed // 5)] += 1
                    try:
                        row = next(csv.reader([line]))
                        # ESP32-S3 schema from this firmware, even if attached midstream.
                        names = header or 'type,id,mac,rssi,rate,sig_mode,mcs,bandwidth,smoothing,not_sounding,aggregation,stbc,fec_coding,sgi,noise_floor,ampdu_cnt,channel,secondary_channel,local_timestamp,ant,sig_len,rx_format,len,first_word,data'.split(',')
                        if len(row) != len(names):
                            raise ValueError('CSI row/header width mismatch')
                        fields = dict(zip(names, row))
                        values = ast.literal_eval(fields['data'])
                        if (not isinstance(values, list) or not values or len(values) != int(fields['len'])
                                or len(values) % 2 or any(type(x) not in (int, float) or not math.isfinite(x) for x in values)):
                            raise ValueError('Invalid CSI payload')
                        ids.append(int(row[1]))
                        device_times.append(int(fields['local_timestamp']))
                        counts['valid_csi_rows'] += 1
                        formats[str({k: fields.get(k) for k in ('sig_mode', 'sig_len', 'len')})] += 1
                    except (ValueError, TypeError, SyntaxError, KeyError, csv.Error):
                        counts['unparsed_csi_rows'] += 1
        if pending:
            log.write('PARTIAL ' + pending.decode('utf-8', errors='replace') + '\n')
    duration = time.monotonic() - start
    gaps = [(b-a) % 2**32 / 1000 for a, b in zip(device_times, device_times[1:])]
    summary = {
        'port': args.port, 'baud': args.baud,
        'duration_seconds': round(duration, 2),
        'valid_csi_rate_hz': round(counts['valid_csi_rows'] / duration, 3),
        'max_csi_gap_ms': round(max(gaps), 3) if gaps else None,
        'completed': serial_error is None, 'serial_error': serial_error,
        'radio_report_count': radio_reports, 'radio_report_totals': dict(radio_totals),
        'queue_dropped': queue_dropped,
        'radio_report_note': 'Five-second reports can straddle capture boundaries; queue_dropped is cumulative since boot.',
        'counts': dict(counts), 'first_csi_id': ids[0] if ids else None,
        'last_csi_id': ids[-1] if ids else None,
        'csi_rows_per_5_seconds': [bins[i] for i in range((args.seconds + 4) // 5)],
        'csi_formats': dict(formats), 'raw_log': str(stem.with_suffix('.log')),
    }
    stem.with_suffix('.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print(json.dumps(summary, indent=2), flush=True)
    if serial_error:
        raise SystemExit('USB serial disconnected; partial log and summary were saved. Recheck the current COM port.')


if __name__ == '__main__':
    main()
