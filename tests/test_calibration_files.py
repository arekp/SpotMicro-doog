import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import servo_jog

JOINTS = {"0": "front_right_hip", "1": "front_right_thigh",
          "2": "front_right_knee"}


class CalibrationFilesTest(unittest.TestCase):
    def test_node_settings_match_saved_calibration(self):
        saved = json.loads((ROOT / "calibration/servos.json").read_text())
        config = (ROOT / "ros2_ws/src/spotmicro_servo/config/servos.yaml").read_text()
        self.assertEqual(set(saved), set(JOINTS))
        for channel, name in JOINTS.items():
            with self.subTest(name):
                self.assertIn(servo_jog.to_yaml(int(channel), saved[channel], name), config)


if __name__ == "__main__":
    unittest.main()
