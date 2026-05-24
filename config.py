"""
Central configuration for NIDS project (FIXED - 27 FEATURES SAFE)
"""
import os

# ─── Paths ─────────────────────────────────────────────────────────────
BASE_DIR        = os.path.dirname(os.path.abspath(__file__))
DATA_DIR        = os.path.join(BASE_DIR, "data", "cicids2018")
BUFFER_DIR      = os.path.join(BASE_DIR, "data", "buffer")
SAVED_MODELS    = os.path.join(BASE_DIR, "saved_models")
LOG_DIR         = os.path.join(BASE_DIR, "logs")

os.makedirs(BUFFER_DIR, exist_ok=True)
os.makedirs(SAVED_MODELS, exist_ok=True)
os.makedirs(LOG_DIR, exist_ok=True)

# ─── Model paths ───────────────────────────────────────────────────────
AUTOENCODER_MODEL   = os.path.join(SAVED_MODELS, "autoencoder.pt")
CNN_LSTM_MODEL      = os.path.join(SAVED_MODELS, "cnn_lstm.pt")
SCALER_PATH         = os.path.join(SAVED_MODELS, "scaler.pkl")
LABEL_ENCODER_PATH  = os.path.join(SAVED_MODELS, "label_encoder.pkl")

# ─── Capture config ────────────────────────────────────────────────────
CAPTURE_INTERFACE = "Intel(R) Dual Band Wireless-AC 8260"
CAPTURE_FILTER = "ip and tcp"

FLOW_TIMEOUT = 15
FLOW_MAX_PACKETS = 20

# ─── Feature engineering ───────────────────────────────────────────────
FEATURE_COLUMNS = [
    "duration",
    "protocol_type",
    "src_port",
    "dst_port",

    "fwd_pkt_len_mean",
    "fwd_pkt_len_std",
    "bwd_pkt_len_mean",
    "bwd_pkt_len_std",

    "flow_byts_per_s",
    "flow_pkts_per_s",

    "fwd_iat_mean",
    "fwd_iat_std",
    "bwd_iat_mean",
    "bwd_iat_std",

    "psh_flag_cnt",
    "ack_flag_cnt",
    "syn_flag_cnt",
    "fin_flag_cnt",

    "fwd_pkts",
    "bwd_pkts",
    "fwd_byts",
    "bwd_byts",

    "pkt_len_mean",
    "pkt_len_std",
    "active_mean",
    "idle_mean",

    # ⚠️ EXTRA FEATURE (27th)
    "pkt_len_max"
]

NUM_FEATURES = len(FEATURE_COLUMNS)   # ✅ ALWAYS SAFE (no mismatch)

# ─── Detection thresholds ──────────────────────────────────────────────
AUTOENCODER_THRESHOLD = 20.0
CNN_LSTM_CONFIDENCE = 0.70

ATTACK_LABELS = [
    "BENIGN", "DoS Hulk", "PortScan", "DDoS", "DoS GoldenEye",
    "FTP-Patator", "SSH-Patator", "DoS Slowloris", "DoS Slowhttptest",
    "Bot", "Web Attack – Brute Force", "Web Attack – XSS",
    "Infiltration", "Web Attack – Sql Injection", "Heartbleed",
]

# ─── Training ──────────────────────────────────────────────────────────
BATCH_SIZE = 256
EPOCHS_AE = 50
EPOCHS_CNN_LSTM = 30
LEARNING_RATE = 1e-3
SEQUENCE_LENGTH = 10

# ─── API ───────────────────────────────────────────────────────────────
API_HOST = "0.0.0.0"
API_PORT = 8000



# ─── RL Agent ──────────────────────────────────────────────────────────
RL_STATE_SIZE = NUM_FEATURES + 2
RL_ACTION_SIZE = 4
RL_GAMMA = 0.99
RL_LR = 1e-3
RL_EPSILON_START = 1.0
RL_EPSILON_MIN = 0.01
RL_EPSILON_DECAY = 0.995
RL_REPLAY_BUFFER = 10000

# ─── Logging ───────────────────────────────────────────────────────────
LOG_LEVEL = "INFO"
ALERT_LOG = os.path.join(LOG_DIR, "alerts.jsonl")