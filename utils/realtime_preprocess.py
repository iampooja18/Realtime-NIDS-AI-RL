"""
Realtime feature preprocessing
FIXED VERSION (27-feature aligned)
"""

import joblib
import pandas as pd
import numpy as np

from config import FEATURE_COLUMNS, SCALER_PATH


class RealtimePreprocessor:

    def __init__(self):
        self.scaler = joblib.load(SCALER_PATH)

    def transform(self, feature_dict):

        # build row in correct order
        row = {col: feature_dict.get(col, 0.0) for col in FEATURE_COLUMNS}

        df = pd.DataFrame([row], columns=FEATURE_COLUMNS)

        print("[DEBUG] Preprocessor input features:", df.shape[1])

        scaled = self.scaler.transform(df)

        scaled = np.array(scaled, dtype=np.float32)

        print("[DEBUG] Scaled output:", scaled.shape[1])

        return scaled