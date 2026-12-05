# InferOps — Kubernetes AI Inference Observability & IaC Automation

Cloud platform observability, infrastructure-as-code, and GitOps starter suite for distributed AI model-serving clusters.

## Architecture
- **Python Prometheus Exporter & Probes (`app/exporter.py`, `app/probes.py`):** Exposes vLLM/SGLang-style inference telemetry (`tokens/sec`, `TTFT`, `p95 latency`, `queue depth`), host CPU/memory metrics, Kubernetes `/healthz` & `/readyz` probes, and TCP/IP + DNS endpoint checks.
- **Infrastructure as Code (`infra/terraform/`, `infra/ansible/`):** Multi-AZ AWS VPC + EKS subnet provisioning + S3 metrics archive bucket in Terraform, plus Linux sysctl TCP/IP & `node_exporter` node bootstrap in Ansible.
- **Kubernetes, ArgoCD & Monitoring (`k8s/`, `monitoring/`):** Production Deployment + `ServiceMonitor`, ArgoCD GitOps `Application`, Prometheus SLO alerting rules, and Grafana dashboard JSON.
- **CI/CD (`ci.yml`):** Automated YAML validation (K8s, Prometheus, Ansible), `pytest` verification, and scrape benchmark on every push/PR.

## Quickstart
```powershell
cd C:\Users\shaya\.gemini\antigravity\scratch\inferops-sambanova
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -v
.\.venv\Scripts\python.exe -m app.benchmark
.\.venv\Scripts\python.exe -m uvicorn app.exporter:app --reload
```
