from __future__ import annotations

import time
from fastapi.testclient import TestClient

from app.exporter import InferenceMetricsState
import app.exporter as exp_mod


def main() -> None:
    exp_mod.state = InferenceMetricsState()
    client = TestClient(exp_mod.app)

    scrape_times_ms: list[float] = []
    for i in range(50):
        sim = client.post(
            "/api/simulate-inference",
            json={
                "tokens": 160,
                "latency_ms": 220.0 + (i % 5) * 15.0,
                "ttft_ms": 38.0 + (i % 4) * 3.0,
                "queue_depth": i % 4,
            },
        )
        assert sim.status_code == 200

        t0 = time.perf_counter()
        metrics_res = client.get("/metrics")
        assert metrics_res.status_code == 200
        scrape_times_ms.append((time.perf_counter() - t0) * 1000.0)

    scrape_times_ms.sort()
    p95_scrape = scrape_times_ms[int(0.95 * len(scrape_times_ms)) - 1]
    avg_scrape = sum(scrape_times_ms) / len(scrape_times_ms)
    slo = client.get("/api/slo-status").json()
    metric_families = sum(1 for line in metrics_res.text.splitlines() if line.startswith("# TYPE "))

    print(f"Prometheus metric families exported: {metric_families}")
    print(f"Simulated requests processed: {exp_mod.state.requests_total} | Decode throughput: {slo['tokens_per_second']} tok/s")
    print(f"Inference p95 latency: {slo['p95_latency_ms']} ms | TTFT: {slo['ttft_ms']} ms | SLO healthy: {slo['slo_healthy']}")
    print(f"/metrics scrape avg latency: {avg_scrape:.2f} ms | p95 scrape latency: {p95_scrape:.2f} ms")


if __name__ == "__main__":
    main()
