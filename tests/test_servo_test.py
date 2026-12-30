import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import servo_test


class FakeBus:
    def __init__(self):
        self.registers = {}
        self.pulses = []

    def write_byte_data(self, address, register, value):
        self.registers[register] = value

    def write_i2c_block_data(self, address, register, data):
        for offset, value in enumerate(data):
            self.registers[register + offset] = value
        self.pulses.append((register, data[2] | data[3] << 8))


@mock.patch("servo_test.time.sleep")
class ServoTest(unittest.TestCase):
    def test_50hz_prescale_and_awake(self, _sleep):
        bus = FakeBus()
        servo_test.PCA9685(bus)
        self.assertEqual(bus.registers[0xFE], 121)
        self.assertEqual(bus.registers[0x00] & 0x10, 0)

    def test_run_stays_in_range_and_switches_off(self, _sleep):
        bus = FakeBus()
        servo_test.run(servo_test.PCA9685(bus), 3, 200, 0)
        ticks = [value for _, value in bus.pulses]
        self.assertEqual({register for register, _ in bus.pulses}, {0x06 + 12})
        self.assertEqual((ticks[0], ticks[-1]), (307, 307))
        self.assertEqual((min(ticks), max(ticks)), (266, 348))
        self.assertLessEqual(max(abs(a - b) for a, b in zip(ticks, ticks[1:])), 3)
        self.assertEqual(bus.registers[0x06 + 12 + 3], 0x10)

    def test_switches_off_when_interrupted(self, sleep):
        bus = FakeBus()
        driver = servo_test.PCA9685(bus)
        sleep.side_effect = KeyboardInterrupt
        with self.assertRaises(KeyboardInterrupt):
            servo_test.run(driver, 0, 200, 0)
        self.assertEqual(bus.registers[0x06 + 3], 0x10)

    def test_rejects_unsafe_arguments(self, _sleep):
        for argv in (["--channel", "16"], ["--channel", "0", "--span", "501"]):
            with self.subTest(argv), mock.patch("sys.stderr"):
                with self.assertRaises(SystemExit):
                    servo_test.parse_args(argv)


if __name__ == "__main__":
    unittest.main()
