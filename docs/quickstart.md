# Quick start on the T3 Gemstone O1

1. Write the T3 Gemstone OS image (Ubuntu 22.04) to the board with Gem-Imager and log in over SSH.
2. Install: `pip install gemstone-io` and, for GPIO, `sudo apt install python3-libgpiod`.
3. Check the board: `gemstone info`.
4. Read the IMU: `sudo gemstone imu 2` (about 1125 samples per second).
5. For PWM, servos and motors add the overlay for each pin to `/boot/uEnv.txt` (for example `pwm-ecap0-gpio12`)
   and reboot.
6. Try the examples in the `examples/` folder.
