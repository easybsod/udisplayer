"""Lightweight Linux per-process telemetry; unavailable counters stay unknown."""
from pathlib import Path
import os
import re


def process_sample(pid: int, proc: Path = Path("/proc")) -> dict | None:
    root = proc / str(pid)
    try:
        # comm may contain spaces and parentheses; the remaining fields
        # begin at field 3 (state).
        stat = (root / "stat").read_text().rsplit(")", 1)[1].split()
        cpu_s = (int(stat[11]) + int(stat[12])) / os.sysconf("SC_CLK_TCK")
        rss = int(stat[21]) * os.sysconf("SC_PAGE_SIZE") // 1024
    except (OSError, ValueError, IndexError):
        return None
    clients = {}
    try:
        for fd in (root / "fdinfo").iterdir():
            try:
                data = fd.read_text()
            except OSError:
                continue
            driver = re.search(r"^drm-driver:\s*(\S+)", data, re.M)
            client = re.search(r"^drm-client-id:\s*(\d+)", data, re.M)
            if not driver or not client:
                continue
            device = re.search(r"^drm-pdev:\s*(\S+)", data, re.M)
            key = (driver[1], device[1] if device else "", client[1])
            counters = clients.setdefault(key, {})
            for engine, value in re.findall(r"^drm-engine-([\w-]+):\s*(\d+)\s+ns\s*$", data, re.M):
                counters[engine] = max(counters.get(engine, 0), int(value))
    except OSError:
        pass
    gpu = {}
    for counters in clients.values():
        for engine, value in counters.items():
            gpu[engine] = gpu.get(engine, 0) + value
    return {"cpu_s": cpu_s, "rss_kib": rss, "gpu_ns": gpu or None}
