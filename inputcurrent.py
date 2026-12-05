import platform
import re
import subprocess
import time
from urllib.request import Request, urlopen

PING_HOST = "1.1.1.1"
DOWNLOAD_URL = "https://speed.cloudflare.com/__down?bytes=3000000"

def ping_once():
    
    if platform.system().lower() == "windows":
        command = ["ping", "-n", "1", "-w", "1500", PING_HOST]
    else:
        command = ["ping", "-c", "1", "-W", "2", PING_HOST]

    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=3)
    except (OSError, subprocess.SubprocessError):
        return None

    if result.returncode != 0:
        return None

    match = re.search(r"time[=<]\s*([0-9]+(?:\.[0-9]+)?)\s*ms", result.stdout + result.stderr, re.I)
    if match:
        return float(match.group(1))
    return None

def measure_download_mbps():
   
    start = time.perf_counter()
    try:
        request = Request(DOWNLOAD_URL, headers={"User-Agent": "CNDC-Review2"})
        with urlopen(request, timeout=8) as response:
            total_bytes = 0
            while True:
                chunk = response.read(65536)
                if not chunk:
                    break
                total_bytes += len(chunk)
    except (OSError, TimeoutError, ValueError):
        return None

    elapsed = time.perf_counter() - start
    if elapsed == 0 or total_bytes == 0:
        return None
    return total_bytes * 8 / elapsed / 1_000_000


def get_current():
    
    print("\n--- Checking current network ---")
    print(f"Pinging {PING_HOST} five times...")
    ping_times = [ping_once() for _ in range(5)]
    successful_pings = [value for value in ping_times if value is not None]

    if successful_pings:
        latency = sum(successful_pings) / len(successful_pings)
        packet_loss = (5 - len(successful_pings)) / 5 * 100
    else:
        latency = None
        packet_loss = None
        print("Automatic ping failed or was blocked by the network.")

    print("Estimating download speed...")
    bandwidth = measure_download_mbps()

    if latency is None:
        latency = float(input("Enter average RTT/latency in ms: "))
    if packet_loss is None:
        packet_loss = float(input("Enter estimated packet loss (%): "))
    if bandwidth is None:
        print("Automatic download test failed.")
        bandwidth = float(input("Enter estimated bandwidth in Mbps: "))

    if latency >= 150 or packet_loss >= 10:
        network_load = "high"
    elif latency >= 60 or packet_loss >= 3:
        network_load = "medium"
    else:
        network_load = "low"

    print(f"RTT: {latency:.2f} ms")
    print(f"Ping packet loss: {packet_loss:.2f}%")
    print(f"Estimated download speed: {bandwidth:.2f} Mbps")
    print(f"Estimated network load: {network_load}")

    return {
        "latency": max(0.0, min(latency, 200.0)),
        "Packetloss": max(0.0, min(packet_loss, 20.0)),
        "bandwidth": max(0.0, min(bandwidth, 100.0)),
        "network load": network_load,
    }
