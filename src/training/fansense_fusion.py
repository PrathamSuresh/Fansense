"""Notebook 31: person-normalised CNN-LSTM + feature model, fused. New file; nothing existing changed.

Same protocol as notebooks 29/30 (src/training/fansense_personal.py):
leave-one-person-out; test = target's 75 fan-on trials; "personal" also trains on the
target's 25 fan-off trials ("calibration"); CNN-LSTM checkpoints chosen on the other
people's trial 5 only.

What is new:
1. Per-person scaling (CNN-LSTM). Each window is still mean-centred per subcarrier,
   but is then divided by the per-subcarrier std of THAT person's fan-off windows,
   instead of one scale fitted on the training people. Only the signal is used, no
   labels, so it is also allowed in the "cross" condition (the new person records a
   short fan-off session; nobody has to say which trials are falls).
2. Feature model with nested selection. 25 hand-made trial features
   (src/data/fansense_features.py). For each target person, the normalisation (none /
   per-person fan-off), the model (logistic regression / extra trees / gradient
   boosting) and the calibration weight (1 or 5) are chosen by leave-one-person-out
   over the OTHER three people only (fall F1 at 0.5). The target's results are never
   used to choose.
3. Fusion: fixed 50/50 average of the CNN-LSTM and the feature model's fall
   probability, threshold 0.5. Not tuned.
"""

import itertools
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from torch.utils.data import DataLoader, TensorDataset

from src.data.fansense_features import per_person_norm
from src.data.fansense_peak_windows import peak_windows
from src.models.cnn_lstm import CNNLSTM
from src.training.fansense_personal import TRAIN_OFFSETS, split
from src.training.train_model import train_model

PEOPLE = ("Kowshik", "Prady", "Pratham", "Vaseem")
SEEDS = (7, 42, 123)


# ---------------------------------------------------------------- 1. CNN-LSTM
def person_scales(recordings):
    """Per-subcarrier std of each person's mean-centred fan-off windows (no labels used)."""
    out = {}
    for p in PEOPLE:
        ref = [r for r in recordings if r["participant_id"] == p and r["fan_setting"] == "off"]
        X, _, _ = peak_windows(ref, offsets=TRAIN_OFFSETS)
        X = X - X.mean(1, keepdims=True)
        out[p] = X.reshape(-1, X.shape[-1]).std(0) + 1e-6
    return out


def _prep(recs, offsets, scales):
    X, y, meta = peak_windows(recs, offsets=offsets)
    X = X - X.mean(1, keepdims=True)
    X = X / np.stack([scales[m["participant_id"]] for m in meta])[:, None, :]
    return X, y, meta


def run_cnn_lstm(recordings, target, condition, seed, root, run_name="fansense_ppscale", retrain=False, device="cpu"):
    """Train (or load) one person-scaled CNN-LSTM; return test trials with p_fall.
    condition: 'cross_scratch' or 'personal_scratch' (same meaning as notebook 29)."""
    root = Path(root)
    scales = person_scales(recordings)
    train, val, test = split(recordings, target, condition)
    Xtr, ytr, _ = _prep(train, TRAIN_OFFSETS, scales)
    Xva, yva, _ = _prep(val, (0,), scales)
    Xte, _, mte = _prep(test, (0,), scales)
    tag = f"{run_name}_{condition}_{target}_seed{seed}"
    ckpt = root / "checkpoints/CNN_LSTM" / f"best_model_{tag}.pth"
    torch.manual_seed(seed); np.random.seed(seed)
    model = CNNLSTM(in_channels=52, num_classes=2, dropout=0.3, use_diff=True, augment=True).to(device)
    if retrain or not ckpt.exists():
        tl = DataLoader(TensorDataset(torch.tensor(Xtr), torch.tensor(ytr)), batch_size=32, shuffle=True)
        vl = DataLoader(TensorDataset(torch.tensor(Xva), torch.tensor(yva)), batch_size=32)
        c = np.bincount(ytr, minlength=2)
        w = torch.tensor(len(ytr) / (2 * c), dtype=torch.float32)
        train_model(model, tl, vl, torch.optim.Adam(model.parameters(), lr=1e-3, weight_decay=1e-4), device,
                    checkpoint_path=ckpt, history_path=root / "results/FUSION" / run_name / "histories" / f"{tag}.csv",
                    epochs=50, patience=10, class_weights=w)
    model.load_state_dict(torch.load(ckpt, map_location=device, weights_only=True))
    model.eval()
    with torch.no_grad():
        p = torch.softmax(model(torch.tensor(Xte, device=device)), 1)[:, 1].cpu().numpy()
    return pd.DataFrame(mte).assign(target=target, condition=condition, seed=seed, p_fall=p)


