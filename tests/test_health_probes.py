import asyncio

import httpx
from fastapi.testclient import TestClient

from py_health_probes import ProbeRegistry, create_app, disk_probe, sqlite_probe, upstream_probe
from py_health_probes.cli import build_parser


def test_registry_pass_and_fail():
    async def scenario():
        registry = ProbeRegistry()
        registry.register("ok", lambda: "fine")
        registry.register("bad", lambda: (_ for _ in ()).throw(ValueError("nope")), critical=True)
        registry.register("warn", lambda: False, critical=False)
        results = await registry.run()
        assert [r.ok for r in results] == [True, False, False]

    asyncio.run(scenario())


def test_timeout_is_failure():
    async def scenario():
        registry = ProbeRegistry()

        async def slow():
            await asyncio.sleep(1)
            return "late"

        registry.register("slow", slow, timeout=0.01)
        results = await registry.run()
        assert results[0].ok is False
        assert results[0].detail == "timeout"

    asyncio.run(scenario())


def test_builtin_probes(tmp_path):
    assert sqlite_probe(":memory:")() == "ok"
    assert "free_bytes=" in disk_probe(tmp_path)()


def test_upstream_probe():
    def handler(request):
        return httpx.Response(200)

    check = upstream_probe("https://upstream.test/health", transport=httpx.MockTransport(handler))
    assert asyncio.run(check()) == "status=200"


def test_api_ready_and_not_ready():
    registry = ProbeRegistry()
    registry.register("app", lambda: "ok")
    with TestClient(create_app(registry)) as client:
        assert client.get("/health/live").json() == {"status": "alive"}
        ready = client.get("/health/ready")
        assert ready.status_code == 200
        assert ready.json()["status"] == "ready"

    bad = ProbeRegistry()
    bad.register("db", lambda: False, critical=True)
    with TestClient(create_app(bad)) as client:
        assert client.get("/health/ready").status_code == 503


def test_cli_defaults():
    args = build_parser().parse_args([])
    assert args.port == 8080
    assert args.db_path == ":memory:"
