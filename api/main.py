"""
FastAPI REST + WebSocket API for Real-Time NIDS
Fully Fixed + Optimized Version
"""

import asyncio
import json
import logging
from collections import deque
from datetime import datetime, timezone
from typing import List

import numpy as np
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from utils.detect import Detector
from rl_agent.agent import RLAgent
from realtime.pipeline import NIDSPipeline

from config import (
    NUM_FEATURES,
    ATTACK_LABELS,
    ALERT_LOG,
)

# =========================================================
# LOGGING
# =========================================================
logging.basicConfig(level=logging.INFO)

logger = logging.getLogger("nids.api")

# =========================================================
# FASTAPI APP
# =========================================================
app = FastAPI(
    title="Real-Time NIDS API",
    version="2.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =========================================================
# GLOBAL STATE
# =========================================================
recent_alerts = deque(maxlen=500)

ws_clients: List[WebSocket] = []

stats = {
    "total_flows": 0,
    "total_attacks": 0,
    "attack_counts": {
        lbl: 0 for lbl in ATTACK_LABELS
    },
    "started_at": datetime.now(
        timezone.utc
    ).isoformat(),
}

pipeline_task = None

# =========================================================
# LOAD DETECTOR + RL
# =========================================================
print("[INFO] Initializing Detector + RL Agent...")

detector = Detector(device="cpu")

rl_agent = RLAgent()

print("[INFO] Detector ready ✔")
print("[INFO] System Ready ✔")

# =========================================================
# SAVE ALERT
# =========================================================
def save_alert(alert: dict):

    try:
        with open(ALERT_LOG, "a") as f:
            f.write(json.dumps(alert) + "\n")

    except Exception as e:
        logger.error(f"Alert save error: {e}")

# =========================================================
# BROADCAST ALERT
# =========================================================
async def broadcast_alert(alert: dict):

    print("[ALERT BROADCAST]", alert)

    recent_alerts.append(alert)

    dead_clients = []

    for ws in ws_clients:

        try:
            await ws.send_text(json.dumps(alert))

        except Exception as e:

            print("[WS SEND ERROR]", e)

            dead_clients.append(ws)

    for ws in dead_clients:

        if ws in ws_clients:
            ws_clients.remove(ws)

# =========================================================
# START PIPELINE
# =========================================================
@app.on_event("startup")
async def startup():

    global pipeline_task

    print("[INFO] Starting NIDS Pipeline...")

    nids = NIDSPipeline(
        detector=detector,
        rl_agent=rl_agent,
        alert_callback=broadcast_alert
    )

    pipeline_task = asyncio.create_task(
        nids.run()
    )

    logger.info("NIDS Pipeline Started")

# =========================================================
# SHUTDOWN
# =========================================================
@app.on_event("shutdown")
async def shutdown():

    global pipeline_task

    print("[INFO] Shutting Down NIDS...")

    if pipeline_task:
        pipeline_task.cancel()

# =========================================================
# ROOT
# =========================================================
@app.get("/")
def root():

    return {
        "message": "Real-Time NIDS Running ✔"
    }

# =========================================================
# HEALTH
# =========================================================
@app.get("/health")
def health():

    return {
        "status": "ok",
        "time": datetime.now(
            timezone.utc
        ).isoformat()
    }

# =========================================================
# STATS
# =========================================================
@app.get("/stats")
def get_stats():

    return stats

# =========================================================
# ALERTS
# =========================================================
@app.get("/alerts")
def get_alerts(limit: int = 100):

    return list(recent_alerts)[-limit:]

# =========================================================
# ALERT HISTORY
# =========================================================
@app.get("/alerts/history")
def get_alert_history():

    try:

        with open(ALERT_LOG, "r") as f:

            lines = f.readlines()[-500:]

        return [
            json.loads(line)
            for line in lines
        ]

    except FileNotFoundError:
        return []

# =========================================================
# MANUAL DETECTION
# =========================================================
class ManualSampleRequest(BaseModel):

    features: List[float]

# =========================================================
@app.post("/detect")
def manual_detect(req: ManualSampleRequest):

    try:

        if len(req.features) != NUM_FEATURES:

            raise HTTPException(
                status_code=400,
                detail=f"Expected {NUM_FEATURES} features, got {len(req.features)}"
            )

        vec = np.array(
            req.features,
            dtype=np.float32
        )

        result = detector.detect(vec)

        return {
            "verdict": result.final_verdict,
            "ae_score": float(result.ae_score),
            "cnn_class": result.attack_class,
            "cnn_confidence": float(result.cnn_confidence),
        }

    except Exception as e:

        logger.error(f"Detection API error: {e}")

        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

# =========================================================
# WEBSOCKET
# =========================================================
@app.websocket("/ws/alerts")
async def websocket_endpoint(ws: WebSocket):

    await ws.accept()

    ws_clients.append(ws)

    print("[INFO] WebSocket Client Connected ✔”")

    try:

        while True:

            # keep connection alive
            await ws.send_text(
                json.dumps({
                    "type": "heartbeat"
                })
            )

            await asyncio.sleep(5)

    except Exception as e:

        print("[WS ERROR]", e)

    finally:

        if ws in ws_clients:
            ws_clients.remove(ws)

        print("[INFO] WebSocket Client Disconnected")
