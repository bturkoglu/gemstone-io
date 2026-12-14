"""Minimal Linux spidev access through ioctl, with no third-party dependency."""
from __future__ import annotations

import ctypes
import fcntl
import os
import struct

_IOC_WRITE = 1
_SPI_IOC_MAGIC = ord("k")


def _ioc(direction: int, nr: int, size: int) -> int:
    return (direction << 30) | (size << 16) | (_SPI_IOC_MAGIC << 8) | nr


SPI_IOC_WR_MODE = _ioc(_IOC_WRITE, 1, 1)
SPI_IOC_WR_BITS_PER_WORD = _ioc(_IOC_WRITE, 3, 1)
SPI_IOC_WR_MAX_SPEED_HZ = _ioc(_IOC_WRITE, 4, 4)


class _Transfer(ctypes.Structure):
    _fields_ = [
        ("tx_buf", ctypes.c_uint64),
        ("rx_buf", ctypes.c_uint64),
        ("len", ctypes.c_uint32),
        ("speed_hz", ctypes.c_uint32),
        ("delay_usecs", ctypes.c_uint16),
        ("bits_per_word", ctypes.c_uint8),
        ("cs_change", ctypes.c_uint8),
        ("tx_nbits", ctypes.c_uint8),
        ("rx_nbits", ctypes.c_uint8),
        ("word_delay_usecs", ctypes.c_uint8),
        ("pad", ctypes.c_uint8),
    ]


SPI_IOC_MESSAGE_1 = _ioc(_IOC_WRITE, 0, ctypes.sizeof(_Transfer))


class SpiDevice:
    """One spidev node, for example ``/dev/spidev0.3``."""

    def __init__(self, path: str, speed_hz: int, mode: int = 3) -> None:
        self.path = path
        self.speed_hz = speed_hz
        self._fd = os.open(path, os.O_RDWR | os.O_CLOEXEC)
        try:
            fcntl.ioctl(self._fd, SPI_IOC_WR_MODE, struct.pack("B", mode))
            fcntl.ioctl(self._fd, SPI_IOC_WR_BITS_PER_WORD, struct.pack("B", 8))
            fcntl.ioctl(self._fd, SPI_IOC_WR_MAX_SPEED_HZ, struct.pack("I", speed_hz))
        except OSError:
            os.close(self._fd)
            raise

    def transfer(self, tx: bytes) -> bytes:
        n = len(tx)
        txb = ctypes.create_string_buffer(bytes(tx), n)
        rxb = ctypes.create_string_buffer(n)
        t = _Transfer(tx_buf=ctypes.addressof(txb), rx_buf=ctypes.addressof(rxb), len=n,
                      speed_hz=self.speed_hz, bits_per_word=8)
        fcntl.ioctl(self._fd, SPI_IOC_MESSAGE_1, t)
        return rxb.raw

    def close(self) -> None:
        if self._fd >= 0:
            os.close(self._fd)
            self._fd = -1
