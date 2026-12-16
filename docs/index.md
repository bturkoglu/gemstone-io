# gemstone-io: Python library for the T3 Gemstone O1 (TI AM67A)

[![PyPI](https://img.shields.io/pypi/v/gemstone-io.svg)](https://pypi.org/project/gemstone-io/)
[![tests](https://github.com/bturkoglu/gemstone-io/actions/workflows/ci.yml/badge.svg)](https://github.com/bturkoglu/gemstone-io/actions/workflows/ci.yml)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25286213.svg)](https://doi.org/10.5281/zenodo.25286213)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://github.com/bturkoglu/gemstone-io/blob/main/LICENSE)

gemstone-io gives Python access to the hardware of the T3 Gemstone O1 board (TI AM67A / J722S): the on-board ICM-20948
IMU, PWM outputs, servos, ESCs and brushless motors, GPIO, the CAN bus, and ONNX models on the C7x/MMA accelerator
through TIDL. It is meant to feel like gpiozero on a Raspberry Pi.

```python
from gemstone import IMU, Motor

imu = IMU()
print(imu.read().az)        # about 9.8 m/s² with the board flat

m = Motor("GPIO12")         # ESC signal on GPIO12
m.arm()
m.throttle = 0.3
m.stop()
```

Version 0.1 was tested on a T3 Gemstone O1 on 16 December 2026: the IMU at 1135 Hz, PWM on four motor channels, the
safe stop after `kill -9`, and a motor on an X500 frame with the propeller on
([test record](board-tests/2026-12-16_o1.md)). GPIO, CAN and `Model` have not been run on the board yet. The IMU,
PWM and safe-stop code comes from the
[T3 Gemstone O1 Target for Simulink](https://github.com/bturkoglu/t3-gemstone-o1-simulink).

## Install

On the board (Ubuntu 22.04 image from T3):

```bash
pip install gemstone-io
sudo apt install python3-libgpiod    # only for LED, Button and the other GPIO classes
pip install "gemstone-io[can]"       # only for the CAN bus
```

The core library has no dependencies. `Model` uses the ONNX Runtime with the TIDL provider from T3's
`t3-gem-o1-edgeai` package.

On a laptop or in CI the library uses a simulated board, so code can be written and tested before the board arrives.
Set `GEMSTONE_MOCK=1` to force this on Linux.

To check the board:

```bash
gemstone info        # kernel, PREEMPT_RT, memory, IMU, PWM chips, CAN interfaces
gemstone imu 2       # read the IMU for two seconds
```

## IMU

```python
from gemstone import IMU

with IMU(accel_range_g=8, gyro_range_dps=1000) as imu:
    for s in imu.stream(seconds=1.0):      # every new sample, about 1125 per second
        print(s.t, s.accel, s.gyro, s.temp_c)
```

Acceleration is in m/s², angular rate in rad/s, temperature in °C. The IMU is the ICM-20948 on `/dev/spidev0.3`.

## ESCs and brushless motors

```python
from gemstone import Motor

m = Motor("GPIO12", max_throttle=0.5)     # 400 Hz, 1000-2000 µs
m.arm()
m.throttle = 0.25
```

Throttle is capped (`max_throttle`, default 0.65) and changes are ramped (`ramp_per_s`). A small separate process sets
every ESC back to idle when the program ends, whether it exits normally, raises an exception, gets Ctrl-C, crashes or
is killed with `kill -9`. Take the propellers off for the first tests.

## Servos and PWM

```python
from gemstone import Servo, PWMOutput

s = Servo("GPIO16")       # 50 Hz, 1000-2000 µs
s.value = 0.5             # -1 ... +1

p = PWMOutput("GPIO18", frequency=20_000)
p.duty = 0.4
```

PWM pins are GPIO12, GPIO16, GPIO18 (ECAP0-2), GPIO5, GPIO14 (EPWM0 A/B) and GPIO6, GPIO13 (EPWM1 A/B). Each needs its
overlay in `/boot/uEnv.txt`, for example `pwm-ecap0-gpio12`. The two outputs of one EPWM unit share one frequency.

## GPIO

```python
from gemstone import LED, Button

led = LED("GPIO17")
led.blink(times=3)
print(Button("GPIO27").is_pressed)
```

## Neural networks on the C7x accelerator (TIDL)

```python
import numpy as np
from gemstone import Model

m = Model("mobilenet_v2.onnx", artifacts="tidl_artifacts/")   # compiled with TI edgeai-tidl-tools
y = m.run(np.zeros((1, 3, 224, 224), np.float32))
print(m.on_accelerator, m.benchmark(np.zeros((1, 3, 224, 224), np.float32)))
```

Without compiled artifacts the model runs on the four Cortex-A53 cores.

## CAN bus

```python
from gemstone import CANBus

with CANBus("can0") as bus:          # after: sudo ip link set can0 up type can bitrate 1000000
    bus.send(0x123, b"\x01\x02")
    print(bus.recv(timeout=1.0))
```

## Notes

**Root.** The IMU works without root on the T3 image, because the `gemstone` user is in the `spi` group. PWM writes to
`/sys/class/pwm`, so run those scripts with `sudo` or add a udev rule.

**Timing.** Python is not hard real-time. In the board test the longest gap between two IMU samples was 4.6 ms against
a 0.89 ms period. For 1 kHz control loops with bounded latency, use C or the Simulink target. gemstone-io is for
prototypes, data logging, teaching and AI pipelines.

**The board.** The T3 Gemstone O1 is an open-hardware board from the T3 Foundation (Türkiye), built on the TI AM67A:
four Cortex-A53 cores, two C7x DSP + MMA accelerators (about 4 TOPS), the ICM-20948 IMU, CAN, PWM and a Raspberry Pi
style header. It runs Ubuntu 22.04 with a PREEMPT_RT kernel.

**MATLAB and Simulink.** See the
[T3 Gemstone O1 Target for Simulink](https://github.com/bturkoglu/t3-gemstone-o1-simulink)
([Zenodo](https://doi.org/10.5281/zenodo.25071471),
[File Exchange](https://www.mathworks.com/matlabcentral/fileexchange/185442-t3-gemstone-o1-target-for-simulink)).

Board facts and rules for code assistants are in [`AGENTS.md`](https://github.com/bturkoglu/gemstone-io/blob/main/AGENTS.md); a short summary is in [`llms.txt`](https://github.com/bturkoglu/gemstone-io/blob/main/llms.txt).
More: the [FAQ](faq.md), [quick start](quickstart.md) and the
[T3 Gemstone documentation](https://docs.t3gemstone.org).

## Türkçe

gemstone-io, T3 Gemstone O1 kartı için bir Python kütüphanesi. Kart üzerindeki IMU'yu okumak, PWM, servo ve ESC ile
motor sürmek, GPIO ve CAN hattını kullanmak ve ONNX modellerini C7x hızlandırıcısında (TIDL) çalıştırmak birkaç satır
kod tutuyor. TEKNOFEST takımları, öğrenciler ve araştırmacılar düşünülerek yazıldı. Kurulum: `pip install gemstone-io`.

## Citing

If you use gemstone-io in published work, please cite it:

> Türkoğlu, B. (2026). *gemstone-io: Python library for the T3 Gemstone O1 (TI AM67A)*. Zenodo.
> https://doi.org/10.5281/zenodo.25286213

This DOI always points to the latest version; [`CITATION.cff`](https://github.com/bturkoglu/gemstone-io/blob/main/CITATION.cff) has the details.

## License

MIT. Written from scratch; no TI or T3 code is included.
