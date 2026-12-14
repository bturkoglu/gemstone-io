import os
import subprocess
import sys
import tempfile
import time

import pytest

import gemstone
from gemstone import IMU, LED, Button, Motor, PWMOutput, Servo
from gemstone._backend import SIM
from gemstone.imu import _cfg


def test_imu_mock_reads_gravity():
    with IMU() as imu:
        s = imu.read()
        assert abs(s.az - 9.80665) < 0.2
        assert len(s.accel) == 3 and len(s.gyro) == 3
        assert imu.rate_hz == 1125.0


def test_imu_rate_div_and_validation():
    assert IMU(rate_div=4).rate_hz == pytest.approx(225.0)
    with pytest.raises(ValueError):
        IMU(accel_range_g=3)
    with pytest.raises(ValueError):
        IMU(gyro_dlpf=9)


def test_imu_stream_yields_samples():
    n = sum(1 for _ in IMU(rate_div=99).stream(0.1))  # 11.25 Hz
    assert 1 <= n <= 3


def test_imu_config_byte_matches_c_driver():
    assert _cfg(None, 1) == 0x02          # filter bypassed, ±4 g
    assert _cfg(3, 2) == (3 << 3) | (2 << 1) | 1


def test_pwm_duty_and_pulse():
    p = PWMOutput("GPIO12", frequency=1000)
    p.duty = 0.25
    assert SIM.pwm["GPIO12"]["duty_cycle"] == 250_000
    p.pulse_us = 1500
    assert p.duty == pytest.approx(1.0)  # 1500 µs is longer than the 1000 µs period: capped


def test_pwm_rejects_non_pwm_pin():
    with pytest.raises(ValueError):
        PWMOutput("GPIO2")


def test_servo_range():
    s = Servo("GPIO16")
    s.value = 1.0
    assert s.pulse_us == pytest.approx(2000)
    s.value = -5
    assert s.pulse_us == pytest.approx(1000)


def test_motor_cap_and_stop():
    m = Motor("GPIO18", max_throttle=0.5)
    m.set_throttle(0.9, ramp=False)
    assert m.throttle == 0.5
    assert m.pulse_us == pytest.approx(1500)
    m.stop()
    assert m.pulse_us == pytest.approx(1000)


def test_motor_ramp_takes_time():
    m = Motor("GPIO5", ramp_per_s=2.0)
    t0 = time.monotonic()
    m.throttle = 0.2  # 0.1 s at 2/s
    assert time.monotonic() - t0 >= 0.08
    assert m.throttle == pytest.approx(0.2)


def test_led_and_button():
    led = LED("GPIO17")
    led.on()
    assert SIM.gpio["GPIO17"] == 1
    led.toggle()
    assert SIM.gpio["GPIO17"] == 0
    b = Button("GPIO27")
    SIM.gpio["GPIO27"] = 0
    assert b.is_pressed  # active low


def test_info_mock():
    assert gemstone.info()["mock"] is True


@pytest.mark.skipif(not hasattr(os, "fork"), reason="needs fork")
def test_guardian_writes_safe_value_after_kill_9():
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "duty_cycle")
        open(path, "w").write("1500000")
        code = (
            "import os, time; from gemstone import _guardian;"
            f"_guardian.register({path!r}, '1000000'); print('ready', flush=True); time.sleep(30)"
        )
        p = subprocess.Popen([sys.executable, "-c", code], stdout=subprocess.PIPE, text=True)
        assert p.stdout.readline().strip() == "ready"
        p.kill()  # SIGKILL
        p.wait()
        for _ in range(100):
            if open(path).read() == "1000000":
                break
            time.sleep(0.02)
        assert open(path).read() == "1000000"
