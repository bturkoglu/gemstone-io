"""Digital inputs and outputs (LED, Button) on the T3 Gemstone O1 through libgpiod.

Lines are found by name (for example ``"GPIO17"``), because gpiochip numbers change between kernels.
Needs the libgpiod Python bindings, v1 or v2 (``sudo apt install python3-libgpiod`` on the board).
"""
from __future__ import annotations

import time

from ._backend import SIM, mock_enabled

CONSUMER = "gemstone-io"


class _Line:
    def __init__(self, name: str, output: bool, value: int = 0) -> None:
        self.name = name
        self._mock = mock_enabled()
        if self._mock:
            SIM.gpio[name] = value if output else SIM.gpio.get(name, 0)
            return
        try:
            import gpiod  # type: ignore
        except ImportError as e:
            raise ImportError("GPIO needs the libgpiod Python bindings: sudo apt install python3-libgpiod") from e
        self._gpiod = gpiod
        if hasattr(gpiod, "find_line"):  # libgpiod 1.x
            line = gpiod.find_line(name)
            if line is None:
                raise OSError(f"no GPIO line named {name!r} (see `gpioinfo`)")
            kind = gpiod.LINE_REQ_DIR_OUT if output else gpiod.LINE_REQ_DIR_IN
            line.request(consumer=CONSUMER, type=kind, default_vals=[value] if output else None)
            self._v1 = line
        else:  # libgpiod 2.x
            from gpiod.line import Direction, Value  # type: ignore

            for chip_path in sorted(p for p in __import__("glob").glob("/dev/gpiochip*")):
                with gpiod.Chip(chip_path) as chip:
                    try:
                        offset = chip.line_offset_from_id(name)
                    except (OSError, ValueError):
                        continue
                break
            else:
                raise OSError(f"no GPIO line named {name!r} (see `gpioinfo`)")
            settings = gpiod.LineSettings(direction=Direction.OUTPUT if output else Direction.INPUT,
                                          output_value=Value.ACTIVE if value else Value.INACTIVE)
            self._v2 = gpiod.request_lines(chip_path, consumer=CONSUMER, config={offset: settings})
            self._offset, self._Value = offset, Value

    def get(self) -> int:
        if self._mock:
            return SIM.gpio.get(self.name, 0)
        if hasattr(self, "_v1"):
            return self._v1.get_value()
        return 1 if self._v2.get_value(self._offset) == self._Value.ACTIVE else 0

    def set(self, value: int) -> None:
        if self._mock:
            SIM.gpio[self.name] = 1 if value else 0
        elif hasattr(self, "_v1"):
            self._v1.set_value(1 if value else 0)
        else:
            self._v2.set_value(self._offset, self._Value.ACTIVE if value else self._Value.INACTIVE)

    def close(self) -> None:
        if not self._mock:
            if hasattr(self, "_v1"):
                self._v1.release()
            else:
                self._v2.release()


class DigitalOutput:
    """A digital output pin."""

    def __init__(self, pin: str, initial: bool = False) -> None:
        self._line = _Line(pin, output=True, value=int(initial))

    @property
    def value(self) -> bool:
        return bool(self._line.get())

    @value.setter
    def value(self, v: bool) -> None:
        self._line.set(int(bool(v)))

    def on(self) -> None:
        self.value = True

    def off(self) -> None:
        self.value = False

    def toggle(self) -> None:
        self.value = not self.value

    def close(self) -> None:
        self._line.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


class LED(DigitalOutput):
    """An LED on a header pin.

    >>> from gemstone import LED
    >>> led = LED("GPIO17")
    >>> led.blink(times=3)
    """

    def blink(self, on_s: float = 0.5, off_s: float = 0.5, times: int = 1) -> None:
        for _ in range(times):
            self.on()
            time.sleep(on_s)
            self.off()
            time.sleep(off_s)


class DigitalInput:
    """A digital input pin."""

    def __init__(self, pin: str) -> None:
        self._line = _Line(pin, output=False)

    @property
    def value(self) -> bool:
        return bool(self._line.get())

    def close(self) -> None:
        self._line.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()


class Button(DigitalInput):
    """A push button. ``active_low=True`` when it pulls the pin to ground."""

    def __init__(self, pin: str, active_low: bool = True) -> None:
        super().__init__(pin)
        self.active_low = active_low

    @property
    def is_pressed(self) -> bool:
        return self.value != self.active_low

    def wait_for_press(self, timeout: float | None = None, poll_s: float = 0.01) -> bool:
        end = None if timeout is None else time.monotonic() + timeout
        while end is None or time.monotonic() < end:
            if self.is_pressed:
                return True
            time.sleep(poll_s)
        return False
