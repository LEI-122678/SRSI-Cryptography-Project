"""Collect new measurements, with private runtime kept separate from public data."""
import argparse
import ctypes
import json
import os
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter_ns
from uuid import uuid4

from fixtures import ROOT
import cryptography
import pytest
from cryptography.hazmat.backends.openssl.backend import backend

import performance
import security

EXPERIMENTS = ROOT / "experiments"


def environment() -> dict:
    class Memory(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
            (name, ctypes.c_ulonglong) for name in (
                "total", "available", "page_total", "page_available", "virtual_total", "virtual_available", "extended",
            )
        ]

    processor, ram = platform.processor(), None
    if os.name == "nt":
        import winreg

        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
            processor = winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
        memory = Memory()
        memory.length = ctypes.sizeof(memory)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory)):
            ram = memory.total
    elif hasattr(os, "sysconf"):
        ram = os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE")
    return {
        "system": platform.platform(), "python": platform.python_version(),
        "cryptography": cryptography.__version__, "pytest": pytest.__version__,
        "openssl_backend": backend.openssl_version_text(), "cpu": processor,
        "logical_cpus": os.cpu_count(), "ram_bytes": ram,
        "network": "IPv4 127.0.0.1 TCP; dynamic local ports",
        "conditions": "Single campaign, alternating versions; no CPU affinity or external traffic.",
        "timer": "perf_counter_ns",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", choices=("all", "performance", "security", "micro", "tcp"), default="all")
    opts = parser.parse_args()
    name = f"run-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-{uuid4().hex[:8]}"
    public = EXPERIMENTS / "results/raw" / name
    runtime = EXPERIMENTS / "runtime" / name
    for folder in (public, runtime):
        folder.mkdir(parents=True, exist_ok=False)
    print(name, flush=True)
    (public / "environment.json").write_text(json.dumps(environment(), indent=2) + "\n", encoding="utf-8")
    (public / "command.json").write_text(json.dumps(
        ["python", "experiments/scripts/campaign.py", *sys.argv[1:]], indent=2,
    ) + "\n", encoding="utf-8")
    start = perf_counter_ns()
    try:
        if opts.only in ("all", "security"):
            security.run(public / "security.csv", runtime)
        if opts.only != "security":
            performance.run(public / "performance.csv", runtime, opts.only if opts.only in ("micro", "tcp") else "all")
    except Exception as exc:
        (public / "status.json").write_text(
            json.dumps({"completed": False, "error_class": type(exc).__name__}) + "\n", encoding="utf-8",
        )
        raise
    (public / "status.json").write_text(
        json.dumps({"completed": True, "elapsed_ns": perf_counter_ns() - start}) + "\n", encoding="utf-8",
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
