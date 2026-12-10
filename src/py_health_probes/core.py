"""Composable liveness and readiness probes."""

from __future__ import annotations

import asyncio
import shutil
import sqlite3
import time
from dataclasses import dataclass
from pathlib import Path

import httpx


@dataclass(frozen=True, slots=True)
class ProbeResult:
    name: str
    ok: bool
    critical: bool
    latency_ms: float
    detail: str = ""

    def to_dict(self):
        return {
            "name": self.name,
            "ok": self.ok,
            "critical": self.critical,
            "latency_ms": round(self.latency_ms, 3),
            "detail": self.detail,
        }


class ProbeRegistry:
    def __init__(self):
        self._probes = []

    def register(self, name, check, critical=True, timeout=2.0):
        self._probes.append((name, check, bool(critical), float(timeout)))
        return check

    def decorator(self, name=None, critical=True, timeout=2.0):
        def wrap(fn):
            self.register(name or fn.__name__, fn, critical, timeout)
            return fn

        return wrap

    async def run(self):
        results = []
        for name, check, critical, timeout in self._probes:
            started = time.perf_counter()
            try:
                value = check()
                if asyncio.iscoroutine(value):
                    value = await asyncio.wait_for(value, timeout=timeout)
                detail = str(value or "ok")
                ok = value is not False
            except TimeoutError:
                detail = "timeout"
                ok = False
            except Exception as exc:
                detail = str(exc)
                ok = False
            latency = (time.perf_counter() - started) * 1000
            results.append(ProbeResult(name, ok, critical, latency, detail))
        return results

    @property
    def names(self):
        return [name for name, _, _, _ in self._probes]


def sqlite_probe(path):
    def check():
        conn = sqlite3.connect(path) if path != ":memory:" else sqlite3.connect(":memory:")
        try:
            conn.execute("SELECT 1")
            return "ok"
        finally:
            conn.close()

    return check


def disk_probe(path="."):
    def check():
        free = shutil.disk_usage(path).free
        return f"free_bytes={free}"

    return check


def upstream_probe(url, transport=None, timeout=2.0):
    async def check():
        async with httpx.AsyncClient(transport=transport, timeout=timeout) as client:
            response = await client.get(url)
            return f"status={response.status_code}" if response.status_code < 500 else False

    return check


def memory_probe(path):
    def check():
        data = Path(path).parent
        return f"parent_exists={data.exists()}"

    return check
