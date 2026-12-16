"""The on-board ICM-20948 IMU of the T3 Gemstone O1 (accelerometer, gyroscope, temperature).

Register-level driver over spidev (SPI mode 3, ``/dev/spidev0.3``), ported from the MIT-licensed
C driver of the T3 Gemstone O1 Target for Simulink. Polled reads, no FIFO, no magnetometer.
"""
from __future__ import annotations

import math
import random
import time
from dataclasses import dataclass
from typing import Iterator

from ._backend import mock_enabled

G0 = 9.80665
_ACC_LSB_PER_G = (16384.0, 8192.0, 4096.0, 2048.0)
_GYRO_LSB_PER_DPS = (131.0, 65.5, 32.8, 16.4)
ACCEL_RANGES_G = (2, 4, 8, 16)
GYRO_RANGES_DPS = (250, 500, 1000, 2000)

# bank 0
_WHO_AM_I, _USER_CTRL, _PWR_MGMT_1, _PWR_MGMT_2, _ACCEL_XOUT_H = 0x00, 0x03, 0x06, 0x07, 0x2D
_INT_ENABLE_1, _INT_STATUS_1 = 0x11, 0x1A
# bank 2
_GYRO_SMPLRT_DIV, _GYRO_CONFIG_1, _ODR_ALIGN_EN = 0x00, 0x01, 0x09
_ACCEL_SMPLRT_DIV_1, _ACCEL_SMPLRT_DIV_2, _ACCEL_CONFIG = 0x10, 0x11, 0x14
_REG_BANK_SEL = 0x7F
_WHO_AM_I_VALUE = 0xEA


@dataclass(frozen=True)
class ImuSample:
    """One IMU reading. Acceleration in m/s², angular rate in rad/s, temperature in °C."""

    t: float  # time.monotonic() at the read, seconds
    ax: float
    ay: float
    az: float
    gx: float
    gy: float
    gz: float
    temp_c: float

    @property
    def accel(self) -> tuple[float, float, float]:
        return (self.ax, self.ay, self.az)

    @property
    def gyro(self) -> tuple[float, float, float]:
        return (self.gx, self.gy, self.gz)


def _cfg(dlpf: int | None, fs_sel: int) -> int:
    if dlpf is None:
        return (fs_sel & 3) << 1  # FCHOICE = 0: low-pass filter bypassed
    return ((dlpf & 7) << 3) | ((fs_sel & 3) << 1) | 1


