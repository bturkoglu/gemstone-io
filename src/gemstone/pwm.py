"""PWM outputs, servos and ESC-driven motors on the T3 Gemstone O1 (Linux sysfs PWM).

PWM-capable header pins: GPIO12, GPIO16, GPIO18 (ECAP0-2) and GPIO5, GPIO14, GPIO6, GPIO13 (EPWM0/1 A/B).
Each needs its overlay in /boot/uEnv.txt, for example ``pwm-ecap0-gpio12``. The two outputs of one
EPWM unit share one frequency. Writing to sysfs PWM needs root or a udev rule.
"""
from __future__ import annotations

import os
import time

from . import _guardian
from ._backend import SIM, mock_enabled

#: header pin -> (device name of the PWM chip, channel)
PWM_PINS: dict[str, tuple[str, int]] = {
    "GPIO12": ("23100000.pwm", 0),  # ECAP0
    "GPIO16": ("23110000.pwm", 0),  # ECAP1
    "GPIO18": ("23120000.pwm", 0),  # ECAP2
    "GPIO5": ("23000000.pwm", 0),   # EPWM0 A
    "GPIO14": ("23000000.pwm", 1),  # EPWM0 B
    "GPIO6": ("23010000.pwm", 0),   # EPWM1 A
    "GPIO13": ("23010000.pwm", 1),  # EPWM1 B
}

_SYS = "/sys/class/pwm"


def _find_chip(device: str) -> str:
    try:
        names = sorted(os.listdir(_SYS))
    except FileNotFoundError:
        names = []
    for name in names:
        if name.startswith("pwmchip"):
            target = os.path.realpath(os.path.join(_SYS, name, "device"))
            if os.path.basename(target) == device:
                return os.path.join(_SYS, name)
    raise OSError(f"no PWM chip {device}; enable its overlay in /boot/uEnv.txt and reboot")


class PWMOutput:
    """A raw PWM output.

    >>> from gemstone import PWMOutput
    >>> p = PWMOutput("GPIO12", frequency=1000)
    >>> p.duty = 0.25          # 25 %
    >>> p.pulse_us = 1500      # or set the high time directly
    """

    def __init__(self, pin: str, frequency: float = 1000.0, duty: float = 0.0,
                 safe_duty: float | None = 0.0) -> None:
        if pin not in PWM_PINS:
            raise ValueError(f"{pin} has no PWM unit; use one of {', '.join(PWM_PINS)}")
        if not 0 < frequency <= 1e8:
            raise ValueError("frequency must be in (0, 1e8] Hz")
        self.pin = pin
        self.period_ns = int(round(1e9 / frequency))
        self._mock = mock_enabled()
        if self._mock:
            self._dir = f"sim:{pin}"
            SIM.pwm[pin] = {"period": self.period_ns, "duty_cycle": 0, "enable": 1}
        else:
            device, ch = PWM_PINS[pin]
            chip = _find_chip(device)
            self._dir = os.path.join(chip, f"pwm{ch}")
            if not os.path.exists(self._dir):
                try:
                    self._write(os.path.join(chip, "export"), str(ch))
                except OSError as e:
                    if e.errno != 16:  # EBUSY: already exported
                        raise
            for _ in range(100):  # udev may need a moment to fix permissions
                if os.access(os.path.join(self._dir, "duty_cycle"), os.W_OK):
                    break
                time.sleep(0.01)
            self._attr("enable", "0", ignore_einval=True)
            self._attr("duty_cycle", "0")
            self._attr("period", str(self.period_ns))
            self._attr("enable", "1")
        if safe_duty is not None:
            self.set_safe_duty(safe_duty)
        self.duty = duty

    @staticmethod
    def _write(path: str, text: str) -> None:
        with open(path, "w") as f:
            f.write(text)

    def _attr(self, name: str, value: str, ignore_einval: bool = False) -> None:
        try:
            self._write(os.path.join(self._dir, name), value)
        except OSError as e:
            if not (ignore_einval and e.errno == 22):
                raise

    def _set_ns(self, ns: int) -> None:
        ns = max(0, min(self.period_ns, int(ns)))
        if self._mock:
            SIM.pwm[self.pin]["duty_cycle"] = ns
        else:
            self._attr("duty_cycle", str(ns))
        self._ns = ns

    @property
    def duty(self) -> float:
        """Duty cycle, 0.0 to 1.0."""
        return self._ns / self.period_ns

    @duty.setter
    def duty(self, value: float) -> None:
        self._set_ns(round(max(0.0, min(1.0, value)) * self.period_ns))

    @property
    def pulse_us(self) -> float:
        """High time of each period in microseconds."""
        return self._ns / 1000.0

    @pulse_us.setter
    def pulse_us(self, value: float) -> None:
        self._set_ns(round(value * 1000.0))

    def set_safe_duty(self, duty: float) -> None:
        """Duty cycle that a separate guardian process writes when this program ends in any way,
        including Ctrl-C, an exception or ``kill -9``."""
        ns = round(max(0.0, min(1.0, duty)) * self.period_ns)
        if not self._mock:
            _guardian.register(os.path.join(self._dir, "duty_cycle"), str(ns))

    def close(self) -> None:
        pass

    def __enter__(self):
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


