"""
Automated response actions triggered by detection verdicts.
"""
import subprocess
import logging
import json
from datetime import datetime, timezone
from config import ALERT_LOG
import platform

logger = logging.getLogger("nids.response")


ACTIONS = {
    0: "ALLOW",
    1: "LOG",
    2: "THROTTLE",
    3: "BLOCK",
}


def log_alert(flow_info: dict, verdict: str, ae_score: float, cnn_conf: float, action: str):
    entry = {
        "ts":       datetime.now(timezone.utc).isoformat(),
        "verdict":  verdict,
        "ae_score": round(ae_score, 6),
        "cnn_conf": round(cnn_conf, 4),
        "action":   action,
        **flow_info,
    }
    with open(ALERT_LOG, "a") as f:
        f.write(json.dumps(entry) + "\n")
    logger.info(f"[ALERT] {verdict} | action={action} | src={flow_info.get('src_ip')}")


def block_ip(ip):
    if platform.system() == "Windows":
        print(f"[BLOCK SIMULATION] {ip} (Windows - no firewall command executed)")
        return

    # Linux/Mac real blocking (optional)
    os.system(f"iptables -A INPUT -s {ip} -j DROP")

def throttle_ip(ip: str, rate: str = "100kbit"):
    """Throttle IP using tc (requires root and iproute2)."""
    try:
        cmds = [
            ["tc", "qdisc", "add", "dev", "eth0", "root", "handle", "1:", "htb"],
            ["tc", "class", "add", "dev", "eth0", "parent", "1:", "classid", "1:1", "htb", "rate", rate],
            ["tc", "filter", "add", "dev", "eth0", "parent", "1:", "protocol", "ip", "u32",
             "match", "ip", "src", ip, "flowid", "1:1"],
        ]
        for cmd in cmds:
            subprocess.run(cmd, check=True, capture_output=True)
        logger.warning(f"[THROTTLE] Throttled {ip} to {rate}")
    except Exception as e:
        logger.error(f"Failed to throttle {ip}: {e}")


def respond(verdict: str, flow_info: dict, ae_score: float, cnn_conf: float, rl_action: int = 1):
    """
    Execute the RL-agent-chosen action.
    rl_action: 0=allow 1=log 2=throttle 3=block
    """
    action_name = ACTIONS.get(rl_action, "LOG")
    log_alert(flow_info, verdict, ae_score, cnn_conf, action_name)

    if rl_action == 3:
        src_ip = flow_info.get("src_ip")
        if src_ip:
            block_ip(src_ip)

    elif rl_action == 2:
        src_ip = flow_info.get("src_ip")
        if src_ip:
            throttle_ip(src_ip)
