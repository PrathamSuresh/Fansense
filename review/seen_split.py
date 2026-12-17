"""Freeze and run one capture-block split of the FanSense 28f recipe.

Run `python -m review.seen_split freeze` and then `python -m review.seen_split train`.
The trainer consumes the saved partition and never reads Pratham's packet files.
"""

import argparse
import csv
import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch import nn
from torch.utils.data import DataLoader, Dataset

from review.evaluation import decisions, evaluate
from src.data.fansense_peak_windows import peak_windows
from src.data.load_fansense import non_activity_reason, read_manifest, trial_key, validate_trial
from src.preprocessing.pipeline import process_recordings

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / 'data/raw/FanSense'
PACKETS = ROOT / 'data/processed/FanSense_packets'
RESULTS = ROOT / 'results/fansense_review_seen'
MANIFEST = RESULTS / 'split_manifest.csv'
PROTOCOL = RESULTS / 'protocol.json'
SEED, EPOCHS, PATIENCE, BATCH, WINDOW = 42, 25, 6, 32, 100
TRAIN_OFFSETS = tuple(range(-8, 9))
PARTICIPANTS = {'Kowshik', 'Prady', 'Vaseem'}
PARTITIONS = ('train', 'validation', 'test')
BLOCK_FIELDS = ('participant_id', 'session_id', 'activity', 'fan_setting')
ROW_FIELDS = ('recording_id', *BLOCK_FIELDS, 'trial', 'attempt', 'binary_label')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def eligible_rows():
    rows = [row for row in read_manifest(RAW) if row['participant_id'] in PARTICIPANTS
            and row['review_status'] == 'approved' and not non_activity_reason(row, RAW)]
    if len(rows) != 300 or len({trial_key(row) for row in rows}) != 300:
        raise ValueError('Expected exactly 300 unique approved development trials')
    return sorted(rows, key=lambda row: row['recording_id'])


def block_key(row):
    return tuple(row[field] for field in BLOCK_FIELDS)


def assignment_counts(rows):
    counts = {}
    for part in PARTITIONS:
        selected = [row for row in rows if row['partition'] == part]
        labels = Counter(int(row['binary_label']) for row in selected)
        counts[part] = {'recordings': len(selected), 'falls': labels[1], 'nonfalls': labels[0],
                        'blocks': len({block_key(row) for row in selected}),
                        'participants': dict(sorted(Counter(row['participant_id'] for row in selected).items())),
                        'participant_sessions': sorted({'/'.join(block_key(row)[:2]) for row in selected})}
    return counts


def freeze():
    if MANIFEST.exists() or PROTOCOL.exists():
        raise FileExistsError('The split is already frozen. Keep the existing manifest and run train.')
    blocks, strata = defaultdict(list), defaultdict(list)
    for row in eligible_rows():
        blocks[block_key(row)].append(row)
    for key, rows in sorted(blocks.items()):
        person, session, activity, _ = key
        if not session or sorted(int(row['trial']) for row in rows) != list(range(1, 6)):
            raise ValueError(f'Capture block does not contain five distinct trials: {key}')
        strata[person, activity].append(key)
    rng = random.Random(SEED)
    assigned = []
    for keys in strata.values():
        if {key[3] for key in keys} != {'off', 'low', 'medium', 'high'} or len(keys) != 4:
            raise ValueError('Expected four capture blocks per participant/activity')
        rng.shuffle(keys)
        for key, part in zip(keys, ('train', 'train', 'validation', 'test'), strict=True):
            assigned.extend({field: row[field] for field in ROW_FIELDS} |
                            {'capture_block': '/'.join(key), 'partition': part} for row in blocks[key])
    RESULTS.mkdir(parents=True, exist_ok=True)
    with MANIFEST.open('x', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=[*ROW_FIELDS, 'capture_block', 'partition'], lineterminator='\n')
        writer.writeheader()
        writer.writerows(sorted(assigned, key=lambda row: row['recording_id']))
    protocol = {
        'split_seed': SEED, 'training_seed': SEED, 'excluded_participant': 'Pratham',
        'group_fields': BLOCK_FIELDS, 'group_evidence': ['hardware/SESSION_LOG_2026-12-10.md',
            'hardware/SESSION_LOG_2026-12-11.md', 'hardware/SESSION_LOG_2026-12-15.md'],
        'split_rule': 'Sort capture-block keys, shuffle once per participant/activity with Python random.Random(42), assign 2/1/1 blocks to train/validation/test.',
        'shared_sessions_allowed': True, 'counts': assignment_counts(assigned),
        'dataset_manifest_sha256': sha(RAW / 'trial_manifest.csv'), 'split_manifest_sha256': sha(MANIFEST),
        'training': {'epochs_max': EPOCHS, 'patience': PATIENCE, 'batch_size': BATCH,
                     'initialization': 'random', 'optimizer': 'AdamW', 'learning_rate': .0008,
                     'weight_decay': .001, 'warmup_epochs': 3, 'schedule': '28f cosine after warmup',
                     'dropout': .15, 'loss': 'unweighted hard-label BCE with logits', 'gradient_clip': 1,
                     'train_offsets': TRAIN_OFFSETS, 'evaluation_offset': 0, 'window_packets': WINDOW,
                     'scaler_fit': 'train only, all 17 mean-centered offsets per source',
                     'checkpoint_selection': 'lowest validation BCE (improvement > 1e-5)',
                     'threshold_selection': 'validation only, maximize participant-mean balanced accuracy with >= 50% recall for each participant; ties closest to 0.5 then lower threshold'},
    }
    write_json(PROTOCOL, protocol)
    print(json.dumps(protocol, indent=2), flush=True)


