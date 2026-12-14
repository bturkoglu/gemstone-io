"""Backend selection: real hardware on the T3 Gemstone O1, a simulated board everywhere else.

Set ``GEMSTONE_MOCK=1`` to force the simulated board (tests, CI, laptops). On Linux the real
backend is used unless the variable is set; on any other OS the simulated board is always used.
"""
from __future__ import annotations

import os
import sys


def mock_enabled() -> bool:
    """True when gemstone talks to the simulated board instead of /dev and /sys."""
    flag = os.environ.get("GEMSTONE_MOCK", "").strip().lower()
    if flag in ("1", "true", "yes", "on"):
        return True
    if flag in ("0", "false", "no", "off"):
        return False
    return not sys.platform.startswith("linux")


class SimBoard:
    """State of the simulated board, shared by every device object in the process."""

    def __init__(self) -> None:
        self.pwm: dict[str, dict[str, int]] = {}
        self.gpio: dict[str, int] = {}

    def reset(self) -> None:
        self.pwm.clear()
        self.gpio.clear()


SIM = SimBoard()
