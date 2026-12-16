# gemstone-io: Python library for the T3 Gemstone O1 (TI AM67A)

[![PyPI](https://img.shields.io/pypi/v/gemstone-io.svg)](https://pypi.org/project/gemstone-io/)
[![tests](https://github.com/bturkoglu/gemstone-io/actions/workflows/ci.yml/badge.svg)](https://github.com/bturkoglu/gemstone-io/actions/workflows/ci.yml)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25286213.svg)](https://doi.org/10.5281/zenodo.25286213)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**gemstone-io** is a simple Python library for the **T3 Gemstone O1** development board (TI AM67A / J722S). With it you
can read the on-board **IMU**, drive **PWM** outputs, **servos** and **ESC motors**, switch **GPIO** pins, use the
**CAN** bus and run **ONNX models on the C7x/MMA AI accelerator (TIDL)**, each in a few lines of code. Think
`gpiozero` for the T3 Gemstone O1.

```python
from gemstone import IMU, Motor

imu = IMU()                 # on-board ICM-20948, about 1.1 kHz
print(imu.read().az)        # 9.8 m/s² when the board lies flat

m = Motor("GPIO12")         # ESC on header pin GPIO12
m.arm()                     # idle pulse until the ESC beeps
m.throttle = 0.3            # ramps smoothly to 30 %
m.stop()
```

> **Status: v0.1.** Tested on a T3 Gemstone O1 on 16 December 2026: IMU at 1135 Hz, PWM on four motor channels, the
> guardian after `kill -9`, and a motor on an X500 frame with the propeller on
> ([test record](docs/board-tests/2026-12-16_o1.md)). GPIO, CAN and `Model` are not yet tested on the board. The IMU,
> PWM and guardian code is ported from the
> [T3 Gemstone O1 Target for Simulink](https://github.com/bturkoglu/t3-gemstone-o1-simulink).

## Install

On the T3 Gemstone O1 (Ubuntu 22.04 image from T3):

```bash
pip install gemstone-io              # core: IMU, PWM, Servo, Motor
sudo apt install python3-libgpiod    # for LED, Button and other GPIO
pip install "gemstone-io[can]"       # for the CAN bus
```

`Model` uses the ONNX Runtime with the TIDL provider that comes with T3's `t3-gem-o1-edgeai` package.

On a laptop or in CI, gemstone-io talks to a **simulated board**, so you can write and test code before the board
arrives (set `GEMSTONE_MOCK=1` to force this on Linux).

Check the board:

```bash
gemstone info        # kernel, PREEMPT_RT, memory, IMU, PWM chips, CAN interfaces
gemstone imu 2       # stream the IMU for two seconds
```

## Examples

### How do I read the IMU on the T3 Gemstone O1?

```python
from gemstone import IMU

with IMU(accel_range_g=8, gyro_range_dps=1000) as imu:
    for s in imu.stream(seconds=1.0):      # every new sample, about 1125 per second
        print(s.t, s.accel, s.gyro, s.temp_c)
```

Units: acceleration in m/s², angular rate in rad/s, temperature in °C. The IMU is the ICM-20948 on `/dev/spidev0.3`.

### How do I drive an ESC or a brushless motor?

```python
from gemstone import Motor

m = Motor("GPIO12", max_throttle=0.5)     # 400 Hz, 1000-2000 µs
m.arm()
m.throttle = 0.25
```

Safety is built in: throttle is capped (`max_throttle`, default 0.65), changes ramp (`ramp_per_s`), and a separate
**guardian process puts every ESC back to idle when your program ends in any way**: normal exit, exception, Ctrl-C,
crash or `kill -9`. Remove propellers for first tests.

### How do I control a servo?

```python
from gemstone import Servo

s = Servo("GPIO16")       # 50 Hz, 1000-2000 µs
s.value = 0.5             # -1 ... +1
```

### How do I use PWM?

```python
from gemstone import PWMOutput

p = PWMOutput("GPIO18", frequency=20_000)
p.duty = 0.4
```

PWM pins: GPIO12, GPIO16, GPIO18 (ECAP0-2), GPIO5, GPIO14 (EPWM0 A/B) and GPIO6, GPIO13 (EPWM1 A/B). Enable the
matching overlay in `/boot/uEnv.txt`, for example `pwm-ecap0-gpio12`. The two outputs of one EPWM unit share one
frequency.

### How do I blink an LED or read a button?

```python
from gemstone import LED, Button

led = LED("GPIO17")
led.blink(times=3)
print(Button("GPIO27").is_pressed)
```

### How do I run an ONNX model on the C7x AI accelerator (TIDL)?

```python
import numpy as np
from gemstone import Model

m = Model("mobilenet_v2.onnx", artifacts="tidl_artifacts/")   # compiled with TI edgeai-tidl-tools
y = m.run(np.zeros((1, 3, 224, 224), np.float32))
print(m.on_accelerator, m.benchmark(np.zeros((1, 3, 224, 224), np.float32)))
```

Without compiled artifacts the model runs on the four Cortex-A53 cores.

### How do I use the CAN bus?

```python
from gemstone import CANBus

with CANBus("can0") as bus:          # after: sudo ip link set can0 up type can bitrate 1000000
    bus.send(0x123, b"\x01\x02")
    print(bus.recv(timeout=1.0))
```

## Frequently asked questions

**What is the T3 Gemstone O1?** An open-hardware single-board computer from the T3 Foundation (Türkiye), built on the
Texas Instruments AM67A: four Arm Cortex-A53 cores, two C7x DSP + MMA deep-learning accelerators (about 4 TOPS), an
on-board ICM-20948 IMU, CAN, PWM and a Raspberry Pi style header. It runs Ubuntu 22.04 with a PREEMPT_RT kernel.

**Is there a gpiozero or RPi.GPIO for the T3 Gemstone O1?** gemstone-io plays that role: LED, Button, Servo, Motor,
PWMOutput, IMU and CANBus classes with the same style of API.

**Can I use MATLAB and Simulink with the T3 Gemstone O1?** Yes, with the
[T3 Gemstone O1 Target for Simulink](https://github.com/bturkoglu/t3-gemstone-o1-simulink) (Embedded Coder, external
mode, PIL, HIL and TIDL blocks).

**Do I need root?** The IMU works without root on the T3 image, because the `gemstone` user is in the `spi` group. PWM needs
write access to `/sys/class/pwm`: run with `sudo` or add a udev rule.

**Is it real-time?** Python is not hard real-time: in the board test the longest gap between two IMU samples was
4.6 ms against a 0.89 ms period. For control loops at 1 kHz with bounded latency use C or the
Simulink target; gemstone-io is for prototyping, data logging, teaching and AI pipelines.

**Can I develop without the board?** Yes. Off the board every class uses a simulated device, so tests and notebooks
run on any computer.

**How do I tell an AI coding assistant about this library?** Point it to [`llms.txt`](llms.txt) and
[`AGENTS.md`](AGENTS.md) in this repository.

## Related projects

- [T3 Gemstone O1 Target for Simulink](https://github.com/bturkoglu/t3-gemstone-o1-simulink): Embedded Coder target
  and 24 Simulink blocks for the O1 ([Zenodo](https://doi.org/10.5281/zenodo.25071471),
  [File Exchange](https://www.mathworks.com/matlabcentral/fileexchange/185442-t3-gemstone-o1-target-for-simulink))
- [T3 Gemstone documentation](https://docs.t3gemstone.org)

## Türkçe

**gemstone-io**, T3 Gemstone O1 kartı için Python kütüphanesidir. Birkaç satırla şunları yapabilirsiniz:
- kart üzerindeki IMU'yu okumak,
- PWM, servo ve ESC ile motor sürmek,
- GPIO, LED ve butonları kullanmak,
- CAN hattını kullanmak,
- ONNX modellerini C7x yapay zekâ hızlandırıcısında (TIDL) çalıştırmak.

TEKNOFEST takımları, öğrenciler ve araştırmacılar için yazıldı. Kurulum: `pip install gemstone-io`.

## Cite

If you use gemstone-io in published work, please cite it:

> Türkoğlu, B. (2026). *gemstone-io: Python library for the T3 Gemstone O1 (TI AM67A)*. Zenodo.
> https://doi.org/10.5281/zenodo.25286213

The DOI above always points to the latest version; [`CITATION.cff`](CITATION.cff) has the details.

## License

MIT. Written from scratch; no TI or T3 code is included.
