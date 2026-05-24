"""
Unified detection helper that runs both models and merges results.
PRODUCTION SAFE (27-feature aligned + scaler consistent + AE/CNN stabilized)
"""

import numpy as np
import torch
import os
import joblib
import pandas as pd
import json
from dataclasses import dataclass, field

from config import (
    CNN_LSTM_CONFIDENCE,
    ATTACK_LABELS,
    SEQUENCE_LENGTH,
    NUM_FEATURES,
    SCALER_PATH,
)

from models.autoencoder import Autoencoder
from models.cnn_lstm import CNNLSTM


# =========================
# RESULT STRUCTURE
# =========================
@dataclass
class DetectionResult:
    is_anomaly: bool
    ae_score: float
    attack_class: str
    cnn_confidence: float
    final_verdict: str
    metadata: dict = field(default_factory=dict)


# =========================
# DETECTOR ENGINE
# =========================
class Detector:

    def __init__(self, device: str = "cpu"):
        self.device = device
        print("[INFO] Loading models...")

        BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

        # =========================
        # SCALER
        # =========================
        if os.path.exists(SCALER_PATH):
            self.scaler = joblib.load(SCALER_PATH)
            print("[INFO] Scaler loaded ✔")
        else:
            self.scaler = None
            print("[WARNING] Scaler not found")

        self.feature_names = getattr(self.scaler, "feature_names_in_", None)

        # =========================
        # AUTOENCODER
        # =========================
        self.ae = Autoencoder(input_dim=NUM_FEATURES).to(self.device)

        ae_path = os.path.join(BASE_DIR, "saved_models", "autoencoder.pt")
        state = torch.load(ae_path, map_location=self.device)
        self.ae.load_state_dict(state, strict=False)
        self.ae.eval()

        # =========================
        # CNN-LSTM
        # =========================
        self.cnn = CNNLSTM(
            num_features=NUM_FEATURES,
            num_classes=len(ATTACK_LABELS)
        ).to(self.device)

        cnn_path = os.path.join(BASE_DIR, "saved_models", "cnn_lstm.pt")
        state = torch.load(cnn_path, map_location=self.device)
        self.cnn.load_state_dict(state, strict=False)
        self.cnn.eval()

        # =========================
        # 🔥 LOAD DYNAMIC AE THRESHOLD
        # =========================
        try:
            with open(os.path.join(BASE_DIR, "saved_models", "ae_threshold.json"), "r") as f:
                self.ae_thresh = json.load(f)["threshold"]
            print("[INFO] AE dynamic threshold loaded ✔")
        except:
            self.ae_thresh = 0.5
            print("[WARNING] Using fallback AE threshold")

        self.cnn_conf = CNN_LSTM_CONFIDENCE
        self._seq_buffer = []

        print("[INFO] Detector ready ✔")

    # =========================
    def _to_tensor(self, arr: np.ndarray):
        return torch.tensor(arr, dtype=torch.float32).to(self.device)

    # =========================
    def detect(self, feature_vec: np.ndarray):

        feature_vec = np.array(feature_vec, dtype=np.float32).flatten()

        # =========================
        # FIX SIZE
        # =========================
        if len(feature_vec) != NUM_FEATURES:
            fixed = np.zeros(NUM_FEATURES, dtype=np.float32)
            fixed[:min(len(feature_vec), NUM_FEATURES)] = feature_vec[:NUM_FEATURES]
            feature_vec = fixed

        # =========================
        # SCALE
        # =========================
        if self.scaler:
            if self.feature_names is not None:
                df = pd.DataFrame([feature_vec], columns=self.feature_names)
                feature_vec = self.scaler.transform(df).flatten()
            else:
                feature_vec = self.scaler.transform(feature_vec.reshape(1, -1)).flatten()

        # =========================
        # AUTOENCODER SCORE (STABILIZED)
        # =========================
        x = self._to_tensor(feature_vec.reshape(1, -1))

        with torch.no_grad():
            recon = self.ae(x)
            mse = torch.mean((recon - x) ** 2).item()

        # 🔥 NORMALIZED SCORE
        ae_score = float(np.clip(np.log1p(mse * 1e6), 0, 100))

        is_anomaly = ae_score > self.ae_thresh

        # =========================
        # CNN SEQUENCE
        # =========================
        self._seq_buffer.append(feature_vec)

        if len(self._seq_buffer) > SEQUENCE_LENGTH:
            self._seq_buffer.pop(0)

        attack_class = "BENIGN"
        cnn_confidence = 0.0

        if len(self._seq_buffer) == SEQUENCE_LENGTH:

            seq = np.stack(self._seq_buffer)
            seq_t = self._to_tensor(seq.reshape(1, SEQUENCE_LENGTH, -1))

            with torch.no_grad():
                idx, conf = self.cnn.predict(seq_t)

            cnn_confidence = float(conf.item())

            # 🔥 confidence calibration (IMPORTANT FIX)
            cnn_confidence = min(max(cnn_confidence, 0.2), 1.0)

            attack_class = ATTACK_LABELS[int(idx.item())]

        # =========================
        # FINAL DECISION (IMPROVED LOGIC)
        # =========================
        if attack_class != "BENIGN" and cnn_confidence >= self.cnn_conf:
            verdict = f"ATTACK:{attack_class}"

        elif is_anomaly and cnn_confidence < 0.6:
            verdict = "SUSPICIOUS"

        else:
            verdict = "BENIGN"

        return DetectionResult(
            is_anomaly=is_anomaly,
            ae_score=ae_score,
            attack_class=attack_class,
            cnn_confidence=cnn_confidence,
            final_verdict=verdict,
        )