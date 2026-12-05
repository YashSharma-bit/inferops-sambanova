from __future__ import annotations

import socket
import time
from dataclasses import dataclass


@dataclass(frozen=True)
class NetworkProbeResult:
    target: str
    dns_resolved: bool
    dns_latency_ms: float
    tcp_reachable: bool
    tcp_latency_ms: float


def probe_tcp_and_dns(host: str, port: int, timeout_sec: float = 0.5) -> NetworkProbeResult:
    """Measure DNS resolution latency and TCP/IP handshake reachability for a service endpoint."""
    dns_start = time.perf_counter()
    try:
        resolved_ip = socket.gethostbyname(host)
        dns_ms = round((time.perf_counter() - dns_start) * 1000.0, 3)
        dns_ok = True
    except OSError:
        return NetworkProbeResult(
            target=f"{host}:{port}",
            dns_resolved=False,
            dns_latency_ms=round((time.perf_counter() - dns_start) * 1000.0, 3),
            tcp_reachable=False,
            tcp_latency_ms=0.0,
        )

    tcp_start = time.perf_counter()
    try:
        with socket.create_connection((resolved_ip, port), timeout=timeout_sec):
            tcp_ms = round((time.perf_counter() - tcp_start) * 1000.0, 3)
            tcp_ok = True
    except OSError:
        tcp_ms = round((time.perf_counter() - tcp_start) * 1000.0, 3)
        tcp_ok = False

    return NetworkProbeResult(
        target=f"{host}:{port}",
        dns_resolved=dns_ok,
        dns_latency_ms=dns_ms,
        tcp_reachable=tcp_ok,
        tcp_latency_ms=tcp_ms,
    )
