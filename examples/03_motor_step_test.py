"""Spin one motor at 30, 40 and 50 % for five seconds each while logging the IMU.

REMOVE THE PROPELLER for the first run. Keep people clear of the rotor.
"""
import csv
import threading
import time

from gemstone import IMU, Motor

motor = Motor("GPIO12", max_throttle=0.5)
stop = threading.Event()
throttle = [0.0]


def log():
    with IMU() as imu, open("motor_step.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["t", "throttle", "ax", "ay", "az", "gx", "gy", "gz"])
        for s in imu.stream():
            if stop.is_set():
                break
            w.writerow([s.t, throttle[0], s.ax, s.ay, s.az, s.gx, s.gy, s.gz])


t = threading.Thread(target=log)
t.start()
try:
    motor.arm()
    for level in (0.3, 0.4, 0.5):
        motor.throttle = level
        throttle[0] = level
        time.sleep(5)
finally:
    motor.stop()
    stop.set()
    t.join()
