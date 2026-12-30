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

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
import leg_sweep
from servo_jog import Calibration


class FakeRobot:
    """Płytka, klawiatura i zegar w jednym. Klawisz None to cisza."""

    def __init__(self, keys, break_after=None):
        self.now = 0.0
        self.keys = list(keys)
        self.log = []
        self.break_after = break_after

    def set_pulse_us(self, channel, pulse_us):
        if self.break_after == len(self.pulses()):
            raise OSError("I2C")
        self.log.append((self.now, channel, pulse_us))

    def all_off(self):
        self.log.append("off")

    def pulses(self):
        return [entry[2] for entry in self.log if entry != "off"]

    def clock(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds

    def read(self, timeout):
        # Każde wywołanie to jeden wpis: klawisz od razu albo cisza przez timeout.
        key = self.keys.pop(0) if self.keys else None
        self.now += 0.001 if key else timeout
        return key


# Cisza (drain), klawisz, cisza (drain).
def press(key):
    return [None, key, None]


class SweepTest(unittest.TestCase):
    def sweep(self, keys, pulses, **kwargs):
        self.robot = FakeRobot(keys, **kwargs)
        sweep = leg_sweep.Sweep(self.robot, 6, lambda: False, self.robot.read,
                                self.robot.clock, self.robot.sleep)
        self.reached = sweep.reached
        try:
            sweep.run(pulses)
        finally:
            self.assertEqual(self.robot.log[-1], "off")

    def test_whole_sweep_uses_only_small_slow_steps(self):
        self.sweep(press("\n") + press("t") + press("\n") + [None] * 5 + press("\n")
                   + [None] * 9 + press("\n"), [1500, 1545, 1455])
        self.assertEqual(self.reached, [1500, 1545, 1455])
        self.assertEqual(self.robot.log[1], "off")
        self.assertEqual(self.robot.pulses()[:2], [1500, 1500])
        moves = [entry for entry in self.robot.log if entry != "off"][1:]
        for (before, _, old), (after, _, new) in zip(moves, moves[1:]):
            self.assertLessEqual(abs(new - old), 10)
            self.assertGreaterEqual(after - before, 0.099)

    def test_nothing_moves_without_enter(self):
        for keys in ([], press("x"), press("t"), ["\n", "\n"]):
            with self.subTest(keys), self.assertRaises(leg_sweep.Stopped):
                self.sweep(keys, [1500, 1600])
            self.assertEqual(self.robot.pulses(), [])

    def test_first_pulse_needs_confirmation(self):
        for key in "\nnxq ":
            with self.subTest(key), self.assertRaises(leg_sweep.Stopped):
                self.sweep(press("\n") + press(key), [1500, 1600])
            self.assertEqual(self.robot.pulses(), [1500])

    def test_early_confirmation_does_not_count(self):
        with self.assertRaises(leg_sweep.Stopped):
            self.sweep(press("\n") + ["t", None, "x"], [1500, 1600])
        self.assertEqual(self.robot.pulses(), [1500])

    def test_hold_ends_after_60_s_and_any_key_stops_a_move(self):
        with self.assertRaises(leg_sweep.Stopped):
            self.sweep(press("\n") + press("t"), [1500, 1600])
        self.assertLess(self.robot.now, 62)
        self.assertEqual(self.robot.pulses(), [1500, 1500])
        with self.assertRaises(leg_sweep.Stopped):
            self.sweep(press("\n") + press("t") + press("\n") + [None, None, "k"], [1500, 1600])
        self.assertEqual(self.robot.pulses()[-1], 1530)
        self.assertEqual(self.reached, [1500])

    def test_key_held_down_cannot_extend_hold(self):
        with self.assertRaises(leg_sweep.Stopped):
            self.sweep(press("\n") + press("t") + ["\n"] * 100000, [1500, 1600])
        self.assertLess(self.robot.now, 62)

    def test_bus_error_switches_off(self):
        with self.assertRaises(OSError):
            self.sweep(press("\n") + press("t") + press("\n"), [1500, 1600], break_after=4)

    def test_bad_lists_are_refused(self):
        for pulses, saved in (([500, 1500], {}), ([1500, 2500], {}), ([1500, 1500], {}),
                              ([700, 1800], {}), ([1500, 2350], {"max_us": 2300})):
            with self.subTest(pulses), self.assertRaises(ValueError):
                leg_sweep.check_pulses(pulses, saved)
        leg_sweep.check_pulses([1500, 2300, 1350], {"min_us": 1350, "max_us": 2300})

    def test_switch_off_is_repeated_after_an_error(self):
        class Board:
            calls = 0

            def all_off(self):
                self.calls += 1
                if self.calls < 3:
                    raise OSError

        board = Board()
        leg_sweep.switch_off(board)
        self.assertEqual(board.calls, 3)


class AnglesTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.calibration = Calibration(Path(folder.name) / "c.json")
        self.calibration.save(6, {"reached": [800, 1450, 1500]})

    def save(self, angles, limits=None):
        return leg_sweep.save_angles(self.calibration, 6, angles, limits)

    def test_mirrored_joint_gives_complete_settings(self):
        values = self.save([(1500, 17), (800, 78), (1450, 21.4)], [800, 1200, 1500])
        text = leg_sweep.to_yaml(6, values, "front_left_knee")
        self.assertIn("direction: -1", text)
        self.assertIn("calibrated: true", text)

    def test_unsafe_or_inconsistent_data_changes_nothing(self):
        good = [(1500, 17), (800, 78)]
        for angles, limits in (
                ([(1500, 17), (900, 70)], None),  # tam staw nie był
                ([(1500, 17), (1450, 21)], None),  # za blisko siebie
                ([(1500, 17), (1450, 35), (800, 78)], None),  # nie pasują
                (good, [700, 1200, 1500]), (good, [800, 1500, 1200])):
            with self.subTest(angles=angles, limits=limits), self.assertRaises(ValueError):
                self.save(angles, limits)
        self.assertEqual(self.calibration.get(6), {"reached": [800, 1450, 1500]})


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
import leg_sweep
sys.argv = ['leg_sweep', '--joint', 'rear_right_knee', '--pulses', '1500', '2000',
            '--file', LOG + '.json']
leg_sweep.main()
"""


class TerminalTest(unittest.TestCase):
    """Cały program w prawdziwym terminalu, przerwany w środku ruchu."""

    def run_programs(self, acts):
        with tempfile.TemporaryDirectory() as folder:
            running = []
            for number, _ in enumerate(acts):
                log = Path(folder) / f"{number}.log"
                master, slave = pty.openpty()
                running.append((log, master, subprocess.Popen(
                    [sys.executable, "-c", FAKE, str(log), str(TOOLS)], stdin=slave,
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)))
                os.close(slave)
            try:
                time.sleep(1.5)
                for key in (b"\n", b"t", b"\n"):
                    for _, master, _ in running:
                        os.write(master, key)
                    time.sleep(0.9)
                for act, (_, master, process) in zip(acts, running):
                    act(master, process)
                results = []
                for log, _, process in running:
                    process.wait(timeout=5)
                    saved = json.loads(Path(f"{log}.json").read_text())
                    results.append((log.read_text().splitlines(), saved))
                return results
            finally:
                for _, master, process in running:
                    process.kill()
                    process.wait()
                    try:
                        os.close(master)
                    except OSError:
                        pass

    def test_every_exit_leaves_outputs_off(self):
        def send(signum):
            return lambda _master, process: process.send_signal(signum)

        acts = [send(s) for s in leg_sweep.STOP_SIGNALS]
        acts += [lambda master, _p: os.close(master), lambda master, _p: os.write(master, b"q"),
                 lambda master, _p: os.write(master, b" ")]
        for number, (lines, saved) in enumerate(self.run_programs(acts)):
            with self.subTest(number):
                widths = [int(line.split()[2]) for line in lines if line.startswith("pulse")]
                self.assertTrue(307 < widths[-1] < 410, widths)  # był w trakcie ruchu
                self.assertEqual({line.split()[1] for line in lines if line.startswith("pulse")},
                                 {"0x2e"})  # tylko kanał 10
                self.assertEqual(lines[-1], "byte 0xfd 0x10")
                self.assertEqual(saved, {"10": {"reached": [1500]}})


if __name__ == "__main__":
    unittest.main()
