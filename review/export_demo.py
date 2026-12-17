"""Build the offline reviewer bundle from saved scores and real FanSense CSI.

Run from the repo root with `python -m review.export_demo`. The browser uses
the resulting JavaScript file directly, so it can open the demo over file://.
"""

import csv
import json
from collections import Counter

import numpy as np
import pandas as pd

from review.evaluation import evaluate
from review.seen_split import PACKETS, RAW, RESULTS, ROOT, sha
from src.data.fansense_peak_windows import peak_centre
from src.data.load_fansense import contained_path, non_activity_reason, read_manifest
from src.preprocessing.decode_csi import decode_recording

OUTPUTS = ROOT / 'outputs'
DESTINATION = ROOT / 'review/dashboard/demo_data.js'
SOURCES = {
    'dev_scores': OUTPUTS / 'model_improvement_28f/oof_predictions.csv',
    'dev_selection': OUTPUTS / 'model_improvement_28f/selection.json',
    'dev_metrics': OUTPUTS / 'model_improvement_28f/participant_metrics.csv',
    'holdout_scores': OUTPUTS / 'model_improvement_28g/holdout_recording_scores.csv',
    'holdout_metrics': OUTPUTS / 'model_improvement_28g/holdout_metrics.json',
    'holdout_receipt': OUTPUTS / 'model_improvement_28g/holdout_scoring_receipt.json',
    'holdout_protocol': OUTPUTS / 'model_improvement_28g/frozen_protocol.json',
    'holdout_checkpoint': OUTPUTS / 'model_improvement_28g/28g_final_model.pth',
    'audit': OUTPUTS / 'model_improvement_28h/per_recording_audit.csv',
    'crop_coverage': OUTPUTS / 'model_improvement_28h/fall_coverage.csv',
    'prior_28c': OUTPUTS / 'model_improvement_28c/participant_metrics.csv',
    'whole_ap': OUTPUTS / 'model_improvement_28i/development_ap.csv',
    'manifest': RAW / 'trial_manifest.csv',
}


def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        return list(csv.DictReader(stream))


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def unique_mapping(rows):
    mapped = {row['recording_id']: row for row in rows}
    if len(mapped) != len(rows):
        raise ValueError('Duplicate recording in saved source')
    return mapped


def close(actual, expected):
    np.testing.assert_allclose(float(actual), float(expected), rtol=0, atol=1e-10)


def recording_trace(row, audit):
    source = contained_path(PACKETS, row['csv_path'])
    packets = pd.read_csv(source, usecols=['data'])
    amplitude, _ = decode_recording(packets)
    z = (amplitude - amplitude.mean(0)) / (amplitude.std(0) + 1e-6)
    motion = np.convolve(np.abs(np.diff(z, axis=0)).mean(1), np.ones(15) / 15, mode='same')
    peak = peak_centre(amplitude)
    start = int(np.clip(peak - 50, 0, len(amplitude) - 100))
    if (len(amplitude), peak, start, start + 100) != tuple(int(audit[key]) for key in
            ('packet_count', 'peak_packet', 'crop_start_packet', 'crop_end_packet_exclusive')):
        raise ValueError(f'Crop provenance disagrees with 28h audit for {row["recording_id"]}')
    return {'peak': peak, 'start': start, 'radio': amplitude.mean(1).astype(float).round(4).tolist(),
            'motion': [None, *motion.round(5).tolist()]}


