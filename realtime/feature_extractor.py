"""
Converts a Flow object into a 27-feature vector
STRICT alignment with trained Autoencoder + scaler
"""

import numpy as np
from realtime.flow_generator import Flow
from config import FEATURE_COLUMNS, NUM_FEATURES


def _safe_mean(lst):
    return float(np.mean(lst)) if lst else 0.0


def _safe_std(lst):
    return float(np.std(lst)) if len(lst) > 1 else 0.0


def _safe_max(lst):
    return float(np.max(lst)) if len(lst) > 0 else 0.0


def extract(flow: Flow) -> dict:
    duration = max(flow.last_ts - flow.start_ts, 1e-6)
    total_pkts = flow.total_packets()
    total_bytes = flow.fwd_bytes + flow.bwd_bytes

    src_ip, dst_ip, src_port, dst_port, proto = flow.key

    all_pkt_lens = flow.fwd_pkt_lens + flow.bwd_pkt_lens
    flags = flow.flags_list

    features = {
        # =========================
        # CORE FEATURES (27 TOTAL)
        # =========================
        "duration": duration,
        "protocol_type": proto,
        "src_port": src_port,
        "dst_port": dst_port,

        "fwd_pkt_len_mean": _safe_mean(flow.fwd_pkt_lens),
        "fwd_pkt_len_std": _safe_std(flow.fwd_pkt_lens),
        "bwd_pkt_len_mean": _safe_mean(flow.bwd_pkt_lens),
        "bwd_pkt_len_std": _safe_std(flow.bwd_pkt_lens),

        "flow_byts_per_s": total_bytes / duration,
        "flow_pkts_per_s": total_pkts / duration,

        "fwd_iat_mean": _safe_mean(flow.fwd_iats),
        "fwd_iat_std": _safe_std(flow.fwd_iats),
        "bwd_iat_mean": _safe_mean(flow.bwd_iats),
        "bwd_iat_std": _safe_std(flow.bwd_iats),

        "psh_flag_cnt": sum(1 for f in flags if f & 0x08),
        "ack_flag_cnt": sum(1 for f in flags if f & 0x10),
        "syn_flag_cnt": sum(1 for f in flags if f & 0x02),
        "fin_flag_cnt": sum(1 for f in flags if f & 0x01),

        "fwd_pkts": flow.fwd_pkts,
        "bwd_pkts": flow.bwd_pkts,
        "fwd_byts": flow.fwd_bytes,
        "bwd_byts": flow.bwd_bytes,

        "pkt_len_mean": _safe_mean(all_pkt_lens),
        "pkt_len_std": _safe_std(all_pkt_lens),

        "active_mean": 0.0,
        "idle_mean": 0.0,

        "pkt_len_max": _safe_max(all_pkt_lens),
    }

    # metadata (NOT used for ML)
    features["_src_ip"] = src_ip
    features["_dst_ip"] = dst_ip
    features["_proto"] = proto
    features["_start_ts"] = flow.start_ts

    return features


def to_feature_vector(flow: Flow) -> tuple[dict, np.ndarray]:
    """
    Returns:
    (feature_dict, 27-dim model vector)
    """

    fd = extract(flow)

    vec = []

    for col in FEATURE_COLUMNS:
        vec.append(fd.get(col, 0.0))

    if len(vec) != NUM_FEATURES:
        raise ValueError(
            f"[FEATURE ERROR] Expected {NUM_FEATURES}, got {len(vec)}"
        )

    return fd, np.array(vec, dtype=np.float32)