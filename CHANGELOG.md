# Changelog

## 0.1.1 (16 December 2026)

- README and documentation rewritten in plain sections. No code changes.

## 0.1.0 (16 December 2026)

- First version: IMU (ICM-20948), PWMOutput, Servo, Motor with guardian process, LED, Button, DigitalInput,
  DigitalOutput, CANBus, Model (ONNX Runtime + TIDL), `gemstone info` and `gemstone imu`.
- Simulated board for development and tests off the O1.
- Tested on the O1: IMU, PWM, guardian after `kill -9`, motor with propeller (docs/board-tests/2026-12-16_o1.md).
- IMU low-pass filters on by default (DLPF 7); with the filters bypassed the chip ignores `rate_div`.
