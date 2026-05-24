"""
Realtime NIDS Pipeline (27 FEATURE FIXED VERSION)
"""

import asyncio
import logging
import numpy as np
import csv
import os
from datetime import datetime

from realtime.sniffer import PacketSniffer
from realtime.flow_generator import FlowGenerator
from realtime.feature_extractor import to_feature_vector

from utils.realtime_preprocess import RealtimePreprocessor
from utils.detect import Detector
from utils.response import respond

from rl_agent.agent import RLAgent

from config import CAPTURE_INTERFACE, CAPTURE_FILTER, NUM_FEATURES

logger = logging.getLogger("nids.pipeline")

BUFFER_FILE = "data/buffer/node1.csv"

EXPECTED_FEATURES = NUM_FEATURES   # 🔥 NOW 27


class NIDSPipeline:

    def __init__(self, detector: Detector, rl_agent: RLAgent,
                 iface: str = CAPTURE_INTERFACE,
                 bpf_filter: str = CAPTURE_FILTER,
                 alert_callback=None):

        self.detector = detector
        self.rl_agent = rl_agent
        self.alert_callback = alert_callback

        self._iface = iface
        self._filter = bpf_filter
        self._running = False

        self._preproc = RealtimePreprocessor()

        os.makedirs("data/buffer", exist_ok=True)

    async def run(self):

        loop = asyncio.get_event_loop()

        sniffer = PacketSniffer(
            iface=self._iface,
            bpf_filter=self._filter,
            loop=loop
        )

        flow_gen = FlowGenerator()

        sniffer.start()
        logger.info(f"[INFO] Sniffing Started On: {self._iface}")

        self._running = True

        await asyncio.gather(
            self._feed_packets(sniffer, flow_gen),
            self._consume_flows(flow_gen),
            self._expire_loop(flow_gen)
        )

    async def _feed_packets(self, sniffer, flow_gen):
        while self._running:
            pkt = await sniffer.get_packet()
            await flow_gen.add_packet(pkt)

    async def _expire_loop(self, flow_gen):
        while self._running:
            await asyncio.sleep(5)
            await flow_gen.expire_flows()

    async def _consume_flows(self, flow_gen):
        while self._running:
            flow = await flow_gen.get_flow()
            await self._process_flow(flow)

    def _store_for_fl(self, vec):
        try:
            with open(BUFFER_FILE, "a", newline="") as f:
                csv.writer(f).writerow(vec)
        except Exception as e:
            logger.error(f"FL buffer write failed: {e}")

    async def _process_flow(self, flow):

        try:
            flow_dict, vec = to_feature_vector(flow)

            logger.info(f"[FLOW] features={len(vec)}")

            # 🔥 STRICT CHECK (27 FEATURES)
            if len(vec) != EXPECTED_FEATURES:
                raise ValueError(
                    f"Feature mismatch: got {len(vec)}, expected {EXPECTED_FEATURES}"
                )

            self._store_for_fl(vec)

            scaled = self._preproc.transform(flow_dict)

            if scaled is None:
                return

            result = self.detector.detect(scaled.flatten())

            alert = {
                "timestamp": datetime.now().isoformat(),
                "src_ip": flow_dict.get("_src_ip"),
                "dst_ip": flow_dict.get("_dst_ip"),
                "verdict": result.final_verdict,
                "ae_score": float(result.ae_score),
                "cnn_class": str(result.attack_class),
                "cnn_confidence": float(result.cnn_confidence),
            }

            print("[ALERT]", alert)

            if self.alert_callback:
                await self.alert_callback(alert)

            state = np.append(
                scaled.flatten(),
                [result.ae_score, result.cnn_confidence]
            )

            action = self.rl_agent.select_action(state)

            respond(
                result.final_verdict,
                {
                    "src_ip": flow_dict.get("_src_ip"),
                    "dst_ip": flow_dict.get("_dst_ip"),
                },
                result.ae_score,
                result.cnn_confidence,
                action,
            )

        except Exception as e:
            logger.exception(f"[PIPELINE ERROR] {e}")

    def stop(self):
        self._running = False