# ---------------------------------------------------------------- 2. feature model
MODELS = {
    "logreg": lambda s: make_pipeline(StandardScaler(), LogisticRegression(C=0.3, class_weight="balanced", max_iter=2000)),
    "et": lambda s: ExtraTreesClassifier(300, min_samples_leaf=2, class_weight="balanced_subsample", random_state=s, n_jobs=-1),
    "hgb": lambda s: HistGradientBoostingClassifier(max_depth=3, learning_rate=0.05, max_iter=300,
                                                    class_weight="balanced", random_state=s),
}


class FeatureExperiment:
    def __init__(self, X, meta):
        self.meta = meta.reset_index(drop=True)
        self.y = self.meta["binary_label"].to_numpy()
        self.pid = self.meta["participant_id"].to_numpy()
        self.fanoff = (self.meta["fan_setting"] == "off").to_numpy()
        self.norms = {"none": X, "pp_fanoff": per_person_norm(X, self.meta, self.fanoff)}

    def _masks(self, target, pool, personal):
        me = self.pid == target
        tr = np.isin(self.pid, list(pool)) & ~me
        if personal:
            tr |= me & self.fanoff
        return tr, me & ~self.fanoff

    def _predict(self, cfg, target, pool, personal, seeds):
        norm, model, w = cfg
        tr, te = self._masks(target, pool, personal)
        X = self.norms[norm]
        sw = np.where(self.pid[tr] == target, w, 1.0)
        ps = []
        for s in seeds:
            m = MODELS[model](s)
            if model == "logreg":
                m.fit(X[tr], self.y[tr], logisticregression__sample_weight=sw)
            else:
                m.fit(X[tr], self.y[tr], sample_weight=sw)
            ps.append(m.predict_proba(X[te])[:, 1])
        return np.mean(ps, 0), te

    def run(self, personal):
        """Nested leave-one-person-out. Returns (test DataFrame with p_fall, chosen config per target)."""
        cfgs = list(itertools.product(self.norms, MODELS, (1, 5) if personal else (1,)))
        out, chosen = [], {}
        warnings.filterwarnings("ignore")
        for t in PEOPLE:
            inner = [p for p in PEOPLE if p != t]
            score = {}
            for cfg in cfgs:
                f1s = []
                for v in inner:
                    p, te = self._predict(cfg, v, inner, personal, (0,))
                    f1s.append(f1_score(self.y[te], p >= 0.5))
                score[cfg] = float(np.mean(f1s))
            best = max(cfgs, key=lambda c: score[c])        # first best on ties
            chosen[t] = {"norm": best[0], "model": best[1], "calibration_weight": best[2], "inner_f1": round(score[best], 3)}
            p, te = self._predict(best, t, PEOPLE, personal, SEEDS)
            out.append(self.meta[te].assign(target=t, p_fall=p))
        return pd.concat(out, ignore_index=True), chosen


# ---------------------------------------------------------------- 3. fusion
def fuse(cnn_lstm, features):
    """Per seed: average the CNN-LSTM's p_fall with the feature model's p_fall (50/50), threshold 0.5."""
    f = features.set_index("recording_id")["p_fall"]
    out = cnn_lstm.copy()
    out["p_fall"] = (out["p_fall"].to_numpy() + f.reindex(out["recording_id"]).to_numpy()) / 2
    out["pred"] = (out["p_fall"] >= 0.5).astype(int)
    return out
