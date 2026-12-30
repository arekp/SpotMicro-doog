import json
import os
import pty
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
import servo_jog


class FakeBoard:
    def __init__(self):
        self.log = []

    def set_pulse_us(self, channel, pulse_us):
        self.log.append((channel, pulse_us))

    def idle(self, channel):
        self.log.append((channel, "idle"))

    def all_off(self):
        self.log.append("off")


class JogTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.file = Path(folder.name) / "calibration.json"
        self.board = FakeBoard()
        self.jog = servo_jog.Jog(self.board, 2, servo_jog.Calibration(self.file))
        sleep = mock.patch("servo_jog.time.sleep")
        self.sleep = sleep.start()
        self.addCleanup(sleep.stop)

    def press(self, keys):
        for key in keys:
            message = self.jog.handle(key)
        return message

    def test_only_space_moves_one_channel_and_signal_ends_off(self):
        self.press("ddd5ac[]r?")
        self.assertEqual(self.board.log, [])
        self.press(" ")
        self.assertEqual(self.board.log, [(2, "idle"), (2, 1520), "off"])
        self.assertAlmostEqual(self.sleep.call_args_list[-1].args[0], 0.1)

    def test_signal_is_switched_off_after_an_error(self):
        self.sleep.side_effect = OSError
        with self.assertRaises(OSError):
            self.press(" ")
        self.assertEqual(self.board.log[-1], "off")

    def test_width_changes_at_most_50_us_between_bursts(self):
        self.press(" " + "d" * 20)
        self.assertEqual(self.jog.pulse_us, 1550)
        self.press("a" * 30)
        self.assertEqual(self.jog.pulse_us, 1450)

    def test_saves_only_sent_ordered_values_and_then_respects_limits(self):
        self.press(" c" + "ddd")
        self.assertIn("Nie zapisano", self.press("]"))
        self.press(" ]" + "aaaaaa ")
        self.assertIn("Nie zapisano", self.press("]"))
        self.press("[")
        self.assertEqual(json.loads(self.file.read_text()),
                         {"2": {"center_us": 1500, "max_us": 1530, "min_us": 1480}})
        self.press("aaaa")
        self.assertEqual(self.jog.pulse_us, 1480)

    def test_two_programs_cannot_use_the_board(self):
        from spotmicro_servo import pca9685

        class Bus:
            def __init__(self, _number):
                self.fd = os.open(path, os.O_RDWR | os.O_CREAT)

            def close(self):
                os.close(self.fd)

        path = self.file
        with mock.patch.dict(sys.modules, smbus2=mock.Mock(SMBus=Bus)):
            first = pca9685.open_bus(1)
            with self.assertRaises(RuntimeError):
                pca9685.open_bus(1)
            first.close()
            pca9685.open_bus(1).close()


FAKE = """
import sys, types
LOG, TOOLS = sys.argv[1:]
class SMBus:
    def __init__(self, n):
        self.log = open(LOG, 'a', buffering=1); self.fd = self.log.fileno()
    def write_byte_data(self, a, r, v): self.log.write(f'byte {r:#x} {v:#x}\\n')
    def write_i2c_block_data(self, a, r, d): self.log.write(f'pulse {r:#x} {d[2] | d[3] << 8}\\n')
    def close(self): self.log.close()
sys.modules['smbus2'] = types.SimpleNamespace(SMBus=SMBus)
sys.path.insert(0, TOOLS)
import servo_jog
sys.argv = ['servo_jog', '--channel', '1', '--file', LOG + '.json']
servo_jog.main()
"""


class TerminalTest(unittest.TestCase):
    """Cały program w prawdziwym terminalu, z podrobionym smbus2."""

    def run_program(self, act):
        with tempfile.TemporaryDirectory() as folder:
            log = Path(folder) / "bus.log"
            master, slave = pty.openpty()
            process = subprocess.Popen(
                [sys.executable, "-c", FAKE, str(log), str(TOOLS)],
                stdin=slave, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            os.close(slave)
            try:
                time.sleep(1)
                act(master, process)
                code = process.wait(timeout=5)
            finally:
                process.kill()
                process.wait()
                try:
                    os.close(master)
                except OSError:
                    pass
            return code, log.read_text().splitlines()

    def test_held_space_sends_one_burst(self):
        def act(master, _process):
            for _ in range(30):  # autopowtarzanie klawisza
                os.write(master, b" ")
                time.sleep(0.03)
            os.write(master, b"q")

        code, lines = self.run_program(act)
        self.assertEqual(code, 0)
        self.assertEqual(lines.count("pulse 0xa 307"), 1)
        self.assertEqual(lines[-1], "byte 0xfd 0x10")

    def test_signals_and_lost_terminal_leave_everything_off(self):
        def close(master, _process):
            os.write(master, b" ")
            os.close(master)

        def send(signum):
            def act(master, process):
                os.write(master, b" ")
                time.sleep(0.03)
                process.send_signal(signum)
            return act

        for act in (close, send(signal.SIGINT), send(signal.SIGHUP)):
            with self.subTest(act):
                _, lines = self.run_program(act)
                self.assertEqual(lines[-1], "byte 0xfd 0x10")


if __name__ == "__main__":
    unittest.main()
