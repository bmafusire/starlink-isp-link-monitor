# Starlink & Enterprise ISP Link Monitor

A lightweight, zero-dependency Python CLI utility built for **Starlink field installers**, **network engineers**, and **ISP technicians** to measure real-time WAN latency, jitter, packet loss, and DNS health, and export timestamped CSV logs for client installation sign-offs and SLA diagnostics.

## Why Use This?
- **Zero External Packages:** Runs out of the box on Python 3.8+ (Windows, macOS, Linux) using only standard library modules—no `pip install` required on client machines.
- **Multi-Target Probing:** Simultaneously checks Starlink Dishy gateway (`192.168.100.1`), upstream DNS resolvers (`1.1.1.1`, `8.8.8.8`), and custom enterprise endpoints.
- **Jitter & Packet Loss Calculation:** Tracks min/avg/max RTT, consecutive drops, and micro-outages typical of satellite handoffs or WAN congestion.
- **Automated CSV Audit Log:** Exports clean diagnostics to `link_health_log.csv` for client handover reports.

## Quick Start
```bash
python link_monitor.py
python link_monitor.py --targets 192.168.100.1 1.1.1.1 8.8.8.8 --interval 2 --count 60
