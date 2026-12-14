```python
import argparse
import csv
import os
import platform
import re
import socket
import statistics
import subprocess
import time
from datetime import datetime, timezone


def ping_host(host: str, timeout_sec: int = 2) -> tuple[bool, float | None]:
    """Send a single ICMP echo request and return (reachable, rtt_ms)."""
    system = platform.system().lower()
    if system == "windows":
        cmd = ["ping", "-n", "1", "-w", str(timeout_sec * 1000), host]
    else:
        cmd = ["ping", "-c", "1", "-W", str(timeout_sec), host]

    try:
        output = subprocess.check_output(cmd, stderr=subprocess.STDOUT, text=True)
        match = re.search(r"time[=<]\s*([\d.]+)\s*ms", output, re.IGNORECASE)
        if match:
            return True, float(match.group(1))
        return True, 0.0
    except subprocess.CalledProcessError:
        return False, None


def check_dns(domain: str = "www.starlink.com") -> tuple[bool, float]:
    """Measure DNS resolution latency in milliseconds."""
    start = time.perf_counter()
    try:
        socket.gethostbyname(domain)
        elapsed_ms = (time.perf_counter() - start) * 1000
        return True, round(elapsed_ms, 2)
    except socket.gaierror:
        return False, -1.0


def run_monitor(targets: list[str], interval: float, count: int, csv_path: str) -> None:
    file_exists = os.path.isfile(csv_path)
    history: dict[str, list[float]] = {t: [] for t in targets}
    sent_counts: dict[str, int] = {t: 0 for t in targets}
    loss_counts: dict[str, int] = {t: 0 for t in targets}

    print("=" * 72)
    print(f" STARLINK & WAN LINK MONITOR | Targets: {', '.join(targets)}")
    print(f" Logging to: {csv_path} | Press Ctrl+C to stop early")
    print("=" * 72)

    with open(csv_path, mode="a", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file)
        if not file_exists:
            writer.writerow([
                "timestamp_utc",
                "target",
                "status",
                "rtt_ms",
                "jitter_ms",
                "packet_loss_pct",
                "dns_ok",
                "dns_ms",
            ])

        cycle = 0
        try:
            while count == 0 or cycle < count:
                cycle += 1
                now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
                dns_ok, dns_ms = check_dns()

                for target in targets:
                    sent_counts[target] += 1
                    reachable, rtt = ping_host(target)

                    if reachable and rtt is not None:
                        history[target].append(rtt)
                        recent = history[target][-20:]
                        jitter = round(statistics.pstdev(recent), 2) if len(recent) > 1 else 0.0
                        status = "UP"
                        rtt_display = f"{rtt:.2f} ms"
                    else:
                        loss_counts[target] += 1
                        jitter = 0.0
                        status = "DROP"
                        rtt_display = "TIMEOUT"

                    loss_pct = round((loss_counts[target] / sent_counts[target]) * 100, 2)

                    print(
                        f"[{now_utc}] {target:<16} | {status:<4} | "
                        f"RTT: {rtt_display:<10} | Jitter: {jitter:>5.2f} ms | "
                        f"Loss: {loss_pct:>5.1f}% | DNS: {dns_ms if dns_ok else 'FAIL'} ms"
                    )

                    writer.writerow([
                        now_utc,
                        target,
                        status,
                        round(rtt, 2) if rtt is not None else "",
                        jitter,
                        loss_pct,
                        dns_ok,
                        dns_ms if dns_ok else "",
                    ])
                csv_file.flush()

                if count == 0 or cycle < count:
                    time.sleep(interval)

        except KeyboardInterrupt:
            print("\nMonitoring stopped by user.")

    print("\n" + "=" * 72)
    print(" SESSION SUMMARY")
    print("=" * 72)
    for target in targets:
        rtts = history[target]
        loss_pct = round((loss_counts[target] / max(1, sent_counts[target])) * 100, 2)
        if rtts:
            avg_rtt = round(statistics.mean(rtts), 2)
            min_rtt = round(min(rtts), 2)
            max_rtt = round(max(rtts), 2)
            print(
                f"{target:<16} -> Sent: {sent_counts[target]} | Loss: {loss_pct}% | "
                f"Min/Avg/Max: {min_rtt}/{avg_rtt}/{max_rtt} ms"
            )
        else:
            print(f"{target:<16} -> Sent: {sent_counts[target]} | Loss: 100.0% (Unreachable)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Starlink & Enterprise ISP Latency/Packet-Loss Monitor")
    parser.add_argument(
        "--targets",
        nargs="+",
        default=["192.168.100.1", "1.1.1.1", "8.8.8.8"],
        help="List of IP addresses or hostnames to probe",
    )
    parser.add_argument("--interval", type=float, default=2.0, help="Seconds between probe cycles")
    parser.add_argument("--count", type=int, default=30, help="Number of cycles (0 = run indefinitely)")
    parser.add_argument("--out", default="link_health_log.csv", help="Output CSV log file path")
    args = parser.parse_args()

    run_monitor(targets=args.targets, interval=args.interval, count=args.count, csv_path=args.out)
