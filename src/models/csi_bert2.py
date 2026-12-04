"""CSI-BERT2 for FanSense fall detection.

The backbone (`CSIBERTBackbone`) and the attention-pooling head (`SelfAttention`)
are adapted from CSI-BERT2 by Zijian Zhao, Fanyi Meng, Zhonghao Lyu, Hang Li,
Xiaoyang Li and Guangxu Zhu:

    "CSI-BERT2: A BERT-inspired Framework for Efficient CSI Prediction and
    Classification in Wireless Communication and Sensing",
    IEEE Transactions on Mobile Computing, 2025. DOI: 10.1109/TMC.2025.3640420
    Model and code: https://huggingface.co/RS2002/CSI-BERT2  (Apache License 2.0)
                    https://github.com/RS2002/CSI-BERT2

Licensed under the Apache License, Version 2.0:
https://www.apache.org/licenses/LICENSE-2.0

Changes made by the FanSense team:
- kept only the backbone and the sequence-classification head; removed the
  token classifier and the Hugging Face mixin wrapper;
- the model takes a plain (batch, 100, 52) tensor: timestamps are generated
  inside (evenly spaced packets) and each window is normalised per subcarrier
  over time, as in the authors' pretraining code;
- added `load_pretrained()` to load the authors' published weights, a dropout
  layer in the head, an option to freeze the backbone, and optional
  training-time augmentation (off by default).
"""

from pathlib import Path

import torch
import torch.nn as nn
import torch.nn.functional as F
from transformers import BertConfig, BertModel


PRETRAINED_REPO = "RS2002/CSI-BERT2"


