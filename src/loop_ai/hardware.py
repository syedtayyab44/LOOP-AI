from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


def _memory_bytes() -> int | None:
    try:
        import psutil  # type: ignore[import-not-found]
        return int(psutil.virtual_memory().total)
    except ImportError:
        pass
    if sys.platform.startswith("linux"):
        try:
            for line in Path("/proc/meminfo").read_text(encoding="utf-8").splitlines():
                if line.startswith("MemTotal:"):
                    return int(line.split()[1]) * 1024
        except (OSError, ValueError, IndexError):
            return None
    if os.name == "nt":
        try:
            import ctypes
            class MemoryStatus(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]
            status = MemoryStatus()
            status.dwLength = ctypes.sizeof(status)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                return int(status.ullTotalPhys)
        except (AttributeError, OSError):
            return None
    return None


def _nvidia_gpu() -> dict[str, Any] | None:
    executable = shutil.which("nvidia-smi")
    if not executable:
        return None
    try:
        result = subprocess.run(
            [executable, "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=3, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0 or not result.stdout.strip():
        return None
    fields = result.stdout.strip().splitlines()[0].split(",")
    return {
        "vendor": "NVIDIA",
        "name": fields[0].strip(),
        "memory_mib": int(fields[1].strip()) if len(fields) > 1 and fields[1].strip().isdigit() else None,
        "driver": fields[2].strip() if len(fields) > 2 else None,
    }


def hardware_snapshot(project_path: str | Path = ".") -> dict[str, Any]:
    root = Path(project_path).resolve()
    android_api = getattr(sys, "getandroidapilevel", None)
    try:
        disk_free = shutil.disk_usage(root).free
    except OSError:
        disk_free = None
    snapshot: dict[str, Any] = {
        "platform": platform.platform(),
        "system": "Android" if callable(android_api) else platform.system(),
        "machine": platform.machine(),
        "python": platform.python_version(),
        "cpu_logical_cores": os.cpu_count(),
        "memory_total_bytes": _memory_bytes(),
        "disk_free_bytes": disk_free,
        "gpu": _nvidia_gpu(),
        "battery_percent": None,
        "battery_plugged": None,
        "detection_notes": [],
    }
    try:
        import psutil  # type: ignore[import-not-found]
        battery = psutil.sensors_battery()
        if battery is not None:
            snapshot["battery_percent"] = round(float(battery.percent), 1)
            snapshot["battery_plugged"] = battery.power_plugged
    except (ImportError, AttributeError, OSError):
        snapshot["detection_notes"].append(
            "Battery status unavailable; install optional psutil where supported."
        )
    if snapshot["gpu"] is None:
        snapshot["detection_notes"].append(
            "No NVIDIA GPU detected through nvidia-smi; other GPU vendors are not yet enumerated."
        )
    return snapshot


def recommended_profile(snapshot: dict[str, Any]) -> str:
    memory = snapshot.get("memory_total_bytes")
    cores = snapshot.get("cpu_logical_cores") or 1
    if memory is None:
        return "conservative"
    gib = memory / (1024**3)
    if gib < 4 or cores <= 2:
        return "mobile_or_low_resource"
    if gib < 8 or cores <= 4:
        return "balanced"
    return "high_throughput"
