"""CLI for py-health-probes."""

from __future__ import annotations

import argparse

import uvicorn

from . import __version__
from .app import create_app, default_registry
from .core import disk_probe, sqlite_probe


def build_parser():
    p = argparse.ArgumentParser(
        prog="py-health-probes",
        description="Run liveness and readiness probes for a service.",
    )
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8080)
    p.add_argument("--db-path", default=":memory:")
    p.add_argument("--disk-path", default=".")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    registry = default_registry(args.db_path)
    # Replace disk probe path by rebuilding a small registry.
    from .core import ProbeRegistry

    registry = ProbeRegistry()
    registry.register("database", sqlite_probe(args.db_path), critical=True)
    registry.register("disk", disk_probe(args.disk_path), critical=False)
    uvicorn.run(create_app(registry), host=args.host, port=args.port)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
