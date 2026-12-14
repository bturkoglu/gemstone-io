"""Facts about the board this program runs on."""
from __future__ import annotations

import os
import platform

from ._backend import mock_enabled


def _read(path: str) -> str | None:
    try:
        with open(path) as f:
            return f.read().strip("\x00\n ")
    except OSError:
        return None


def info() -> dict[str, object]:
    """Model, kernel, real-time patch, memory and the IMU/PWM/CAN devices present."""
    if mock_enabled():
        return {"model": "simulated T3 Gemstone O1", "mock": True}
    meminfo = _read("/proc/meminfo") or ""
    mem_kb = next((int(l.split()[1]) for l in meminfo.splitlines() if l.startswith("MemTotal")), 0)
    rt = _read("/sys/kernel/realtime") == "1" or "PREEMPT_RT" in platform.version()
    pwm = sorted(os.path.basename(os.path.realpath(f"/sys/class/pwm/{c}/device"))
                 for c in (os.listdir("/sys/class/pwm") if os.path.isdir("/sys/class/pwm") else []))
    nets = os.listdir("/sys/class/net") if os.path.isdir("/sys/class/net") else []
    return {
        "model": _read("/proc/device-tree/model"),
        "kernel": platform.release(),
        "preempt_rt": rt,
        "memory_mb": mem_kb // 1024,
        "cpus": os.cpu_count(),
        "imu_spidev": os.path.exists("/dev/spidev0.3"),
        "pwm_chips": pwm,
        "can": sorted(n for n in nets if n.startswith("can")),
        "mock": False,
    }


def is_t3_gemstone_o1() -> bool:
    model = (_read("/proc/device-tree/model") or "").lower()
    return "gemstone" in model or "t3-gem-o1" in model
