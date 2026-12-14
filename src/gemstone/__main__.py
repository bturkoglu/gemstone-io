"""Command line: ``python -m gemstone info`` or ``python -m gemstone imu [seconds]``."""
from __future__ import annotations

import json
import sys


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    cmd = args[0] if args else "info"
    if cmd == "info":
        from .board import info

        print(json.dumps(info(), indent=2))
        return 0
    if cmd == "imu":
        from .imu import IMU

        seconds = float(args[1]) if len(args) > 1 else 1.0
        n = 0
        with IMU() as imu:
            for s in imu.stream(seconds):
                n += 1
                if n % 100 == 1:
                    print(f"a=({s.ax:+.2f},{s.ay:+.2f},{s.az:+.2f}) m/s2  g=({s.gx:+.3f},{s.gy:+.3f},{s.gz:+.3f}) rad/s"
                          f"  {s.temp_c:.1f} C")
        print(f"{n} samples in {seconds:g} s ({n / seconds:.0f} Hz)")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
