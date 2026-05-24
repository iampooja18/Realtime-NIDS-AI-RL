import os
import platform
import subprocess


def block_ip(ip):
    try:
        if platform.system() == "Windows":
            # SAFE Windows firewall rule
            cmd = f'netsh advfirewall firewall add rule name="BLOCK_{ip}" dir=in action=block remoteip={ip}'
            subprocess.run(cmd, shell=True)
        else:
            # Linux fallback
            os.system(f"sudo iptables -A INPUT -s {ip} -j DROP")

        return True

    except Exception as e:
        print(f"[BLOCK ERROR] {e}")
        return False


def throttle_ip(ip):
    try:
        if platform.system() == "Windows":
            # Windows has no real throttle → simulate via log
            print(f"[THROTTLE SIMULATED] {ip}")
        else:
            os.system(f"sudo tc qdisc add dev eth0 root netem loss 20%")

        return True

    except Exception as e:
        print(f"[THROTTLE ERROR] {e}")
        return False