import pandas as pd
import torch
from torch.utils.data import DataLoader, TensorDataset
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
import joblib
import os

from config import FEATURE_COLUMNS, SCALER_PATH

DATA_PATH = "data/cicids2018/sampled.csv"


# =========================
# AUTOENCODER + CNN-LSTM DATASET (FIXED)
# =========================
def load_datasets(batch_size=256):

    print("📦 Loading dataset for Autoencoder + FL...")

    df = pd.read_csv(DATA_PATH)

    # =========================
    # FORCE FEATURE ALIGNMENT
    # =========================
    for col in FEATURE_COLUMNS:
        if col not in df.columns:
            df[col] = 0.0

    X = df[FEATURE_COLUMNS].copy()

    # remove label if exists (AE training is unsupervised)
    if "label" in df.columns:
        df = df.copy()

    # =========================
    # SCALER HANDLING (GLOBAL CONSISTENCY)
    # =========================
    if os.path.exists(SCALER_PATH):
        scaler = joblib.load(SCALER_PATH)
        print("✔ Loaded existing scaler")
    else:
        scaler = StandardScaler()
        scaler.fit(X)
        joblib.dump(scaler, SCALER_PATH)
        print("⚠ New scaler created")

    X_scaled = scaler.transform(X)

    # =========================
    # SPLIT DATA
    # =========================
    X_train, X_val = train_test_split(
        X_scaled,
        test_size=0.2,
        random_state=42
    )

    X_train = torch.tensor(X_train, dtype=torch.float32)
    X_val = torch.tensor(X_val, dtype=torch.float32)

    # =========================
    # AUTOENCODER LOADERS (X = X)
    # =========================
    train_loader = DataLoader(
        TensorDataset(X_train, X_train),
        batch_size=batch_size,
        shuffle=True
    )

    val_loader = DataLoader(
        TensorDataset(X_val, X_val),
        batch_size=batch_size
    )

    # 🔥 FIXED RETURN FORMAT (IMPORTANT)
    return train_loader, val_loader, scaler


# =========================
# CNN-LSTM DATASET
# =========================
def get_dataloaders(batch_size=256):

    print("📦 Loading dataset for CNN-LSTM...")

    df = pd.read_csv(DATA_PATH)

    if "label" not in df.columns:
        raise ValueError("❌ Label column missing")

    # =========================
    # FORCE FEATURE ALIGNMENT
    # =========================
    for col in FEATURE_COLUMNS:
        if col not in df.columns:
            df[col] = 0.0

    X = df[FEATURE_COLUMNS].copy()
    y = df["label"].astype("category").cat.codes

    # =========================
    # SCALER (SHARED WITH AE)
    # =========================
    if os.path.exists(SCALER_PATH):
        scaler = joblib.load(SCALER_PATH)
    else:
        scaler = StandardScaler()
        scaler.fit(X)
        joblib.dump(scaler, SCALER_PATH)

    X_scaled = scaler.transform(X)

    # =========================
    # TRAIN / VAL SPLIT
    # =========================
    X_train, X_val, y_train, y_val = train_test_split(
        X_scaled, y,
        test_size=0.2,
        random_state=42
    )

    X_train = torch.tensor(X_train, dtype=torch.float32)
    X_val = torch.tensor(X_val, dtype=torch.float32)

    y_train = torch.tensor(y_train.values, dtype=torch.long)
    y_val = torch.tensor(y_val.values, dtype=torch.long)

    train_loader = DataLoader(
        TensorDataset(X_train, y_train),
        batch_size=batch_size,
        shuffle=True
    )

    val_loader = DataLoader(
        TensorDataset(X_val, y_val),
        batch_size=batch_size
    )

    return train_loader, val_loader, scaler