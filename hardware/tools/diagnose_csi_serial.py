"""Capture existing ESP-CSI firmware output without flashing or resetting it."""

import argparse
import csv
import json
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
                     filter_log_messages=0, unparsed_csi_rows=0)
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
    print(f'Listening on {args.port} at {args.baud} for {args.seconds}s; press RST once for a startup capture', flush=True)
    start = time.monotonic()
    pending = b''
    with port, stem.with_suffix('.log').open('w', encoding='utf-8') as log:
        while time.monotonic() - start < args.seconds:
            pending += port.read(max(1, min(port.in_waiting, 65536)))
            while b'\n' in pending:
                raw, pending = pending.split(b'\n', 1)
                line = raw.decode('utf-8', errors='replace').rstrip('\r')
                elapsed = time.monotonic() - start
                log.write(f'{elapsed:09.3f} {line}\n')
                if args.live:
                    print(line, flush=True)
                counts['lines'] += 1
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
                        ids.append(int(row[1]))
                        # ESP32-S3 schema from this firmware, even if attached midstream.
                        names = header or 'type,id,mac,rssi,rate,sig_mode,mcs,bandwidth,smoothing,not_sounding,aggregation,stbc,fec_coding,sgi,noise_floor,ampdu_cnt,channel,secondary_channel,local_timestamp,ant,sig_len,rx_format,len,first_word,data'.split(',')
                        fields = dict(zip(names, row))
                        formats[str({k: fields.get(k) for k in ('sig_mode', 'sig_len', 'len')})] += 1
                    except (ValueError, csv.Error):
                        counts['unparsed_csi_rows'] += 1
        if pending:
            log.write('PARTIAL ' + pending.decode('utf-8', errors='replace') + '\n')
    summary = {
        'port': args.port, 'baud': args.baud,
        'duration_seconds': round(time.monotonic() - start, 2),
        'counts': dict(counts), 'first_csi_id': ids[0] if ids else None,
        'last_csi_id': ids[-1] if ids else None,
        'csi_rows_per_5_seconds': [bins[i] for i in range((args.seconds + 4) // 5)],
        'csi_formats': dict(formats), 'raw_log': str(stem.with_suffix('.log')),
    }
    stem.with_suffix('.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == '__main__':
    main()
