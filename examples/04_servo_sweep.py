"""Sweep a servo from one end to the other."""
import time

from gemstone import Servo

s = Servo("GPIO16")
for v in [x / 10 for x in range(-10, 11)] + [x / 10 for x in range(10, -11, -1)]:
    s.value = v
    time.sleep(0.05)