def load_frozen(protocol):
    if sha(MANIFEST) != protocol['split_manifest_sha256'] or sha(RAW / 'trial_manifest.csv') != protocol['dataset_manifest_sha256']:
        raise ValueError('Frozen split or source manifest hash changed')
    with MANIFEST.open(encoding='utf-8', newline='') as stream:
        assigned = list(csv.DictReader(stream))
    approved = {row['recording_id']: row for row in eligible_rows()}
    if len(assigned) != len(approved) or {row['recording_id'] for row in assigned} != approved.keys():
        raise ValueError('Split does not exactly cover the approved development sources')
    data, blocks = defaultdict(list), {}
    for row in assigned:
        source = approved[row['recording_id']]
        if any(row[field] != source[field] for field in ROW_FIELDS):
            raise ValueError(f'Source and split metadata disagree for {row["recording_id"]}')
        key, part = block_key(source), row['partition']
        if part not in PARTITIONS or row['capture_block'] != '/'.join(key) or blocks.setdefault(key, part) != part:
            raise ValueError(f'Invalid partition or split capture block: {key}')
        data[part].append(source)
    if assignment_counts(assigned) != protocol['counts']:
        raise ValueError('Frozen counts changed')
    return data


def decode(rows):
    files = [validate_trial(row, RAW, PACKETS) for row in rows]
    recordings, _ = process_recordings(files)
    if len(recordings) != len(rows):
        raise ValueError('A reviewed trial failed CSI decoding or validation')
    for row in recordings:
        a = row['amplitude']
        if (a.ndim != 2 or a.shape[1] != 52 or len(a) < WINDOW
                or not np.isfinite(a).all() or not np.any(np.diff(a, axis=0))):
            raise ValueError(f'Malformed amplitude array: {row["recording_id"]}')
    return recordings


def fingerprint(array):
    return hashlib.sha256(np.ascontiguousarray(array, dtype='<f4').tobytes()).digest()


def audit_duplicates(data):
    """Check exact decoded sources and every contiguous 100-packet crop, at stride 1."""
    sources, windows = {}, {}
    cross_source_window_matches = 0
    for part, rows in data.items():
        for row in rows:
            owner = (part, row['recording_id'])
            a = row['amplitude']
            previous = sources.setdefault(fingerprint(a), owner)
            if previous != owner:
                raise ValueError(f'Exact duplicate recordings: {previous}, {owner}')
            for start in range(len(a) - WINDOW + 1):
                previous = windows.setdefault(fingerprint(a[start:start + WINDOW]), owner)
                if previous[0] != part:
                    raise ValueError(f'Exact duplicate window across partitions: {previous}, {owner}')
                cross_source_window_matches += previous != owner
    return {'unique_decoded_recordings': len(sources), 'unique_exact_100_packet_windows': len(windows),
            'cross_source_window_matches': cross_source_window_matches, 'cross_partition_matches': 0}


def centered_crops(recordings, offsets):
    x, labels, meta = peak_windows(recordings, offsets=offsets, size=WINDOW)
    return x - x.mean(axis=1, keepdims=True), labels, meta


def fit_scale(recordings):
    crops, _, _ = centered_crops(recordings, TRAIN_OFFSETS)
    packets = crops.reshape(-1, 52)
    q = np.quantile(packets, [.005, .25, .50, .75, .995], axis=0).astype(np.float32)
    return {'low': q[0], 'median': q[2], 'high': q[4], 'scale': np.maximum((q[3] - q[1]) / 1.349, 1e-3)}