class CSIBERTBackbone(nn.Module):
    """CSI-BERT2 encoder. (batch, len, carriers) + timestamps -> (batch, len, hidden)."""

    def __init__(self, bertconfig: BertConfig, input_dim: int):
        super().__init__()
        self.bertconfig = bertconfig
        self.bert = BertModel(bertconfig)
        self.hidden_dim = bertconfig.hidden_size
        self.input_dim = input_dim
        self.len = bertconfig.max_position_embeddings

        # Norm1-3 are unused in the forward pass but exist in the published weights
        self.Norm1 = nn.LayerNorm(self.input_dim)
        self.Norm2 = nn.LayerNorm(self.hidden_dim)
        self.Norm3 = nn.LayerNorm(self.hidden_dim)

        self.csi_emb = nn.Sequential(
            nn.Linear(input_dim, input_dim), nn.ReLU(),
            nn.Linear(input_dim, self.hidden_dim), nn.ReLU(),
            nn.Linear(self.hidden_dim, self.hidden_dim),
        )
        self.time_emb = nn.Sequential(
            nn.Linear(input_dim, input_dim), nn.ReLU(),
            nn.Linear(input_dim, self.hidden_dim), nn.ReLU(),
            nn.Linear(self.hidden_dim, self.hidden_dim),
        )
        self.fusion_emb = nn.Sequential(
            nn.Linear(self.hidden_dim * 2, self.hidden_dim * 2), nn.ReLU(),
            nn.Linear(self.hidden_dim * 2, self.hidden_dim), nn.ReLU(),
            nn.Linear(self.hidden_dim, self.hidden_dim),
        )
        # Adaptive re-weighting layer over time steps
        self.arl = nn.Sequential(
            nn.Linear(self.len, self.len // 2), nn.ReLU(),
            nn.Linear(self.len // 2, self.len // 4), nn.ReLU(),
            nn.Linear(self.len // 4, 1),
        )

    def forward(self, x, timestamp, attention_mask=None):
        x = x.to(torch.float32)
        x = self.attention(x)
        x = self.csi_emb(x)
        x = x + self.time_embedding(timestamp)
        y = self.bert(inputs_embeds=x, attention_mask=attention_mask, output_hidden_states=False)
        return y.last_hidden_state

    def time_embedding(self, timestamp, t=1):
        device = timestamp.device
        timestamp = (timestamp - timestamp[:, 0:1]) / (timestamp[:, -1:] - timestamp[:, 0:1]) * self.len
        timestamp = timestamp ** t
        d_model = self.input_dim
        dim = torch.arange(d_model, device=device)
        batch_size, length = timestamp.shape
        timestamp = timestamp.unsqueeze(2).repeat(1, 1, d_model)
        dim = dim.reshape([1, 1, -1]).repeat(batch_size, length, 1)
        sin_emb = torch.sin(timestamp / 10000 ** (dim // 2 * 2 / d_model))
        cos_emb = torch.cos(timestamp / 10000 ** (dim // 2 * 2 / d_model))
        mask = torch.zeros(d_model, device=device)
        mask[::2] = 1
        emb = sin_emb * mask + cos_emb * (1 - mask)
        return self.time_emb(emb)

    def attention(self, x):
        y = torch.transpose(x, -1, -2)
        y = y * self.arl(y)
        return torch.transpose(y, -1, -2)


class SelfAttention(nn.Module):
    """Structured self-attention pooling: r attention heads over the time steps."""

    def __init__(self, input_dim, da, r):
        super().__init__()
        self.ws1 = nn.Linear(input_dim, da, bias=False)
        self.ws2 = nn.Linear(da, r, bias=False)

    def forward(self, h):
        attn_mat = F.softmax(self.ws2(torch.tanh(self.ws1(h))), dim=1)
        return attn_mat.permute(0, 2, 1)


class CSIBERT2Classifier(nn.Module):
    """Pretrained CSI-BERT2 encoder + fall / not-fall head.

    Input : (batch, time_steps=100, subcarriers=52)  as the DataLoader yields it
    Output: (batch, num_classes) raw logits          (CrossEntropyLoss applies softmax)

    Call `load_pretrained()` after creating it to start from the authors' weights;
    without it the encoder starts from random weights (useful as an ablation).
    """

    def __init__(
        self,
        num_classes: int = 2,              # binary: 0 not fall, 1 fall
        max_len: int = 100,
        carrier_dim: int = 52,
        hs: int = 128,
        layers: int = 6,
        heads: int = 8,
        intermediate_size: int = 512,
        da: int = 128,
        r: int = 4,
        dropout: float = 0.3,
        freeze_backbone: bool = False,
        augment: bool = False,             # training only: time shift, noise, masked time steps
        **kwargs,
    ):
        super().__init__()
        self.max_len = max_len
        self.augment = augment
        config = BertConfig(max_position_embeddings=max_len, hidden_size=hs,
                            num_hidden_layers=layers, num_attention_heads=heads,
                            intermediate_size=intermediate_size)
        self.bert = CSIBERTBackbone(config, carrier_dim)
        self.attention = SelfAttention(hs, da, r)
        self.classifier = nn.Sequential(
            nn.Dropout(dropout),
            nn.Linear(hs * r, hs * r // 2),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(hs * r // 2, num_classes),
        )
        if freeze_backbone:
            self.freeze_backbone()

    def freeze_backbone(self, freeze: bool = True):
        for p in self.bert.parameters():
            p.requires_grad = not freeze

    def load_pretrained(self, source: str = PRETRAINED_REPO):
        """Load the authors' pretrained encoder weights.

        `source` is either a Hugging Face repo id (downloaded once, then cached)
        or a local path to their `model.safetensors`.
        """
        from safetensors.torch import load_file

        path = Path(source)
        if not path.exists():
            from huggingface_hub import hf_hub_download
            path = Path(hf_hub_download(repo_id=source, filename="model.safetensors"))
        state = load_file(str(path))
        # The published file stores the encoder under "model."; ours calls it "bert"
        state = {k[len("model."):]: v for k, v in state.items() if k.startswith("model.")}
        self.bert.load_state_dict(state, strict=True)
        print(f"Loaded pretrained CSI-BERT2 encoder ({len(state)} tensors) from {path}")
        return self

    def _augment(self, x: torch.Tensor) -> torch.Tensor:
        # x is already normalised: (batch, time, subcarriers). Training only.
        b, t, c = x.shape
        shift = int(torch.randint(-10, 11, (1,)).item())              # time shift up to +/-10 steps
        x = torch.roll(x, shifts=shift, dims=1)
        x = x + 0.1 * torch.randn_like(x)                              # small additive noise
        # Replace ~10% of time steps with random values, like the authors' masked pretraining
        mask = torch.rand(b, t, 1, device=x.device) < 0.10
        return torch.where(mask, torch.randn_like(x), x)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # Per-window, per-subcarrier normalisation over time (as in the authors' pretraining)
        x = (x - x.mean(dim=1, keepdim=True)) / (x.std(dim=1, keepdim=True, unbiased=False) + 1e-8)
        if self.augment and self.training:
            x = self._augment(x)
        b, t, _ = x.shape
        # Evenly spaced packet times; the encoder rescales them to 0..max_len itself
        timestamp = torch.arange(t, device=x.device, dtype=torch.float32).unsqueeze(0).expand(b, t)
        h = self.bert(x, timestamp)                       # (batch, time, hidden)
        attn = self.attention(h)                          # (batch, r, time)
        pooled = torch.bmm(attn, h).reshape(b, -1)        # (batch, r * hidden)
        return self.classifier(pooled)


CSIBERT2 = CSIBERT2Classifier


if __name__ == "__main__":
    # Shape check:  python -m src.models.csi_bert2
    model = CSIBERT2Classifier()
    out = model(torch.randn(8, 100, 52))
    print("output:", tuple(out.shape))                      # (8, 2)
    print("params:", sum(p.numel() for p in model.parameters()))
