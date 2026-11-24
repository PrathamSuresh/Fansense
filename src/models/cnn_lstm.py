import torch
import torch.nn as nn


class WiFiCNNLSTM(nn.Module):
    """Hybrid 1D-CNN spatial feature extractor followed by a Bidirectional LSTM."""

    def __init__(
        self,
        in_channels: int = 52,
        hidden_size: int = 128,
        num_layers: int = 2,
        num_classes: int = 5,
        dropout: float = 0.3,
    ):
        super().__init__()
        self.conv = nn.Sequential(
            nn.Conv1d(in_channels, 64, kernel_size=5, padding=2),
            nn.BatchNorm1d(64),
            nn.ReLU(),
            nn.MaxPool1d(kernel_size=2),

            nn.Conv1d(64, 128, kernel_size=3, padding=1),
            nn.BatchNorm1d(128),
            nn.ReLU(),
            nn.MaxPool1d(kernel_size=2),
        )
        self.lstm = nn.LSTM(
            input_size=128,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            bidirectional=True,
            dropout=dropout if num_layers > 1 else 0.0,
        )
        pooled_dim = hidden_size * 4
        self.classifier = nn.Sequential(
            nn.LayerNorm(pooled_dim),
            nn.Dropout(dropout),
            nn.Linear(pooled_dim, 128),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(128, num_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # Input shape: (batch, time_steps, features) -> (batch, features, time_steps)
        x = x.permute(0, 2, 1)
        x = self.conv(x)
        # Back to (batch, reduced_time_steps, 128) for LSTM
        x = x.permute(0, 2, 1)
        lstm_out, _ = self.lstm(x)
        mean_pool = torch.mean(lstm_out, dim=1)
        max_pool, _ = torch.max(lstm_out, dim=1)
        pooled = torch.cat([mean_pool, max_pool], dim=1)
        return self.classifier(pooled)