"""
Packet sniffer using Scapy.
Pushes raw packets into an asyncio queue for flow generation.
"""

import asyncio
import logging
import os
from threading import Thread
from scapy.all import sniff, IP, TCP, UDP

logger = logging.getLogger("nids.sniffer")


class PacketSniffer:
    def __init__(self, iface=None, bpf_filter="", loop=None):

        self.iface = iface or os.environ.get(
            "NIDS_IFACE",
            "Intel(R) Dual Band Wireless-AC 8260"
        )

        self.filter = bpf_filter
        self.loop = loop
        self.queue = asyncio.Queue(maxsize=10000)
        self._running = False
        self._thread = None

    def _callback(self, pkt):

        if IP not in pkt:
            return

        meta = {
            "src_ip": pkt[IP].src,
            "dst_ip": pkt[IP].dst,
            "protocol": pkt[IP].proto,
            "length": len(pkt),
            "timestamp": float(pkt.time),
            "flags": int(pkt[TCP].flags) if TCP in pkt else 0,
            "src_port": pkt[TCP].sport if TCP in pkt else (pkt[UDP].sport if UDP in pkt else 0),
            "dst_port": pkt[TCP].dport if TCP in pkt else (pkt[UDP].dport if UDP in pkt else 0),
        }

        if self.loop and not self.loop.is_closed():
            asyncio.run_coroutine_threadsafe(
                self.queue.put(meta),
                self.loop
            )

    def start(self):

        if self._running:
            return

        self._running = True

        def _sniff():
            sniff(
                iface=self.iface,
                filter=self.filter or None,
                prn=self._callback,
                store=False,
            )

        self._thread = Thread(target=_sniff, daemon=True)
        self._thread.start()

        print("[INFO] Packet Sniffer Started ✔")

    def stop(self):
        self._running = False
        if self._thread:
            self._thread.join(timeout=3)

    async def get_packet(self):
        return await self.queue.get()