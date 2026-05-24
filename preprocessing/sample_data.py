"""
Balanced sampling (Memory Safe)
"""

import os
import pandas as pd
from sklearn.utils import resample
from rich.console import Console
from config import DATA_DIR

console = Console()

TARGET_PER_CLASS = 50000


def sample():
    input_file = os.path.join(DATA_DIR, "processed.parquet")
    output_file = os.path.join(DATA_DIR, "sampled.parquet")

    console.print("[cyan]Loading processed data...[/cyan]")

    df = pd.read_parquet(input_file)

    console.print(f"[cyan]Original shape: {df.shape}[/cyan]")
    console.print(df["label"].value_counts().to_string())

    parts = []

    for label, group in df.groupby("label"):
        if len(group) >= TARGET_PER_CLASS:
            sampled = group.sample(TARGET_PER_CLASS, random_state=42)
        else:
            sampled = resample(group, replace=True, n_samples=TARGET_PER_CLASS, random_state=42)

        parts.append(sampled)

    balanced = pd.concat(parts).sample(frac=1, random_state=42).reset_index(drop=True)

    balanced.to_parquet(output_file, index=False)

    console.print(f"[green]Balanced shape: {balanced.shape}[/green]")
    console.print(f"[bold green]Saved → {output_file}[/bold green]")


if __name__ == "__main__":
    sample()