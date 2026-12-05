import socket
from fastapi.testclient import TestClient

import app.exporter as exp_mod
from app.exporter import InferenceMetricsState
from app.probes import probe_tcp_and_dns


def _client() -> TestClient:
    exp_mod.state = InferenceMetricsState()
    return TestClient(exp_mod.app)


def test_k8s_health_and_readiness_probes() -> None:
    client = _client()
    assert client.get("/healthz").json()["status"] == "alive"
    ready = client.get("/readyz")
    assert ready.status_code == 200
    assert ready.json()["status"] == "ready"


def test_prometheus_metrics_exposition_format() -> None:
    client = _client()
    client.post(
        "/api/simulate-inference",
        json={"tokens": 200, "latency_ms": 250.0, "ttft_ms": 40.0, "queue_depth": 3},
    )
    res = client.get("/metrics")
    assert res.status_code == 200
    body = res.text
    assert "inferops_requests_total" in body
    assert "inferops_tokens_per_second" in body
    assert "inferops_ttft_ms" in body
    assert "inferops_p95_latency_ms" in body
    assert "inferops_host_cpu_percent" in body


def test_slo_status_flags_breach_on_high_latency() -> None:
    client = _client()
    client.post(
        "/api/simulate-inference",
        json={"tokens": 100, "latency_ms": 850.0, "ttft_ms": 120.0, "queue_depth": 40},
    )
    slo = client.get("/api/slo-status").json()
    assert slo["slo_healthy"] is False
    assert slo["p95_latency_ms"] >= 850.0


def test_tcp_and_dns_probe_against_local_ephemeral_socket() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
        srv.bind(("127.0.0.1", 0))
        srv.listen(1)
        port = srv.getsockname()[1]
        res = probe_tcp_and_dns("127.0.0.1", port, timeout_sec=0.5)
        assert res.dns_resolved is True
        assert res.tcp_reachable is True
