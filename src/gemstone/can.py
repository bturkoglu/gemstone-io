"""CAN bus on the T3 Gemstone O1 (SocketCAN), a thin layer over python-can.

Bring the interface up first, for example::

    sudo ip link set can0 up type can bitrate 1000000
"""
from __future__ import annotations

from typing import Any


class CANBus:
    """
    >>> from gemstone import CANBus
    >>> bus = CANBus("can0")
    >>> bus.send(0x123, b"\\x01\\x02")
    >>> msg = bus.recv(timeout=1.0)
    """

    def __init__(self, channel: str = "can0") -> None:
        try:
            import can  # type: ignore
        except ImportError as e:
            raise ImportError("CANBus needs python-can: pip install 'gemstone-io[can]'") from e
        self._can = can
        self.bus = can.Bus(interface="socketcan", channel=channel)

    def send(self, arbitration_id: int, data: bytes, extended: bool = False) -> None:
        self.bus.send(self._can.Message(arbitration_id=arbitration_id, data=data, is_extended_id=extended))

    def recv(self, timeout: float | None = None) -> Any:
        return self.bus.recv(timeout)

    def close(self) -> None:
        self.bus.shutdown()

    def __enter__(self):
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()
