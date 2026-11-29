import torch
import torch.nn as nn


class WiFiLSTM(nn.Module):
    """
    Cross-Subject Regularized Bidirectional LSTM for Wi-Fi CSI.
    Uses dual-domain (temporal + spatial subcarrier) normalization and
    on-the-fly CSI augmentation to generalize across unseen participants.
    """

    def __init__(
        self,
        input_size: int = 52,
        hidden_size: int = 96,
        num_layers: int = 2,
        num_classes: int = 2,             # binary: 0 not fall, 1 fall
        dropout: float = 0.35,
    ):
        super().__init__()
        self.hidden_size = hidden_size

        # Concatenates temporal-normalized (52) + spatial-normalized (52) = 104 features
        self.input_proj = nn.Sequential(
            nn.Linear(input_size * 2, 64),
            nn.LayerNorm(64),
            nn.GELU(),
            nn.Dropout(dropout),
        )

        self.lstm = nn.LSTM(
            input_size=64,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            bidirectional=True,
            dropout=dropout if num_layers > 1 else 0.0,
        )

        bi_dim = hidden_size * 2  # 192

        self.attn = nn.Sequential(
            nn.Linear(bi_dim, 48),
            nn.Tanh(),
            nn.Linear(48, 1),
        )

        pooled_dim = bi_dim * 3  # 576 (Attention + Mean + Max)
        self.classifier = nn.Sequential(
            nn.LayerNorm(pooled_dim),
            nn.Dropout(dropout),
            nn.Linear(pooled_dim, 96),
            nn.GELU(),
            nn.Dropout(dropout),
            nn.Linear(96, num_classes),
        )

        self.apply(self._init_weights)

    @staticmethod
    def _init_weights(module: nn.Module) -> None:
        if isinstance(module, nn.Linear):
            nn.init.kaiming_normal_(module.weight, mode="fan_in", nonlinearity="relu")
            if module.bias is not None:
                nn.init.zeros_(module.bias)
        elif isinstance(module, nn.LSTM):
            for name, param in module.named_parameters():
                if "weight_ih" in name:
                    nn.init.xavier_uniform_(param.data)
                elif "weight_hh" in name:
                    nn.init.orthogonal_(param.data)
                elif "bias" in name:
                    nn.init.zeros_(param.data)
                    n = param.size(0)
                    param.data[n // 4 : n // 2].fill_(1.0)

    def _augment_csi(self, x: torch.Tensor) -> torch.Tensor:
        B, T, F = x.shape
        # 1. Random time shift (-8 to +8 frames) so fall timing isn't memorized
        shift = torch.randint(-8, 9, (1,)).item()
        x = torch.roll(x, shifts=shift, dims=1)

        # 2. Random per-subcarrier gain & offset (simulates different body sizes/positions)
        scale = 1.0 + 0.15 * torch.randn(B, 1, F, device=x.device)
        offset = 0.15 * torch.randn(B, 1, F, device=x.device)
        x = x * scale + offset

        # 3. Random subcarrier dropout (10% channels masked)
        sub_mask = (torch.rand(B, 1, F, device=x.device) > 0.10).float()
        x = x * sub_mask

        # 4. Light sensor jitter
        x = x + 0.05 * torch.randn_like(x)
        return x

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        if self.training:
            x = self._augment_csi(x)

        # Dual-domain normalization removes unseen-subject offset & gain shift:
        # 1) Temporal instance norm per subcarrier (isolates motion waveform)
        x_temp = (x - x.mean(dim=1, keepdim=True)) / (x.std(dim=1, keepdim=True) + 1e-5)
        # 2) Spatial norm across 52 subcarriers per frame (isolates posture multipath profile)
        x_spat = (x - x.mean(dim=2, keepdim=True)) / (x.std(dim=2, keepdim=True) + 1e-5)

        feat = torch.cat([x_temp, x_spat], dim=-1)  # (B, 100, 104)
        feat = self.input_proj(feat)
        lstm_out, _ = self.lstm(feat)  # (B, 100, 192)

        attn_weights = torch.softmax(self.attn(lstm_out), dim=1)
        attn_pool = torch.sum(lstm_out * attn_weights, dim=1)
        mean_pool = torch.mean(lstm_out, dim=1)
        max_pool, _ = torch.max(lstm_out, dim=1)

        pooled = torch.cat([attn_pool, mean_pool, max_pool], dim=1)
        return self.classifier(pooled)