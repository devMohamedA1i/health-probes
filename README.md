# py-health-probes

Production `/health/live` and `/health/ready` router checking database, disk, custom checks, and upstream HTTP services.

Built in Python for FastAPI and modern backend engineering—production-ready, async-friendly, and tested offline without external services.

## Problem

Kubernetes and load balancers need distinct liveness and readiness signals. This package separates process liveness from dependency readiness, reports per-probe latency, and fails readiness only when critical checks fail.

## Quickstart

1. Install:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
```

2. Run the demo service:

```bash
py-health-probes --db-path ./app.db --disk-path . --port 8080
```

3. Check readiness:

```bash
curl -s localhost:8080/health/ready
curl -s localhost:8080/health/live
```

## Architecture

`ProbeRegistry` runs sync or async checks with per-probe timeouts and records latency/detail. SQLite, disk, and upstream HTTP probes are built in. `/health/live` is intentionally cheap; `/health/ready` returns 503 when a critical probe fails.

## Usage

```python
from py_health_probes import ProbeRegistry, create_app, upstream_probe

registry = ProbeRegistry()
registry.register("payments", upstream_probe("https://payments.test/health"), critical=True)
app = create_app(registry)
```

CLI flags: `--host`, `--port`, `--db-path`, and `--disk-path`.

## License

Apache-2.0. See [LICENSE](LICENSE).