class CenteredCrops(Dataset):
    def __init__(self, recordings, scaler, training):
        offsets = TRAIN_OFFSETS if training else (0,)
        values, labels, meta = centered_crops(recordings, offsets)
        expected = np.asarray([row['binary_label'] for row in recordings], dtype=np.int64)
        if not np.array_equal(labels, np.repeat(expected, len(offsets))):
            raise ValueError('Crop labels disagree with source labels')
        self.crops_meta = meta
        values = (np.clip(values, scaler['low'], scaler['high']) - scaler['median']) / scaler['scale']
        self.values = torch.from_numpy(values.reshape(len(recordings), len(offsets), WINDOW, 52)
                                       .transpose(0, 1, 3, 2).copy())
        self.labels = torch.from_numpy(expected)
        self.training = training
        self.random = torch.Generator().manual_seed(SEED)

    def __len__(self):
        return len(self.labels)

    def __getitem__(self, index):
        crop = int(torch.randint(self.values.shape[1], (), generator=self.random)) if self.training else 0
        return self.values[index, crop], self.labels[index]


class TemporalBlock(nn.Module):
    def __init__(self, width, dilation):
        super().__init__()
        self.path = nn.Sequential(nn.Conv1d(width, width, 5, padding=2 * dilation, dilation=dilation),
                                  nn.GroupNorm(8, width), nn.GELU(),
                                  nn.Conv1d(width, width, 3, padding=dilation, dilation=dilation),
                                  nn.GroupNorm(8, width))

    def forward(self, x):
        return nn.functional.gelu(x + self.path(x))


class TrialCNN(nn.Module):
    """The fixed 28f residual model for its one valid crop per recording."""

    def __init__(self):
        super().__init__()
        self.features = nn.Sequential(nn.Conv1d(52, 48, 7, stride=2, padding=3),
                                      nn.GroupNorm(8, 48), nn.GELU(),
                                      *(TemporalBlock(48, dilation) for dilation in (1, 2, 4)))
        self.head = nn.Sequential(nn.Dropout(.15), nn.Linear(96, 1))

    def forward(self, x):
        x = self.features(x)
        return self.head(torch.cat((x.mean(-1), x.amax(-1)), dim=1)).flatten()


def iterate(model, loader, device, optimizer=None, grad_scaler=None):
    training, amp = optimizer is not None, device.type == 'cuda'
    model.train(training)
    total, probabilities = 0., []
    with torch.set_grad_enabled(training):
        for x, y in loader:
            x, y = x.to(device, non_blocking=amp), y.to(device, non_blocking=amp)
            if training:
                optimizer.zero_grad(set_to_none=True)
            with torch.autocast(device.type, dtype=torch.float16, enabled=amp):
                logits = model(x).float()
                loss = nn.functional.binary_cross_entropy_with_logits(logits, y.float())
            if training:
                grad_scaler.scale(loss).backward()
                grad_scaler.unscale_(optimizer)
                nn.utils.clip_grad_norm_(model.parameters(), 1.)
                grad_scaler.step(optimizer)
                grad_scaler.update()
            total += loss.item() * len(y)
            probabilities.extend(logits.detach().sigmoid().cpu().tolist())
    return total / len(loader.dataset), np.asarray(probabilities)


def lr_factor(epoch):
    if epoch < 3:
        return (epoch + 1) / 3
    return .1 + .9 * (1 + np.cos(np.pi * (epoch - 2) / (EPOCHS - 3))) / 2


def select_threshold(validation):
    scores = np.unique(validation.p_fall)
    thresholds = np.unique(np.r_[0., (scores[:-1] + scores[1:]) / 2, .5, 1.])
    groups = [group for _, group in validation.groupby('participant_id', sort=True)]
    sweep = []
    for threshold in thresholds:
        by_person = [decisions(group.actual, group.p_fall >= threshold) for group in groups]
        sweep.append({'threshold': threshold, 'min_recall': min(row['fall_recall'] for row in by_person),
                      'mean_balanced_accuracy': np.mean([row['balanced_accuracy'] for row in by_person]),
                      'distance_from_half': abs(threshold - .5)})
    sweep = pd.DataFrame(sweep)
    best = sweep[sweep.min_recall >= .5].sort_values(
        ['mean_balanced_accuracy', 'distance_from_half', 'threshold'], ascending=[False, True, True]).iloc[0]
    sweep.to_csv(RESULTS / 'validation_threshold_sweep.csv', index=False)
    return float(best.threshold)


def prediction_frame(recordings, dataset, scores):
    return pd.DataFrame([{**{key: row[key] for key in ROW_FIELDS if key != 'binary_label'},
                          'actual': row['binary_label'], 'p_fall': score,
                          'peak_packet': crop['peak'], 'crop_start_packet': crop['start']}
                         for row, crop, score in zip(recordings, dataset.crops_meta, scores, strict=True)])


