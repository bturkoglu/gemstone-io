"""Print the IMU ten times a second."""
import time

from gemstone import IMU

with IMU() as imu:
    while True:
        s = imu.read()
        print(f"accel {s.ax:+6.2f} {s.ay:+6.2f} {s.az:+6.2f} m/s2   gyro {s.gx:+6.3f} {s.gy:+6.3f} {s.gz:+6.3f} rad/s")
        time.sleep(0.1)
