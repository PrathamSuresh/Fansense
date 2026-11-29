import torch
import torch.nn as nn


class WiFiCNN(nn.Module):
    """1D CNN for extracting temporal features across Wi-Fi CSI subcarriers.

    Input : (batch, time_steps=100, subcarriers=52)  as the DataLoader yields it
    Output: (batch, num_classes) raw logits          (CrossEntropyLoss applies softmax)

    The 52 subcarriers are treated as input channels and convolved along time.
    Architecture only: no training loop, no paths, no Colab/Drive code.
    """

    def __init__(
        self,
        in_channels: int = 52,
        num_classes: int = 2,             # binary: 0 not fall, 1 fall
        dropout: float = 0.3,
        channels: tuple = (64, 128, 256),
        kernel_sizes: tuple = (5, 3, 3),
        hidden_dim: int = 128,
        input_norm: bool = False,     # per-window normalisation (helps on unseen people)
        use_diff: bool = False,       # add frame-to-frame differences (motion) as extra channels
        augment: bool = False,        # random scale / noise / time shift, training only
        **kwargs,
    ):
        super().__init__()
        self.input_norm = input_norm
        self.use_diff = use_diff
        self.augment = augment
        assert len(channels) == len(kernel_sizes), "one kernel size per conv block"

        layers = []
        in_ch = in_channels * 2 if use_diff else in_channels
        for i, (out_ch, k) in enumerate(zip(channels, kernel_sizes)):
            layers += [
                # bias=False: BatchNorm right after has its own bias, so a conv bias is redundant
                nn.Conv1d(in_ch, out_ch, kernel_size=k, padding=k // 2, bias=False),
                nn.BatchNorm1d(out_ch),
                nn.ReLU(inplace=True),
            ]
            if i < len(channels) - 1:          # pool after every block except the last
                layers.append(nn.MaxPool1d(kernel_size=2))
            in_ch = out_ch
        layers.append(nn.AdaptiveAvgPool1d(1))
        self.features = nn.Sequential(*layers)

        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Dropout(dropout),
            nn.Linear(in_ch, hidden_dim),
            nn.ReLU(inplace=True),
            nn.Dropout(dropout),
            nn.Linear(hidden_dim, num_classes),
        )

        self._init_weights()

    def _init_weights(self):
        for m in self.modules():
            if isinstance(m, nn.Conv1d):
                # He/Kaiming init: keeps activation variance stable through ReLU layers
                nn.init.kaiming_normal_(m.weight, mode="fan_out", nonlinearity="relu")
                if m.bias is not None:
                    nn.init.zeros_(m.bias)
            elif isinstance(m, nn.BatchNorm1d):
                nn.init.ones_(m.weight)
                nn.init.zeros_(m.bias)
            elif isinstance(m, nn.Linear):
                # Linear -> ReLU gets Kaiming; the final layer is re-initialised below
                nn.init.kaiming_uniform_(m.weight, nonlinearity="relu")
                nn.init.zeros_(m.bias)

        # Final layer: Xavier with zero bias, so no class is favoured at the start
        final = self.classifier[-1]
        nn.init.xavier_uniform_(final.weight)
        nn.init.zeros_(final.bias)

    def _augment(self, x: torch.Tensor) -> torch.Tensor:
        # x: (batch, time, subcarriers). Only called in training mode.
        b, t, c = x.shape
        scale = 1.0 + 0.1 * torch.randn(b, 1, c, device=x.device)   # per-subcarrier gain change
        x = x * scale + 0.05 * torch.randn_like(x)                   # small additive noise
        shift = int(torch.randint(-10, 11, (1,)).item())             # time shift up to +/-10 steps
        return torch.roll(x, shifts=shift, dims=1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        if self.augment and self.training:
            x = self._augment(x)
        if self.use_diff:
            # motion channels: change between consecutive time steps (static offsets cancel out)
            dx = torch.diff(x, dim=1, prepend=x[:, :1, :])
            x = torch.cat([x, dx], dim=2)
        if self.input_norm:
            # normalise each window per subcarrier over time: removes person/position offsets
            x = (x - x.mean(dim=1, keepdim=True)) / (x.std(dim=1, keepdim=True) + 1e-5)
        # (batch, time_steps, features) -> (batch, features, time_steps) for Conv1d
        x = x.permute(0, 2, 1)
        x = self.features(x)
        return self.classifier(x)


# Alias so code following the team handbook (CNNModel) also works
CNNModel = WiFiCNN


if __name__ == "__main__":
    # Shape check:  python -m src.models.cnn
    model = WiFiCNN()
    out = model(torch.randn(32, 100, 52))
    print("output:", tuple(out.shape))                      # (32, 2)
    print("params:", sum(p.numel() for p in model.parameters()))