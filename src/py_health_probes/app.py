"""FastAPI liveness and readiness routers."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from .core import ProbeRegistry, disk_probe, sqlite_probe


def default_registry(db_path=":memory:"):
    registry = ProbeRegistry()
    registry.register("database", sqlite_probe(db_path), critical=True)
    registry.register("disk", disk_probe("."), critical=False)
    return registry


def create_app(registry=None):
    registry = registry or default_registry()
    app = FastAPI(title="py-health-probes", version="0.1.0")
    app.state.registry = registry

    @app.get("/health/live")
    async def live():
        return {"status": "alive"}

    @app.get("/health/ready")
    async def ready():
        results = await registry.run()
        critical_ok = all(r.ok for r in results if r.critical)
        payload = {
            "status": "ready" if critical_ok else "not_ready",
            "probes": [r.to_dict() for r in results],
        }
        return JSONResponse(status_code=200 if critical_ok else 503, content=payload)

    @app.get("/health")
    async def health():
        return await ready()

    return app
