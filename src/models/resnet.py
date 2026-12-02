import torch
import torch.nn as nn


class BasicBlock(nn.Module):
    """Two 3x3 convolutions with a shortcut connection (He et al., 2016)."""

    expansion = 1

    def __init__(self, in_ch: int, out_ch: int, stride: int = 1):
        super().__init__()
        self.conv1 = nn.Conv2d(in_ch, out_ch, 3, stride=stride, padding=1, bias=False)
        self.bn1 = nn.BatchNorm2d(out_ch)
        self.conv2 = nn.Conv2d(out_ch, out_ch, 3, stride=1, padding=1, bias=False)
        self.bn2 = nn.BatchNorm2d(out_ch)
        self.relu = nn.ReLU(inplace=True)

        self.shortcut = nn.Identity()
        if stride != 1 or in_ch != out_ch:
            # 1x1 conv so the shortcut matches the new shape
            self.shortcut = nn.Sequential(
                nn.Conv2d(in_ch, out_ch, 1, stride=stride, bias=False),
                nn.BatchNorm2d(out_ch),
            )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        out = self.relu(self.bn1(self.conv1(x)))
        out = self.bn2(self.conv2(out))
        return self.relu(out + self.shortcut(x))


class WiFiResNet18(nn.Module):
    """ResNet-18 for Wi-Fi CSI fall detection (our own implementation).

    Input : (batch, time_steps=100, subcarriers=52)  as the DataLoader yields it
    Output: (batch, num_classes) raw logits          (CrossEntropyLoss applies softmax)

    Each window is treated as a 1-channel image (time x subcarriers), the same
    way the WiFall authors use ResNet-18 in KNN-MMD (Zhao et al., IEEE TMC 2025):
    per-window normalisation over time, a BatchNorm on the input, a 1-channel
    7x7 stem, then the standard ResNet-18 stages [2, 2, 2, 2] with 64/128/256/512
    channels. Unlike theirs, ours is written from scratch and trained from
    scratch (no ImageNet weights).

    Architecture only: no training loop, no paths, no Colab/Drive code.
    """

    def __init__(
        self,
        num_classes: int = 2,              # binary: 0 not fall, 1 fall
        dropout: float = 0.3,
        widths: tuple = (64, 128, 256, 512),
        blocks: tuple = (2, 2, 2, 2),      # ResNet-18 layout
        input_norm: bool = True,           # per-window normalisation over time (as in KNN-MMD)
        augment: bool = False,             # random scale / noise / time shift, training only
        **kwargs,
    ):
        super().__init__()
        self.input_norm = input_norm
        self.augment = augment

        self.input_bn = nn.BatchNorm2d(1)
        self.stem = nn.Sequential(
            nn.Conv2d(1, widths[0], kernel_size=7, stride=2, padding=3, bias=False),
            nn.BatchNorm2d(widths[0]),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=3, stride=2, padding=1),
        )

        layers = []
        in_ch = widths[0]
        for i, (w, n) in enumerate(zip(widths, blocks)):
            stride = 1 if i == 0 else 2
            for j in range(n):
                layers.append(BasicBlock(in_ch, w, stride if j == 0 else 1))
                in_ch = w
        self.layers = nn.Sequential(*layers)
        self.pool = nn.AdaptiveAvgPool2d(1)

        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Dropout(dropout),
            nn.Linear(in_ch, num_classes),
        )

        self._init_weights()

    def _init_weights(self):
        for m in self.modules():
            if isinstance(m, nn.Conv2d):
                nn.init.kaiming_normal_(m.weight, mode="fan_out", nonlinearity="relu")
            elif isinstance(m, nn.BatchNorm2d):
                nn.init.ones_(m.weight)
                nn.init.zeros_(m.bias)
        # Zero the last BN in each block so every block starts as an identity
        for m in self.modules():
            if isinstance(m, BasicBlock):
                nn.init.zeros_(m.bn2.weight)
        final = self.classifier[-1]
        nn.init.xavier_uniform_(final.weight)
        nn.init.zeros_(final.bias)

    def _augment(self, x: torch.Tensor) -> torch.Tensor:
        # Same augmentation as the CNN: x is (batch, time, subcarriers), training only
        b, t, c = x.shape
        scale = 1.0 + 0.1 * torch.randn(b, 1, c, device=x.device)
        x = x * scale + 0.05 * torch.randn_like(x)
        shift = int(torch.randint(-10, 11, (1,)).item())
        return torch.roll(x, shifts=shift, dims=1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        if self.augment and self.training:
            x = self._augment(x)
        if self.input_norm:
            x = (x - x.mean(dim=1, keepdim=True)) / (x.std(dim=1, keepdim=True) + 1e-5)
        x = x.unsqueeze(1)                 # (batch, 1, time, subcarriers): a 1-channel image
        x = self.input_bn(x)
        x = self.stem(x)
        x = self.layers(x)
        return self.classifier(self.pool(x))


ResNet18 = WiFiResNet18


if __name__ == "__main__":
    # Shape check:  python -m src.models.resnet
    model = WiFiResNet18()
    out = model(torch.randn(32, 100, 52))
    print("output:", tuple(out.shape))                      # (32, 2)
    print("params:", sum(p.numel() for p in model.parameters()))
