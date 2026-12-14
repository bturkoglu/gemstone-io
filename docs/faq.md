# Frequently asked questions

## What is the T3 Gemstone O1?
An open-hardware single-board computer from the T3 Foundation (Türkiye) built on the TI AM67A: four Cortex-A53 cores,
two C7x DSP + MMA deep-learning accelerators (about 4 TOPS), an on-board ICM-20948 IMU, CAN and PWM.

## Is there a gpiozero or RPi.GPIO for the T3 Gemstone O1?
Yes: gemstone-io offers LED, Button, Servo, Motor, PWMOutput, IMU and CANBus classes in the same style.

## How do I read the IMU on the T3 Gemstone O1 in Python?
`from gemstone import IMU; print(IMU().read())`. The sensor is the ICM-20948 on `/dev/spidev0.3`.

## How do I run a neural network on the C7x accelerator?
Compile the ONNX model with TI edgeai-tidl-tools 11_00_06_00, then `gemstone.Model("model.onnx", artifacts="dir")`.

## How do I drive drone motors from the T3 Gemstone O1?
`gemstone.Motor("GPIO12")` sends standard ESC pulses (1000-2000 µs at 400 Hz) with a throttle cap, ramps and a
guardian process that restores idle if the program dies.

## Can I use MATLAB/Simulink?
Yes, with the T3 Gemstone O1 Target for Simulink (github.com/bturkoglu/t3-gemstone-o1-simulink).

## How does the T3 Gemstone O1 compare with the Raspberry Pi 5 and the Jetson Orin Nano?
The O1 has slower CPU cores than the Pi 5 but a dedicated INT8 accelerator and a PREEMPT_RT kernel by default; the
Orin Nano has a GPU. A measured comparison is in preparation.
