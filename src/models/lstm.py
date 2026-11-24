import torch
import torch.nn as nn


class WiFiLSTM(nn.Module):
    """Bidirectional LSTM with combined mean + max temporal pooling for CSI sequences."""

    def __init__(
        self,
        input_size: int = 52,
        hidden_size: int = 128,
        num_layers: int = 2,
        num_classes: int = 5,
        dropout: float = 0.3,
    ):
        super().__init__()
        self.lstm = nn.LSTM(
            input_size=input_size,
            hidden_size=hidden_size,
            num_layers=num_layers,
            batch_first=True,
            bidirectional=True,
            dropout=dropout if num_layers > 1 else 0.0,
        )
        # Bidirectional (hidden_size * 2) concatenated with both mean and max pooling (* 2)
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
        # Input shape: (batch, time_steps, features)
        lstm_out, _ = self.lstm(x)
        mean_pool = torch.mean(lstm_out, dim=1)
        max_pool, _ = torch.max(lstm_out, dim=1)
        pooled = torch.cat([mean_pool, max_pool], dim=1)
        return self.classifier(pooled)