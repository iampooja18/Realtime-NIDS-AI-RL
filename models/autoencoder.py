"""
Autoencoder model for unsupervised anomaly detection.
Reconstruction error above threshold → anomaly.
"""

import torch
import torch.nn as nn


class Encoder(nn.Module):
    def __init__(self, input_dim: int, latent_dim: int):
        super().__init__()

        self.net = nn.Sequential(
            nn.Linear(input_dim, 64),   # 🔥 dynamic (no hardcoding)
            nn.BatchNorm1d(64),
            nn.ReLU(),
            nn.Dropout(0.2),

            nn.Linear(64, 32),
            nn.BatchNorm1d(32),
            nn.ReLU(),

            nn.Linear(32, latent_dim),
        )

    def forward(self, x):
        return self.net(x)


class Decoder(nn.Module):
    def __init__(self, latent_dim: int, output_dim: int):
        super().__init__()

        self.net = nn.Sequential(
            nn.Linear(latent_dim, 32),
            nn.BatchNorm1d(32),
            nn.ReLU(),

            nn.Linear(32, 64),
            nn.BatchNorm1d(64),
            nn.ReLU(),
            nn.Dropout(0.2),

            nn.Linear(64, output_dim),  # 🔥 dynamic output
        )

    def forward(self, x):
        return self.net(x)


class Autoencoder(nn.Module):
    def __init__(self, input_dim: int, latent_dim: int = 16):
        super().__init__()

        self.input_dim = input_dim  # 🔥 store for debugging

        self.encoder = Encoder(input_dim, latent_dim)
        self.decoder = Decoder(latent_dim, input_dim)

    def forward(self, x):
        # 🔥 Safety check (THIS will catch your exact error early)
        if x.shape[1] != self.input_dim:
            raise ValueError(
                f"Input feature mismatch: got {x.shape[1]}, expected {self.input_dim}"
            )

        z = self.encoder(x)
        return self.decoder(z)

    def reconstruction_error(self, x: torch.Tensor) -> torch.Tensor:
        """Per-sample mean-squared reconstruction error."""
        with torch.no_grad():
            x_hat = self.forward(x)
            return torch.mean((x - x_hat) ** 2, dim=1)

    def is_anomaly(self, x: torch.Tensor, threshold: float) -> torch.Tensor:
        """Returns boolean tensor: True where error > threshold."""
        return self.reconstruction_error(x) > threshold