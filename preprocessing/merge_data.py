import pandas as pd
import os

DATA_DIR = "data/cicids2018"
OUTPUT_FILE = "data/cicids2018/merged.csv"

def merge_csvs():
    files = sorted([
        os.path.join(DATA_DIR, f)
        for f in os.listdir(DATA_DIR)
        if f.endswith(".csv") and f != "merged.csv"
    ])

    print(f"Found {len(files)} CSV files")

    chunk_size = 50000
    first = True

    if os.path.exists(OUTPUT_FILE):
        os.remove(OUTPUT_FILE)

    for file in files:
        print(f"Processing {file} in chunks...")

        for chunk in pd.read_csv(
            file,
            chunksize=chunk_size,
            low_memory=False,
            on_bad_lines="skip"   # 🔥 FIX
        ):
            chunk.to_csv(
                OUTPUT_FILE,
                mode="a",
                index=False,
                header=first
            )
            first = False

    print("✅ Merging completed safely")


if __name__ == "__main__":
    merge_csvs()