def train():
    if (RESULTS / 'test_predictions.csv').exists():
        raise FileExistsError('The frozen test has already been scored; existing results are preserved.')
    protocol = json.loads(PROTOCOL.read_text(encoding='utf-8'))
    raw_parts = load_frozen(protocol)
    data = {}
    for part, rows in raw_parts.items():
        data[part] = decode(rows)
        print(f'Validated and decoded {part} sources: {len(rows)}', flush=True)
    audit = audit_duplicates(data)
    print(f'Duplicate audit: {audit}', flush=True)
    scaler = fit_scale(data['train'])
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    amp = device.type == 'cuda'
    hardware = torch.cuda.get_device_name(device) if amp else 'CPU'
    print(f'PyTorch {torch.__version__}, {hardware}, AMP={amp}', flush=True)
    random.seed(SEED)
    np.random.seed(SEED)
    torch.manual_seed(SEED)
    torch.set_num_threads(4)
    if amp:
        torch.backends.cudnn.benchmark = False
        torch.backends.cudnn.deterministic = True
        torch.cuda.manual_seed_all(SEED)

    def loader(part):
        training = part == 'train'
        return DataLoader(CenteredCrops(data[part], scaler, training), batch_size=BATCH,
                          shuffle=training, pin_memory=amp, generator=torch.Generator().manual_seed(SEED))

    training, validation = loader('train'), loader('validation')
    model = TrialCNN().to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=.0008, weight_decay=.001)
    scheduler = torch.optim.lr_scheduler.LambdaLR(optimizer, lr_factor)
    grad_scaler = torch.amp.GradScaler('cuda', enabled=amp)
    history, best_loss, best_epoch = [], float('inf'), 0
    for epoch in range(1, EPOCHS + 1):
        train_loss, _ = iterate(model, training, device, optimizer, grad_scaler)
        val_loss, _ = iterate(model, validation, device)
        history.append({'epoch': epoch, 'train_bce': train_loss, 'validation_bce': val_loss,
                        'lr': optimizer.param_groups[0]['lr']})
        print(f'Epoch {epoch}: train BCE {train_loss:.5f}, validation BCE {val_loss:.5f}', flush=True)
        if val_loss < best_loss - 1e-5:
            best_loss, best_epoch = val_loss, epoch
            state = {key: value.detach().cpu().clone() for key, value in model.state_dict().items()}
        if not best_epoch:
            raise FloatingPointError('Nonfinite validation loss')
        if epoch - best_epoch >= PATIENCE:
            break
        scheduler.step()

    pd.DataFrame(history).to_csv(RESULTS / 'training_history.csv', index=False)
    model.load_state_dict(state)
    _, probabilities = iterate(model, validation, device)
    val = prediction_frame(data['validation'], validation.dataset, probabilities)
    threshold = select_threshold(val)
    val.assign(predicted=(val.p_fall >= threshold).astype(int), threshold=threshold).to_csv(
        RESULTS / 'validation_predictions.csv', index=False)
    checkpoint = RESULTS / 'seen_28f_seed42.pth'
    torch.save({'state_dict': state, 'scaler': {k: torch.from_numpy(v) for k, v in scaler.items()},
                'best_epoch': best_epoch, 'input_representation': 'crop_mean_centered',
                'split_manifest_sha256': sha(MANIFEST), 'threshold': threshold}, checkpoint)
    selection = {'best_epoch': best_epoch, 'epochs_run': epoch, 'validation_bce': best_loss,
                 'threshold': threshold, 'split_manifest_sha256': sha(MANIFEST),
                 'checkpoint_sha256': sha(checkpoint), 'device': hardware, 'amp': amp,
                 'torch_version': str(torch.__version__), 'duplicate_audit': audit,
                 'validation': evaluate(val.actual, val.p_fall, threshold)}
    write_json(RESULTS / 'selection_before_test.json', selection)
    print(f'Frozen checkpoint epoch {best_epoch} and validation threshold {threshold:.12f}', flush=True)

    test_loader = loader('test')
    _, probabilities = iterate(model, test_loader, device)
    test = prediction_frame(data['test'], test_loader.dataset, probabilities)
    test.assign(predicted=(test.p_fall >= threshold).astype(int), threshold=threshold).to_csv(
        RESULTS / 'test_predictions.csv', index=False)
    metrics = {'evaluation': 'seen participants, held-out capture blocks', 'counts': protocol['counts'],
               'selection_sha256': sha(RESULTS / 'selection_before_test.json'), 'threshold': threshold,
               'test': evaluate(test.actual, test.p_fall, threshold),
               'all_nonfall': evaluate(test.actual, np.zeros(len(test)), .5)}
    write_json(RESULTS / 'test_metrics.json', metrics)
    print(json.dumps(metrics, indent=2), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('freeze', 'train'))
    {'freeze': freeze, 'train': train}[parser.parse_args().action]()