class IMU:
    """The on-board IMU.

    >>> from gemstone import IMU
    >>> imu = IMU()                 # ±4 g, ±500 °/s, about 1.1 kHz
    >>> s = imu.read()
    >>> print(s.az)                 # about 9.8 when the board lies flat

    Args:
        accel_range_g: 2, 4, 8 or 16.
        gyro_range_dps: 250, 500, 1000 or 2000.
        rate_div: output data rate = 1125 Hz / (1 + rate_div). Applies only while the low-pass filters are on.
        accel_dlpf, gyro_dlpf: low-pass filter setting 0-7 (default 7, the setting used for the X500 vibration
            recordings), or None to bypass the filter; then the chip runs at its fixed rates (accelerometer
            4.5 kHz, gyroscope 9 kHz) and rate_div is ignored.
        device: spidev node of the IMU.
        spi_hz: SPI clock.
    """

    def __init__(self, accel_range_g: int = 4, gyro_range_dps: int = 500, rate_div: int = 0,
                 accel_dlpf: int | None = 7, gyro_dlpf: int | None = 7,
                 device: str = "/dev/spidev0.3", spi_hz: int = 7_000_000) -> None:
        if accel_range_g not in ACCEL_RANGES_G:
            raise ValueError(f"accel_range_g must be one of {ACCEL_RANGES_G}")
        if gyro_range_dps not in GYRO_RANGES_DPS:
            raise ValueError(f"gyro_range_dps must be one of {GYRO_RANGES_DPS}")
        if not 0 <= rate_div <= 255:
            raise ValueError("rate_div must be 0-255")
        for d in (accel_dlpf, gyro_dlpf):
            if d is not None and not 0 <= d <= 7:
                raise ValueError("dlpf must be 0-7 or None")
        afs, gfs = ACCEL_RANGES_G.index(accel_range_g), GYRO_RANGES_DPS.index(gyro_range_dps)
        bypass = accel_dlpf is None or gyro_dlpf is None
        self.rate_hz = 4500.0 if bypass else 1125.0 / (1 + rate_div)
        self._acc_scale = G0 / _ACC_LSB_PER_G[afs]
        self._gyro_scale = math.radians(1.0) / _GYRO_LSB_PER_DPS[gfs]
        self._mock = mock_enabled()
        self._spi = None
        if self._mock:
            self._rng = random.Random(0)
            return
        from ._spi import SpiDevice

        self._spi = SpiDevice(device, spi_hz, mode=3)
        try:
            self._setup(afs, gfs, rate_div, accel_dlpf, gyro_dlpf)
        except Exception:
            self._spi.close()
            raise

    # register access ---------------------------------------------------------------------------
    def _write(self, reg: int, value: int) -> None:
        self._spi.transfer(bytes((reg & 0x7F, value & 0xFF)))

    def _read(self, reg: int, n: int) -> bytes:
        return self._spi.transfer(bytes((0x80 | reg,)) + bytes(n))[1:]

    def _bank(self, bank: int) -> None:
        self._write(_REG_BANK_SEL, (bank & 3) << 4)

    def _write_check(self, reg: int, value: int) -> None:
        self._write(reg, value)
        back = self._read(reg, 1)[0]
        if back != value:
            raise OSError(f"ICM-20948 register 0x{reg:02X} reads 0x{back:02X} after writing 0x{value:02X}")

    def _setup(self, afs: int, gfs: int, rate_div: int, adlpf: int | None, gdlpf: int | None) -> None:
        self._bank(0)
        who = self._read(_WHO_AM_I, 1)[0]
        if who != _WHO_AM_I_VALUE:
            raise OSError(f"no ICM-20948 on {self._spi.path}: WHO_AM_I is 0x{who:02X}, expected 0xEA")
        self._write(_PWR_MGMT_1, 0x80)  # reset
        time.sleep(0.1)
        self._bank(0)
        self._write(_USER_CTRL, 0x10)  # SPI only
        self._write(_PWR_MGMT_1, 0x01)  # wake, best clock
        time.sleep(0.02)
        self._write(_PWR_MGMT_2, 0x00)  # all axes on
        self._bank(2)
        self._write_check(_GYRO_SMPLRT_DIV, rate_div)
        self._write_check(_GYRO_CONFIG_1, _cfg(gdlpf, gfs))
        self._write_check(_ACCEL_SMPLRT_DIV_1, 0)
        self._write_check(_ACCEL_SMPLRT_DIV_2, rate_div)
        self._write_check(_ACCEL_CONFIG, _cfg(adlpf, afs))
        self._write(_ODR_ALIGN_EN, 0x01)
        self._bank(0)
        self._write(_INT_ENABLE_1, 0x01)  # raw-data-ready flag, polled by stream()
        time.sleep(0.05)

    # public API --------------------------------------------------------------------------------
    def read(self) -> ImuSample:
        """Read the latest sample now (does not wait for a new one)."""
        t = time.monotonic()
        if self._mock:
            r = self._rng.gauss
            return ImuSample(t, r(0, 0.02), r(0, 0.02), G0 + r(0, 0.02), r(0, 0.001), r(0, 0.001),
                             r(0, 0.001), 30.0)
        b = self._read(_ACCEL_XOUT_H, 14)
        v = [int.from_bytes(b[i:i + 2], "big", signed=True) for i in range(0, 14, 2)]
        a, g = self._acc_scale, self._gyro_scale
        return ImuSample(t, v[0] * a, v[1] * a, v[2] * a, v[3] * g, v[4] * g, v[5] * g, v[6] / 333.87 + 21.0)

    def data_ready(self) -> bool:
        """True once per new sample (reading the flag clears it)."""
        if self._mock:
            return True
        return bool(self._read(_INT_STATUS_1, 1)[0] & 0x01)

    def stream(self, seconds: float | None = None) -> Iterator[ImuSample]:
        """Yield every new sample at the output data rate, for `seconds` or forever.

        Busy-polls the data-ready flag, so one CPU core stays busy while it runs.
        """
        end = None if seconds is None else time.monotonic() + seconds
        period = 1.0 / self.rate_hz
        while end is None or time.monotonic() < end:
            if self._mock:
                time.sleep(period)
                yield self.read()
            elif self.data_ready():
                yield self.read()

    def close(self) -> None:
        if self._spi is not None:
            self._spi.close()
            self._spi = None

    def __enter__(self) -> "IMU":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()