def build():
    sources = SOURCES.copy()
    if (RESULTS / 'test_metrics.json').exists():
        sources['seen_metrics'] = RESULTS / 'test_metrics.json'
        sources['seen_scores'] = RESULTS / 'test_predictions.csv'
        sources['seen_manifest'] = RESULTS / 'split_manifest.csv'
        sources['seen_selection'] = RESULTS / 'selection_before_test.json'
        sources['seen_checkpoint'] = RESULTS / 'seen_28f_seed42.pth'
    dev_selection = read_json(sources['dev_selection'])
    holdout_metrics = read_json(sources['holdout_metrics'])
    if sha(sources['manifest']) != dev_selection['manifest_sha256']:
        raise ValueError('The current raw manifest differs from the 28f manifest')
    for saved in dev_selection['checkpoints']:
        checkpoint = sources['dev_selection'].with_name(saved['file'])
        if sha(checkpoint) != saved['sha256']:
            raise ValueError(f'28f checkpoint hash changed for {checkpoint.name}')
        sources[checkpoint.stem] = checkpoint
    receipt = read_json(sources['holdout_receipt'])
    for key in ('protocol', 'checkpoint'):
        if not sha(sources[f'holdout_{key}']) == receipt[f'{key}_sha256'] == holdout_metrics[f'{key}_sha256']:
            raise ValueError(f'28g {key} differs from the saved scoring receipt')
    thresholds = {'dev': float(dev_selection['threshold']), 'holdout': float(holdout_metrics['threshold'])}
    available = {'dev': unique_mapping(read_csv(sources['dev_scores'])),
                 'holdout': unique_mapping(read_csv(sources['holdout_scores']))}
    audits = unique_mapping(read_csv(sources['audit']))
    if set(available['dev']) & set(available['holdout']):
        raise ValueError('Historical partitions overlap')
    if 'seen_metrics' in sources:
        seen = read_json(sources['seen_metrics'])
        seen_selection = read_json(sources['seen_selection'])
        for key, expected in [('selection', seen['selection_sha256']),
                              ('checkpoint', seen_selection['checkpoint_sha256']),
                              ('manifest', seen_selection['split_manifest_sha256'])]:
            if sha(sources[f'seen_{key}']) != expected:
                raise ValueError(f'Seen-test artifact hash differs for {key}')
        thresholds['seen'] = seen['threshold']
        available['seen'] = unique_mapping(read_csv(sources['seen_scores']))
        manifest = read_csv(sources['seen_manifest'])
        test_ids = {row['recording_id'] for row in manifest if row['partition'] == 'test'}
        if set(available['seen']) != test_ids or not test_ids <= set(available['dev']):
            raise ValueError('Seen scores differ from the preassigned test block IDs')
    rows = [row for row in read_manifest(RAW) if row['review_status'] == 'approved'
            and not non_activity_reason(row, RAW)]
    if {row['recording_id'] for row in rows} != set(available['dev']) | set(available['holdout']):
        raise ValueError('Historical score IDs do not cover the approved recordings')

    recordings = []
    for row in rows:
        rid = row['recording_id']
        label = int(row['binary_label'])
        scores = {}
        for name, table in available.items():
            if rid not in table:
                continue
            saved = table[rid]
            if int(saved['actual']) != label or saved.get('participant_id', saved.get('participant')) != row['participant_id']:
                raise ValueError(f'Score provenance disagrees for {rid}')
            score = float(saved['p_fall'])
            if not 0 <= score <= 1:
                raise ValueError(f'Invalid probability for {rid}')
            if 'predicted' in saved and int(saved['predicted']) != int(score >= thresholds[name]):
                raise ValueError(f'Saved threshold decision differs for {rid}')
            scores[name] = score
        audit = audits[rid]
        primary = 'holdout' if 'holdout' in scores else 'dev'
        close(scores[primary], audit['p_fall'])
        trace = recording_trace(row, audit)
        if 'seen' in scores:
            prediction = available['seen'][rid]
            if (int(prediction['peak_packet']), int(prediction['crop_start_packet'])) != (trace['peak'], trace['start']):
                raise ValueError(f'Seen-test crop disagrees for {rid}')
        recordings.append({'id': rid, 'person': row['participant_id'], 'activity': row['activity'],
                           'fan': row['fan_setting'], 'session': row['session_id'], 'trial': int(row['trial']),
                           'label': label, 'scores': scores, **trace})

    def metrics(name, person=None):
        selected = [row for row in recordings if name in row['scores'] and (person is None or person == row['person'])]
        return evaluate([row['label'] for row in selected], [row['scores'][name] for row in selected], thresholds[name])

    folds = {}
    for row in read_csv(sources['dev_metrics']):
        person = row['participant']
        folds[person] = metric = metrics('dev', person)
        for key, saved in [('tp', 'falls_caught'), ('fp', 'false_alarms'), ('accuracy', 'accuracy'),
                           ('balanced_accuracy', 'balanced_accuracy'), ('average_precision', 'pr_auc_ap')]:
            close(metric[key], row[saved])
    results = {name: metrics(name) for name in available}
    results['dev']['average_precision'] = float(np.mean([metric['average_precision'] for metric in folds.values()]))
    for name, expected in [('holdout', holdout_metrics), *([('seen', seen['test'])] if 'seen' in available else [])]:
        for key, actual in results[name].items():
            close(actual, expected[key])

    def best(name, label, positive):
        candidates = [row for row in recordings if name in row['scores'] and row['label'] == label
                      and (row['scores'][name] >= thresholds[name]) == positive]
        return (max if positive else min)(candidates, key=lambda row: row['scores'][name])['id']

    coverage = read_csv(sources['crop_coverage'])
    data = {'thresholds': thresholds, 'recordedMetrics': results, 'devFolds': folds,
            'seenCounts': seen['counts'] if 'seen' in available else None,
            'sources': {key: {'path': path.relative_to(ROOT).as_posix(), 'sha256': sha(path)} for key, path in sources.items()},
            'inventory': {'activities': dict(sorted(Counter(row['activity'] for row in recordings).items())),
                          'fans': dict(Counter(row['fan'] for row in recordings)),
                          'participants': len({row['person'] for row in recordings})},
            'diagnostics': {'priorAP': float(np.mean([float(row['pr_auc_ap']) for row in read_csv(sources['prior_28c'])])),
                            'wholeAP': float(next(row['whole'] for row in read_csv(sources['whole_ap']) if row['participant'] == 'mean')),
                            'verifiedFallIntervals': sum(int(row['verified']) for row in coverage),
                            'fallIntervals': sum(int(row['fall_recordings']) for row in coverage)},
            'examples': [{'id': best('dev', 1, True), 'set': 'dev', 'title': 'Fall caught'},
                         {'id': best('holdout', 1, False), 'set': 'holdout', 'title': 'Missed fall'},
                         {'id': best('dev', 0, False), 'set': 'dev', 'title': 'Correct non-fall'},
                         {'id': best('holdout', 0, True), 'set': 'holdout', 'title': 'False alarm'}]}
    DESTINATION.parent.mkdir(parents=True, exist_ok=True)
    with DESTINATION.open('w', encoding='utf-8', newline='\n') as stream:
        stream.write('// Generated by python -m review.export_demo from saved FanSense recordings and scores.\n')
        stream.write('window.FanSenseDemo = ' + json.dumps(data, ensure_ascii=False, indent=2)[:-1])
        stream.write(',"recordings":[\n')
        stream.write(',\n'.join(json.dumps(row, separators=(',', ':')) for row in recordings))
        stream.write('\n]};\n')
    print(json.dumps({'results': results, 'examples': data['examples']}, indent=2))
    print(f'Bundled {len(recordings)} recorded traces in {DESTINATION.relative_to(ROOT)} ({DESTINATION.stat().st_size:,} bytes).')


if __name__ == '__main__':
    build()
