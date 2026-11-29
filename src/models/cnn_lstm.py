import torch
import torch.nn as nn


class CNNLSTM(nn.Module):
    """CNN-LSTM for Wi-Fi CSI activity / fall detection.

    Input : (batch, time_steps=100, subcarriers=52)  as the DataLoader yields it
    Output: (batch, num_classes) raw logits          (CrossEntropyLoss applies softmax)

    1. Conv1d blocks pick up short local motion patterns along time
       (52 subcarriers treated as input channels) and shorten the sequence.
    2. A (bi)LSTM reads that shorter feature sequence to model how the
       movement unfolds over the whole window.
    3. Mean-pool the LSTM outputs over time -> dropout -> linear classifier.

    Architecture only: no training loop, no paths, no Colab/Drive code.
    """

    def __init__(
        self,
        in_channels: int = 52,
        num_classes: int = 2,             # binary: 0 not fall, 1 fall
        dropout: float = 0.3,
        conv_channels: tuple = (64, 128),
        kernel_sizes: tuple = (5, 3),
        lstm_hidden: int = 64,
        lstm_layers: int = 1,
        bidirectional: bool = True,
        use_diff: bool = False,       # add frame-to-frame differences (motion) as extra channels
        augment: bool = False,        # random scale / noise / time shift, training only
        **kwargs,
    ):
        super().__init__()
        assert len(conv_channels) == len(kernel_sizes), "one kernel size per conv block"
        self.use_diff = use_diff
        self.augment = augment

        # ---- CNN front-end: (B, C, T) -> (B, C', T/2^n) ----
        layers = []
        in_ch = in_channels * 2 if use_diff else in_channels
        for out_ch, k in zip(conv_channels, kernel_sizes):
            layers += [
                nn.Conv1d(in_ch, out_ch, kernel_size=k, padding=k // 2, bias=False),
                nn.BatchNorm1d(out_ch),
                nn.ReLU(inplace=True),
                nn.MaxPool1d(kernel_size=2),   # 100 -> 50 -> 25 time steps
            ]
            in_ch = out_ch
        self.cnn = nn.Sequential(*layers)

        # ---- LSTM over the CNN feature sequence ----
        self.lstm = nn.LSTM(
            input_size=in_ch,
            hidden_size=lstm_hidden,
            num_layers=lstm_layers,
            batch_first=True,
            bidirectional=bidirectional,
            dropout=dropout if lstm_layers > 1 else 0.0,
        )
        lstm_out = lstm_hidden * (2 if bidirectional else 1)

        # ---- Classifier ----
        self.classifier = nn.Sequential(
            nn.Dropout(dropout),
            nn.Linear(lstm_out, num_classes),
        )

        self._init_weights()

    def _init_weights(self):
        for m in self.modules():
            if isinstance(m, nn.Conv1d):
                # He / Kaiming init for conv layers followed by ReLU
                nn.init.kaiming_normal_(m.weight, mode="fan_out", nonlinearity="relu")
                if m.bias is not None:
                    nn.init.zeros_(m.bias)
            elif isinstance(m, nn.BatchNorm1d):
                nn.init.ones_(m.weight)
                nn.init.zeros_(m.bias)
            elif isinstance(m, nn.LSTM):
                for name, param in m.named_parameters():
                    if "weight_ih" in name:
                        nn.init.xavier_uniform_(param)      # input -> hidden
                    elif "weight_hh" in name:
                        nn.init.orthogonal_(param)          # hidden -> hidden: stable gradients over time
                    elif "bias" in name:
                        nn.init.zeros_(param)
                        # forget-gate bias = 1 so the LSTM remembers by default early in training
                        h = param.shape[0] // 4
                        param.data[h:2 * h].fill_(1.0)
            elif isinstance(m, nn.Linear):
                # final layer: Xavier with zero bias, so no class is favoured at the start
                nn.init.xavier_uniform_(m.weight)
                nn.init.zeros_(m.bias)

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

        x = x.permute(0, 2, 1)          # (B, T, C) -> (B, C, T) for Conv1d
        x = self.cnn(x)                 # (B, C', T')
        x = x.permute(0, 2, 1)          # (B, T', C') for the LSTM
        out, _ = self.lstm(x)           # (B, T', hidden * directions)
        out = out.mean(dim=1)           # average over time
        return self.classifier(out)     # (B, num_classes) logits


# Aliases so other code (handbook / benchmark) can import it under other names
CNNLSTMModel = CNNLSTM
WiFiCNNLSTM = CNNLSTM


if __name__ == "__main__":
    # Shape check:  python -m src.models.cnn_lstm
    model = CNNLSTM()
    out = model(torch.randn(32, 100, 52))
    print("output:", tuple(out.shape))                      # (32, 5)
    print("params:", sum(p.numel() for p in model.parameters()))