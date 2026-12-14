"""Log every IMU sample for ten seconds to imu.csv (about 11,000 rows)."""
import csv

from gemstone import IMU

with IMU() as imu, open("imu.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["t", "ax", "ay", "az", "gx", "gy", "gz", "temp_c"])
    for s in imu.stream(seconds=10):
        w.writerow([s.t, s.ax, s.ay, s.az, s.gx, s.gy, s.gz, s.temp_c])
