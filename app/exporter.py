from __future__ import annotations

from dataclasses import dataclass, field
import math
import psutil
from fastapi import FastAPI, Response
from pydantic import BaseModel, Field

from app.probes import probe_tcp_and_dns


@dataclass
class InferenceMetricsState:
    """In-memory Prometheus metrics state for vLLM/SGLang-style model serving."""

    model_name: str = "llama-3.1-70b-rdu"
    region: str = "ap-south-1"
    requests_total: int = 0
    errors_total: int = 0
    tokens_generated_total: int = 0
    last_tokens_per_sec: float = 185.0
    last_ttft_ms: float = 42.0
    queue_depth: int = 0
    latency_samples_ms: list[float] = field(default_factory=lambda: [38.0, 44.0, 51.0])

    def record(self, tokens: int, latency_ms: float, ttft_ms: float, queue_depth: int, failed: bool = False) -> None:
        self.requests_total += 1
        if failed:
            self.errors_total += 1
        else:
            self.tokens_generated_total += tokens
            sec = max(latency_ms / 1000.0, 0.001)
            self.last_tokens_per_sec = round(tokens / sec, 2)
        self.last_ttft_ms = round(ttft_ms, 2)
        self.queue_depth = queue_depth
        self.latency_samples_ms.append(round(latency_ms, 2))
        if len(self.latency_samples_ms) > 500:
            self.latency_samples_ms = self.latency_samples_ms[-500:]

    def p95_latency_ms(self) -> float:
        ordered = sorted(self.latency_samples_ms)
        idx = min(len(ordered) - 1, max(0, math.ceil(0.95 * len(ordered)) - 1))
        return ordered[idx]

    def error_rate(self) -> float:
        if self.requests_total == 0:
            return 0.0
        return round(self.errors_total / self.requests_total, 4)


class SimulateInferenceRequest(BaseModel):
    tokens: int = Field(default=128, ge=1, le=8192)
    latency_ms: float = Field(default=280.0, gt=0.0, le=60000.0)
    ttft_ms: float = Field(default=45.0, gt=0.0, le=10000.0)
    queue_depth: int = Field(default=2, ge=0, le=1000)
    failed: bool = False


state = InferenceMetricsState()
app = FastAPI(
    title="InferOps Exporter",
    description="Prometheus exporter, Kubernetes health probes, and SLO evaluator for AI inference clusters",
    version="1.0.0",
)


@app.get("/healthz")
def liveness_probe() -> dict[str, str]:
    return {"status": "alive"}


@app.get("/readyz")
def readiness_probe() -> dict[str, object]:
    return {"status": "ready", "model": state.model_name, "region": state.region}


@app.post("/api/simulate-inference")
def simulate_inference(payload: SimulateInferenceRequest) -> dict[str, object]:
    state.record(
        tokens=payload.tokens,
        latency_ms=payload.latency_ms,
        ttft_ms=payload.ttft_ms,
        queue_depth=payload.queue_depth,
        failed=payload.failed,
    )
    return {
        "requests_total": state.requests_total,
        "tokens_per_second": state.last_tokens_per_sec,
        "p95_latency_ms": state.p95_latency_ms(),
        "queue_depth": state.queue_depth,
    }


@app.get("/api/slo-status")
def slo_status() -> dict[str, object]:
    p95 = state.p95_latency_ms()
    err_rate = state.error_rate()
    healthy = p95 <= 500.0 and err_rate <= 0.01 and state.queue_depth <= 25
    return {
        "slo_healthy": healthy,
        "model": state.model_name,
        "region": state.region,
        "p95_latency_ms": p95,
        "ttft_ms": state.last_ttft_ms,
        "tokens_per_second": state.last_tokens_per_sec,
        "error_rate": err_rate,
        "queue_depth": state.queue_depth,
    }


@app.get("/api/network-probe")
def network_probe(host: str = "localhost", port: int = 8000) -> dict[str, object]:
    res = probe_tcp_and_dns(host=host, port=port, timeout_sec=0.3)
    return {
        "target": res.target,
        "dns_resolved": res.dns_resolved,
        "dns_latency_ms": res.dns_latency_ms,
        "tcp_reachable": res.tcp_reachable,
        "tcp_latency_ms": res.tcp_latency_ms,
    }


@app.get("/metrics")
def prometheus_metrics() -> Response:
    cpu = psutil.cpu_percent(interval=None)
    mem = psutil.virtual_memory().percent
    labels = f'model="{state.model_name}",region="{state.region}"'

    lines = [
        "# HELP inferops_requests_total Total inference requests processed",
        "# TYPE inferops_requests_total counter",
        f"inferops_requests_total{{{labels}}} {state.requests_total}",
        "# HELP inferops_errors_total Total failed inference requests",
        "# TYPE inferops_errors_total counter",
        f"inferops_errors_total{{{labels}}} {state.errors_total}",
        "# HELP inferops_tokens_generated_total Total decode tokens emitted",
        "# TYPE inferops_tokens_generated_total counter",
        f"inferops_tokens_generated_total{{{labels}}} {state.tokens_generated_total}",
        "# HELP inferops_tokens_per_second Latest decode throughput in tokens/sec",
        "# TYPE inferops_tokens_per_second gauge",
        f"inferops_tokens_per_second{{{labels}}} {state.last_tokens_per_sec}",
        "# HELP inferops_ttft_ms Latest time-to-first-token in milliseconds",
        "# TYPE inferops_ttft_ms gauge",
        f"inferops_ttft_ms{{{labels}}} {state.last_ttft_ms}",
        "# HELP inferops_p95_latency_ms Rolling p95 inference request latency in milliseconds",
        "# TYPE inferops_p95_latency_ms gauge",
        f"inferops_p95_latency_ms{{{labels}}} {state.p95_latency_ms()}",
        "# HELP inferops_queue_depth Current inference request queue depth",
        "# TYPE inferops_queue_depth gauge",
        f"inferops_queue_depth{{{labels}}} {state.queue_depth}",
        "# HELP inferops_host_cpu_percent Host CPU utilization percentage",
        "# TYPE inferops_host_cpu_percent gauge",
        f"inferops_host_cpu_percent{{{labels}}} {cpu}",
        "# HELP inferops_host_memory_percent Host memory utilization percentage",
        "# TYPE inferops_host_memory_percent gauge",
        f"inferops_host_memory_percent{{{labels}}} {mem}",
    ]
    return Response(content="\n".join(lines) + "\n", media_type="text/plain; version=0.0.4")
