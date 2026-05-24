"""
Groups raw packets into bidirectional flows using a 5-tuple key.
Emits completed flows as dicts ready for 27-feature extraction.
Production-safe + memory-protected version.
"""

import asyncio
import logging
import time
from config import FLOW_TIMEOUT, FLOW_MAX_PACKETS

logger = logging.getLogger("nids.flow_generator")

FlowKey = tuple  # (src_ip, dst_ip, src_port, dst_port, protocol)

# =========================
# FLOW OBJECT
# =========================
class Flow:
    __slots__ = [
        "key", "start_ts", "last_ts",
        "fwd_pkts", "bwd_pkts",
        "fwd_bytes", "bwd_bytes",
        "fwd_iats", "bwd_iats",
        "fwd_pkt_lens", "bwd_pkt_lens",
        "flags_list",
        "_prev_fwd_ts", "_prev_bwd_ts",
    ]

    def __init__(self, key: FlowKey, ts: float):
        self.key = key
        self.start_ts = ts
        self.last_ts = ts

        self.fwd_pkts = 0
        self.bwd_pkts = 0
        self.fwd_bytes = 0
        self.bwd_bytes = 0

        self.fwd_iats = []
        self.bwd_iats = []
        self.fwd_pkt_lens = []
        self.bwd_pkt_lens = []
        self.flags_list = []

        self._prev_fwd_ts = None
        self._prev_bwd_ts = None

    def add_packet(self, pkt: dict, is_forward: bool):
        ts = pkt["timestamp"]
        ln = pkt["length"]
        flags = pkt["flags"]

        self.last_ts = ts
        self.flags_list.append(flags)

        if is_forward:
            if self._prev_fwd_ts is not None:
                self.fwd_iats.append(ts - self._prev_fwd_ts)
            self._prev_fwd_ts = ts

            self.fwd_pkts += 1
            self.fwd_bytes += ln
            self.fwd_pkt_lens.append(ln)

        else:
            if self._prev_bwd_ts is not None:
                self.bwd_iats.append(ts - self._prev_bwd_ts)
            self._prev_bwd_ts = ts

            self.bwd_pkts += 1
            self.bwd_bytes += ln
            self.bwd_pkt_lens.append(ln)

    def total_packets(self):
        return self.fwd_pkts + self.bwd_pkts


# =========================
# FLOW GENERATOR
# =========================
class FlowGenerator:
    def __init__(self, flow_timeout: int = FLOW_TIMEOUT, max_packets: int = FLOW_MAX_PACKETS):
        self.timeout = flow_timeout
        self.max_packets = max_packets

        self._flows: dict[FlowKey, Flow] = {}
        self._out_queue: asyncio.Queue = asyncio.Queue(maxsize=5000)

        # safety limit for production
        self._max_active_flows = 100000

    async def add_packet(self, pkt: dict):
        src, dst, sp, dp, proto = (
            pkt["src_ip"],
            pkt["dst_ip"],
            pkt["src_port"],
            pkt["dst_port"],
            pkt["protocol"],
        )

        fwd_key = (src, dst, sp, dp, proto)
        bwd_key = (dst, src, dp, sp, proto)

        is_forward = True
        key = fwd_key

        if bwd_key in self._flows:
            key = bwd_key
            is_forward = False
        elif fwd_key not in self._flows:
            self._flows[fwd_key] = Flow(fwd_key, pkt["timestamp"])

        # =========================
        # SAFE ACCESS (FIXED)
        # =========================
        flow = self._flows.get(key)
        if flow is None:
            flow = Flow(key, pkt["timestamp"])
            self._flows[key] = flow

        flow.add_packet(pkt, is_forward)

        # =========================
        # EMIT CONDITION
        # =========================
        if flow.total_packets() >= self.max_packets:
            await self._emit(key)

        # =========================
        # MEMORY SAFETY (IMPORTANT)
        # =========================
        if len(self._flows) > self._max_active_flows:
            oldest_key = min(self._flows.items(), key=lambda x: x[1].last_ts)[0]
            await self._emit(oldest_key)

    async def _emit(self, key: FlowKey):
        flow = self._flows.pop(key, None)
        if flow:
            await self._out_queue.put(flow)

    async def expire_flows(self):
        """Expire old flows based on timeout"""
        now = time.time()

        expired = [
            k for k, f in self._flows.items()
            if now - f.last_ts > self.timeout
        ]

        for k in expired:
            await self._emit(k)

        if expired:
            logger.debug(f"Expired {len(expired)} flows")

    async def get_flow(self) -> Flow:
        return await self._out_queue.get()