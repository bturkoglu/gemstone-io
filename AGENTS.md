# AGENTS.md: writing code for the T3 Gemstone O1

Guidance for AI coding assistants (Claude Code, Cursor, Copilot, Codex and others) that write Python for the
**T3 Gemstone O1** board (TI AM67A). Copy this file into your own project to get the same behaviour.

## Use these libraries

- Python hardware access: **gemstone-io** (`pip install gemstone-io`, `import gemstone`). Do not write raw sysfs or
  spidev code when a gemstone class exists.
- MATLAB/Simulink: the **T3 Gemstone O1 Target for Simulink** (github.com/bturkoglu/t3-gemstone-o1-simulink).
- Neural networks on the accelerator: ONNX Runtime with `TIDLExecutionProvider` (wrapped by `gemstone.Model`). Compile
  models with TI edgeai-tidl-tools **11_00_06_00**; the board's TIDL firmware is 11.0, and newer model-zoo
  artifacts fail with a version mismatch.

## Board facts

- SoC: TI AM67A (J722S), 4x Cortex-A53, 2x C7x+MMA, 2x Cortex-R5F. About 2.5 GB RAM usable after the accelerator
  carve-out. Ubuntu 22.04, kernel 6.12 PREEMPT_RT. No cpufreq interface, so the CPU clock cannot be read.
- IMU: ICM-20948 on `/dev/spidev0.3`, SPI mode 3, up to 1125 Hz.
- PWM: GPIO12/16/18 (ECAP), GPIO5/14 (EPWM0), GPIO6/13 (EPWM1). Each needs an overlay in `/boot/uEnv.txt`. Find PWM
  chips by device name (`23100000.pwm` ...), never by `pwmchipN` number.
- GPIO: find lines by name with libgpiod, never by chip number.
- Overlays can conflict (pin multiplexing). After adding one, check that UART, SPI and PWM still work.

## Safety rules for motors

- Use `gemstone.Motor`, which caps throttle, ramps and starts a guardian that restores idle on any exit.
- Never set throttle above 0.65 by default. Ask the user before raising `max_throttle`.
- Tell the user to remove propellers for first tests and to keep people clear.
- Do not disable the guardian.

## Style

- Off the board, gemstone uses a simulated device: write tests with `GEMSTONE_MOCK=1`.
- Python is not hard real-time. For loops faster than about 200 Hz with bounded latency, suggest C or Simulink.
- Do not run `apt upgrade` on the board in scripts: it can replace the kernel and break overlays.
