"""
NIDS Main Entry Point (FIXED - 27 FEATURE SAFE)
"""

import sys
import click
from rich.console import Console
import os

from config import FEATURE_COLUMNS, NUM_FEATURES

console = Console()

BANNER = """
[bold cyan]
╔═══════════════════════════════════════════════════╗
║         NETWORK INTRUSION DETECTION SYSTEM        ║
║         Autoencoder + CNN-LSTM + RL Agent + FL    ║
╚═══════════════════════════════════════════════════╝
[/bold cyan]
"""


# =========================
# SYSTEM VALIDATION (IMPORTANT FIX)
# =========================
def validate_system():
    console.print("[INFO] Validating feature configuration...")

    if len(FEATURE_COLUMNS) != NUM_FEATURES:
        raise ValueError(
            f"Config mismatch: FEATURE_COLUMNS={len(FEATURE_COLUMNS)} vs NUM_FEATURES={NUM_FEATURES}"
        )

    console.print(f"[OK] Feature count = {NUM_FEATURES}")


@click.group()
def cli():
    console.print(BANNER)


# =========================
# TRAINING
# =========================
@cli.command()
@click.option("--skip-merge", is_flag=True)
@click.option("--skip-process", is_flag=True)
@click.option("--skip-sample", is_flag=True)
@click.option("--ae-only", is_flag=True)
@click.option("--cnn-only", is_flag=True)
def train(skip_merge, skip_process, skip_sample, ae_only, cnn_only):

    validate_system()

    if not skip_merge:
        console.print("[STEP 1] Merging CSVs...")
        from preprocessing.merge_data import merge_csvs
        merge_csvs()

    if not skip_process:
        console.print("[STEP 2] Processing features...")
        from preprocessing.process_files import process
        process()

    if not skip_sample:
        console.print("[STEP 3] Balancing dataset...")
        from preprocessing.sample_data import sample
        sample()

    if not cnn_only:
        console.print("[STEP 4] Training Autoencoder...")
        from training.train_autoencoder import train as train_ae
        train_ae()

    if not ae_only:
        console.print("[STEP 5] Training CNN-LSTM...")
        from training.train_cnn_lstm import train as train_cnn
        train_cnn()

    console.print("[SUCCESS] Training complete ✔")


# =========================
# REALTIME RUN
# =========================
@cli.command()
@click.option("--host", default="0.0.0.0")
@click.option("--port", default=8000)
@click.option("--iface", default=None)
@click.option("--reload", is_flag=True)
def run(host, port, iface, reload):

    validate_system()

    import uvicorn

    if iface:
        os.environ["NIDS_IFACE"] = iface

    console.print(f"[STARTING] API → http://{host}:{port}")

    uvicorn.run(
        "api.main:app",
        host=host,
        port=port,
        reload=reload,
        log_level="info"
    )


# =========================
# DASHBOARD
# =========================
@cli.command()
@click.option("--port", default=None)
def dashboard(port):

    from config import DASHBOARD_PORT
    p = port or DASHBOARD_PORT

    console.print(f"[DASHBOARD] http://localhost:{p}")

    from dashboard.app import app as dash_app
    dash_app.run(host="0.0.0.0", port=p, debug=False)





if __name__ == "__main__":
    cli()