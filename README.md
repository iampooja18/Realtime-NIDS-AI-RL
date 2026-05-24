# Real-Time Network Intrusion Detection System (NIDS)

A production-grade NIDS combining:

- **Autoencoder** — unsupervised anomaly detection on BENIGN traffic baseline
- **CNN-LSTM** — supervised multi-class attack classification (15 attack types)
- **RL Agent (DQN)** — adaptive response decisions (allow / log / throttle / block)
- **Federated Learning (Flower)** — privacy-preserving distributed training
- **FastAPI** — REST + WebSocket alert streaming
- **Dash Dashboard** — real-time live monitoring UI

---

## Project Structure

```
nids_project/
├── config.py                  # All configuration (paths, thresholds, hyper-params)
├── requirements.txt
├── main.py                    # CLI entrypoint (train / run / dashboard / fl-*)
│
├── data/
│   ├── cicids2018/            # ← Place raw CICIDS-2018 CSV files here
│   └── buffer/                # Runtime buffers
│
├── saved_models/              # Trained weights + scaler + label encoder
│
├── models/
│   ├── autoencoder.py         # Encoder–Decoder with BatchNorm + Dropout
│   └── cnn_lstm.py            # Conv1D → BiLSTM → Attention → Classifier
│
├── preprocessing/
│   ├── merge_data.py          # Merge multiple CSVs → parquet
│   ├── process_files.py       # Feature engineering, scaling, label encoding
│   └── sample_data.py         # Class balancing
│
├── training/
│   ├── train_autoencoder.py   # Train AE on BENIGN traffic only
│   └── train_cnn_lstm.py      # Train CNN-LSTM on all classes
│
├── realtime/
│   ├── sniffer.py             # Scapy packet capture (async)
│   ├── flow_generator.py      # 5-tuple bidirectional flow assembly
│   ├── feature_extractor.py   # Flow → FEATURE_COLUMNS dict
│   └── pipeline.py            # Full async orchestration pipeline
│
├── utils/
│   ├── data_loader.py         # PyTorch Dataset + DataLoader factory
│   ├── realtime_preprocess.py # Stateless scaler transform for live flows
│   ├── detect.py              # Merged AE + CNN-LSTM detection with verdict
│   └── response.py            # iptables/tc enforcement + JSONL alert logging
│
├── rl_agent/
│   └── agent.py               # DQN with experience replay + target network
│
├── fl/
│   ├── server.py              # FedAvg aggregation server
│   └── client.py              # Flower NumPyClient wrapping CNN-LSTM
│
├── api/
│   └── main.py                # FastAPI: /health /stats /alerts /detect /ws/alerts
│
└── dashboard/
    └── app.py                 # Dash: live timeline, attack pie, alert table
```

---

## Quickstart

### 1. Setup Environment

```bash
chmod +x setup.sh
./setup.sh
source .venv/bin/activate
```

### 2. Get the Dataset

Download [CICIDS-2018](https://www.unb.ca/cic/datasets/ids-2018.html) CSVs and place them in:
```
data/cicids2018/*.csv
```

### 3. Train Models

```bash
# Full pipeline (merge → process → balance → train AE → train CNN-LSTM)
python main.py train

# Skip steps if already done
python main.py train --skip-merge --skip-process --skip-sample

# Train only one model
python main.py train --ae-only
python main.py train --cnn-only
```

### 4. Start Real-Time Engine

```bash
# Requires root for packet capture
sudo python main.py run

# Custom interface
sudo python main.py run --iface ens3 --port 8000
```

**API endpoints:**
| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check |
| GET | `/stats` | Global counters |
| GET | `/alerts?limit=100` | Recent alerts |
| GET | `/alerts/history` | Full JSONL log |
| POST | `/detect` | Manual feature vector detection |
| WS | `/ws/alerts` | Live alert stream |

### 5. Open Dashboard

```bash
# In a separate terminal
python main.py dashboard
# → http://localhost:8050
```

### 6. Federated Learning (Optional)

```bash
# Terminal 1 – aggregation server
python main.py fl-server

# Terminal 2+ – clients (one per node)
python main.py fl-client --node-id 1
python main.py fl-client --node-id 2
```

---

## Configuration (`config.py`)

Key values to customise:

| Variable | Default | Description |
|---|---|---|
| `CAPTURE_INTERFACE` | `eth0` | NIC to sniff (override via `NIDS_IFACE` env) |
| `AUTOENCODER_THRESHOLD` | `0.05` | AE reconstruction error → anomaly |
| `CNN_LSTM_CONFIDENCE` | `0.70` | Min probability to call attack |
| `FLOW_TIMEOUT` | `60` s | Idle flow eviction |
| `SEQUENCE_LENGTH` | `10` | CNN-LSTM input time-steps |
| `RL_ACTION_SIZE` | `4` | allow / log / throttle / block |

---

## Detection Logic

```
Raw Packets
    │
    ▼
FlowGenerator  (5-tuple, bidirectional)
    │
    ▼
FeatureExtractor  (26 statistical features)
    │
    ▼
RealtimePreprocessor  (StandardScaler from training)
    │
    ├──▶ Autoencoder  →  reconstruction error > threshold  →  SUSPICIOUS
    │
    └──▶ CNN-LSTM     →  class probability > confidence     →  ATTACK:<label>
                │
                ▼
           RL Agent (DQN)  →  action: allow / log / throttle / block
                │
                ▼
           Response  →  iptables block / tc throttle / JSONL log
                │
                ▼
           WebSocket broadcast  →  Dashboard / external consumers
```

---

## Requirements

- Python 3.11+
- CUDA GPU (optional but recommended for training)
- Root privileges for live packet capture
- libpcap (`apt install libpcap-dev`)
