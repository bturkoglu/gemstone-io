"""gemstone-io: simple Python access to the T3 Gemstone O1 board (TI AM67A).

IMU, PWM, servos, ESC motors, GPIO, CAN and ONNX models on the C7x/MMA accelerator, in a few lines::

    from gemstone import IMU, Motor
    imu = IMU()
    print(imu.read().az)

On a computer that is not an O1 (or with GEMSTONE_MOCK=1) the classes talk to a simulated board.
"""
from .board import info, is_t3_gemstone_o1
from .gpio import LED, Button, DigitalInput, DigitalOutput
from .imu import IMU, ImuSample
from .pwm import PWM_PINS, Motor, PWMOutput, Servo

__version__ = "0.1.0.dev0"


def __getattr__(name: str):  # optional dependencies load only when used
    if name == "Model":
        from .model import Model
        return Model
    if name == "CANBus":
        from .can import CANBus
        return CANBus
    raise AttributeError(name)


__all__ = ["IMU", "ImuSample", "PWMOutput", "Servo", "Motor", "PWM_PINS", "LED", "Button", "DigitalInput",
           "DigitalOutput", "Model", "CANBus", "info", "is_t3_gemstone_o1", "__version__"]