class Servo(PWMOutput):
    """A hobby servo at 50 Hz. ``value`` runs from -1 (min_us) to +1 (max_us)."""

    def __init__(self, pin: str, min_us: float = 1000.0, max_us: float = 2000.0, frequency: float = 50.0,
                 value: float = 0.0) -> None:
        self.min_us, self.max_us = min_us, max_us
        mid = (min_us + max_us) / 2
        super().__init__(pin, frequency, safe_duty=mid * 1000 / (1e9 / frequency))
        self.value = value

    @property
    def value(self) -> float:
        mid, half = (self.min_us + self.max_us) / 2, (self.max_us - self.min_us) / 2
        return (self.pulse_us - mid) / half

    @value.setter
    def value(self, v: float) -> None:
        v = max(-1.0, min(1.0, v))
        mid, half = (self.min_us + self.max_us) / 2, (self.max_us - self.min_us) / 2
        self.pulse_us = mid + v * half


class Motor(PWMOutput):
    """A brushless motor through an ESC (standard PWM: 1000 µs idle, 2000 µs full).

    Safety built in:

    * throttle is capped at ``max_throttle`` (default 0.65);
    * every change ramps at ``ramp_per_s`` (default 0.5 per second) unless ``ramp=False``;
    * a guardian process puts the ESC back to idle if the program ends in any way.

    >>> from gemstone import Motor
    >>> m = Motor("GPIO12")
    >>> m.arm()                  # idle pulse until the ESC beeps
    >>> m.throttle = 0.3         # ramps up to 30 %
    >>> m.stop()

    Remove the propeller for first tests. Keep people clear of the rotor.
    """

    def __init__(self, pin: str, idle_us: float = 1000.0, full_us: float = 2000.0, frequency: float = 400.0,
                 max_throttle: float = 0.65, ramp_per_s: float = 0.5) -> None:
        if not 0.0 < max_throttle <= 1.0:
            raise ValueError("max_throttle must be in (0, 1]")
        self.idle_us, self.full_us = idle_us, full_us
        self.max_throttle, self.ramp_per_s = max_throttle, ramp_per_s
        super().__init__(pin, frequency, safe_duty=idle_us * 1000 / (1e9 / frequency))
        self._throttle = 0.0
        self.pulse_us = idle_us

    def arm(self, wait_s: float = 3.0) -> None:
        """Send the idle pulse for `wait_s` seconds so the ESC can arm."""
        self._apply(0.0)
        time.sleep(wait_s)

    def _apply(self, t: float) -> None:
        self._throttle = t
        self.pulse_us = self.idle_us + t * (self.full_us - self.idle_us)

    @property
    def throttle(self) -> float:
        return self._throttle

    @throttle.setter
    def throttle(self, value: float) -> None:
        self.set_throttle(value)

    def set_throttle(self, value: float, ramp: bool = True) -> None:
        """Go to `value` (0-1, capped at max_throttle), ramping unless ``ramp=False``."""
        target = max(0.0, min(self.max_throttle, value))
        if not ramp or self.ramp_per_s <= 0:
            self._apply(target)
            return
        step_s = 0.01
        step = self.ramp_per_s * step_s
        while abs(self._throttle - target) > 1e-9:
            d = max(-step, min(step, target - self._throttle))
            self._apply(self._throttle + d)
            time.sleep(step_s)

    def stop(self) -> None:
        """Back to idle at once (no ramp)."""
        self._apply(0.0)

    def close(self) -> None:
        self.stop()
