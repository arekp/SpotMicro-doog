import math
from pathlib import Path

import pytest
import yaml

from spotmicro_kinematics.leg import Angles, Leg, joint_limits, make_leg

SRC = Path(__file__).resolve().parents[2]
GEOMETRY = yaml.safe_load(
    (SRC / 'spotmicro_kinematics/config/leg_geometry.yaml').read_text())
SERVOS = yaml.safe_load(
    (SRC / 'spotmicro_servo/config/servos.yaml').read_text())['servo_node']['ros__parameters']


def degrees(*values):
    return Angles(*(math.radians(value) for value in values))


def test_known_poses_and_directions():
    leg = Leg(0.110, 0.135, 0.055)
    assert leg.foot(degrees(0, 0, 0)) == pytest.approx((0, 0.055, -0.245))
    assert leg.foot(degrees(0, 0, 90)) == pytest.approx((0.135, 0.055, -0.110))
    assert leg.foot(degrees(0, -90, 90)) == pytest.approx((-0.110, 0.055, -0.135))
    assert leg.foot(degrees(90, 0, 0)) == pytest.approx((0, 0.245, 0.055))


def test_inverse_matches_forward_in_whole_calibrated_range():
    leg = make_leg(GEOMETRY, SERVOS, 'front_right')
    steps = [i / 12 for i in range(13)]
    for a in steps:
        for b in steps:
            for c in steps:
                angles = Angles(*(
                    low + part * (high - low)
                    for part, (low, high) in zip((a, b, c), leg.limits.values())))
                assert leg.angles(*leg.foot(angles)) == pytest.approx(angles, abs=1e-6)


def test_limits_come_from_servo_calibration():
    limits = {name: [math.degrees(value) for value in joint_limits(SERVOS[f'front_right_{name}'])]
              for name in Angles._fields}
    assert limits['hip'] == pytest.approx([-0.8, 38.5], abs=0.2)
    assert limits['thigh'] == pytest.approx([-58, 9], abs=0.3)
    assert limits['knee'] == pytest.approx([4.3, 87], abs=0.3)


def test_reversed_servo_has_ordered_limits():
    low, high = joint_limits({
        'calibrated': True, 'direction': -1, 'us_per_rad': 100.0, 'center_us': 1500.0,
        'min_us': 1400.0, 'max_us': 1700.0, 'center_angle_rad': 0.5})
    assert (low, high) == pytest.approx((-1.5, 1.5))


def test_standing_fits_and_impossible_poses_are_refused():
    leg = make_leg(GEOMETRY, SERVOS, 'front_right')
    offset = leg.hip_offset_m
    assert leg.angles(0, offset, -0.200).knee > 0
    for foot, reason in (
        ((0, offset, -0.300), 'poza zasięgiem'),
        ((0, offset, -0.170), 'knee'),
        ((0, offset - 0.03, -0.200), 'hip'),
        ((0, 0, 0), 'za blisko'),
        ((math.nan, offset, -0.2), 'nie jest liczbą'),
    ):
        with pytest.raises(ValueError, match=reason):
            leg.angles(*foot)


def test_uncalibrated_servo_is_refused():
    with pytest.raises(ValueError):
        joint_limits({'calibrated': False})
