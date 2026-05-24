"""
CNN-LSTM hybrid model (FIXED dynamic input feature handling)
"""

import torch
import torch.nn as nn


class CNNLSTM(nn.Module):
    def __init__(
        self,
        num_features: int,
        num_classes: int,
        cnn_channels: int = 64,
        lstm_hidden: int = 128,
        lstm_layers: int = 2,
        dropout: float = 0.3,
    ):
        super().__init__()

        # =========================
        # CNN BLOCK
        # =========================
        self.cnn = nn.Sequential(
            nn.Conv1d(num_features, cnn_channels, kernel_size=3, padding=1),
            nn.BatchNorm1d(cnn_channels),
            nn.ReLU(),

            nn.Conv1d(cnn_channels, cnn_channels * 2, kernel_size=3, padding=1),
            nn.BatchNorm1d(cnn_channels * 2),
            nn.ReLU(),

            nn.Dropout(dropout),
        )

        # =========================
        # LSTM BLOCK
        # =========================
        self.lstm = nn.LSTM(
            input_size=cnn_channels * 2,
            hidden_size=lstm_hidden,
            num_layers=lstm_layers,
            batch_first=True,
            bidirectional=True,
            dropout=dropout if lstm_layers > 1 else 0.0,
        )

        # =========================
        # ATTENTION
        # =========================
        self.attention = nn.Linear(lstm_hidden * 2, 1)

        # =========================
        # CLASSIFIER
        # =========================
        self.classifier = nn.Sequential(
            nn.Linear(lstm_hidden * 2, 64),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(64, num_classes),
        )

    # =========================
    # FORWARD PASS
    # =========================
    def forward(self, x):
        # x: (batch, seq_len, features)

        if x.dim() == 2:
            x = x.unsqueeze(1)

        # (B, T, F) → (B, F, T)
        x = x.permute(0, 2, 1)

        x = self.cnn(x)           # (B, C, T)

        # (B, C, T) → (B, T, C)
        x = x.permute(0, 2, 1)

        lstm_out, _ = self.lstm(x)

        # Attention
        attn_weights = torch.softmax(self.attention(lstm_out), dim=1)
        context = torch.sum(attn_weights * lstm_out, dim=1)

        return self.classifier(context)

    # =========================
    # PREDICT FUNCTION (FIXED)
    # =========================
    def predict(self, x):
        """
        x: (1, seq_len, features)
        returns: class index, confidence
        """

        self.eval()

        with torch.no_grad():
            logits = self.forward(x)

            probs = torch.softmax(logits, dim=1)

            conf, idx = torch.max(probs, dim=1)

        return idx, conf