import os
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler, LabelEncoder
import joblib
from rich.console import Console

from config import DATA_DIR, FEATURE_COLUMNS, SCALER_PATH, LABEL_ENCODER_PATH

console = Console()

LABEL_COL = "label"

LABEL_MAP = {
    "benign": "BENIGN",
    "ddos": "DDoS",
    "dos hulk": "DoS Hulk",
    "dos goldeneye": "DoS GoldenEye",
    "portscan": "PortScan",
    "ftp-patator": "FTP-Patator",
    "ssh-patator": "SSH-Patator",
    "dos slowloris": "DoS Slowloris",
    "dos slowhttptest": "DoS Slowhttptest",
    "bot": "Bot",
}


def normalize_columns(df):
    df.columns = [col.strip().lower() for col in df.columns]
    return df


def clean_chunk(df):
    df = df.replace([np.inf, -np.inf], np.nan)
    df = df.fillna(0)
    return df


def process():
    merged_csv = os.path.join(DATA_DIR, "merged.csv")
    output_file = os.path.join(DATA_DIR, "processed.csv")

    console.print(f"[cyan]Processing dataset → {merged_csv}[/cyan]")

    label_encoder = LabelEncoder()
    scaler = StandardScaler()

    first_chunk = True
    first_write = True
    chunk_size = 10000

    # remove old file
    if os.path.exists(output_file):
        os.remove(output_file)

    for chunk in pd.read_csv(
        merged_csv,
        chunksize=chunk_size,
        low_memory=False,
        on_bad_lines="skip"
    ):

        # ======================
        # Normalize columns
        # ======================
        chunk = normalize_columns(chunk)

        # ======================
        # Label handling
        # ======================
        if LABEL_COL in chunk.columns:
            chunk[LABEL_COL] = (
                chunk[LABEL_COL]
                .astype(str)
                .str.strip()
                .str.lower()
                .map(lambda x: LABEL_MAP.get(x, x))
            )
        else:
            chunk[LABEL_COL] = "BENIGN"

        # ======================
        # ENSURE ALL FEATURES EXIST
        # (SAFE ALIGNMENT FIX)
        # ======================
        for col in FEATURE_COLUMNS:
            if col not in chunk.columns:
                chunk[col] = 0.0

        # keep strict order
        chunk = chunk[FEATURE_COLUMNS + [LABEL_COL]]

        # ======================
        # Convert numeric safely
        # ======================
        chunk[FEATURE_COLUMNS] = chunk[FEATURE_COLUMNS].apply(
            pd.to_numeric, errors="coerce"
        )

        chunk = clean_chunk(chunk)

        if len(chunk) == 0:
            continue

        # ======================
        # LABEL ENCODING
        # ======================
        if first_chunk:
            chunk["label_enc"] = label_encoder.fit_transform(chunk[LABEL_COL])
            first_chunk = False
        else:
            chunk["label_enc"] = label_encoder.transform(chunk[LABEL_COL])

        # ======================
        # SCALING (IMPORTANT FIX)
        # ======================
        scaler.partial_fit(chunk[FEATURE_COLUMNS])
        chunk[FEATURE_COLUMNS] = scaler.transform(chunk[FEATURE_COLUMNS])

        # ======================
        # SAVE OUTPUT
        # ======================
        if first_write:
            chunk.to_csv(output_file, index=False)
            first_write = False
        else:
            chunk.to_csv(output_file, mode="a", index=False, header=False)

        console.print(f"[green]Processed chunk → {len(chunk)} rows[/green]")

    # ======================
    # SAVE MODELS
    # ======================
    joblib.dump(label_encoder, LABEL_ENCODER_PATH)
    joblib.dump(scaler, SCALER_PATH)

    console.print("[bold green]DONE → preprocessing completed ✔[/bold green]")


if __name__ == "__main__":
    process()