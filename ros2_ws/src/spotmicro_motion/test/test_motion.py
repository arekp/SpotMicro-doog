"""Ruch razem z prawdziwym węzłem serw, ale na sucho i we własnej przestrzeni nazw."""

import math
import os
import threading
from pathlib import Path

import pytest
import rclpy
import yaml
from rclpy.executors import SingleThreadedExecutor
from rclpy.parameter import Parameter
from std_srvs.srv import SetBool

from spotmicro_kinematics.leg import make_leg
from spotmicro_motion.air_step import path
from spotmicro_motion.foot_updown import plan
from spotmicro_motion.leg_motion import MAX_JOINT_SPEED, RATE_HZ, FootMover, poses_for_path
from spotmicro_servo.servo_node import ServoNode

SRC = Path(__file__).resolve().parents[2]
SERVOS = yaml.safe_load(
    (SRC / 'spotmicro_servo/config/servos.yaml').read_text())['servo_node']['ros__parameters']
LEG = make_leg(
    yaml.safe_load((SRC / 'spotmicro_kinematics/config/leg_geometry.yaml').read_text()),
    SERVOS, 'front_right')


def parameters():
    result = [Parameter('dry_run', value=True), Parameter('max_speed_rad_s', value=0.25)]
    for key, value in SERVOS.items():
        if isinstance(value, dict):
            result += [Parameter(f'{key}.{name}', value=item) for name, item in value.items()]
        else:
            result.append(Parameter(key, value=value))
    return result


def test_plan_goes_up_and_down_within_speed_limit():
    poses = plan(LEG, 205, 185, 3)
    heights = [-LEG.foot(pose)[2] * 1000 for pose in poses]
    assert heights[0] == pytest.approx(205)
    assert heights[-1] == pytest.approx(205)
    assert min(heights) == pytest.approx(185)
    assert all(abs(LEG.foot(pose)[0]) < 1e-9 for pose in poses)
    assert max(abs(b.knee - a.knee) for a, b in zip(poses, poses[1:])) * RATE_HZ <= MAX_JOINT_SPEED


@pytest.mark.parametrize('args', [(205, 170, 5), (185, 205, 3), (205, 185, 1), (205, 185, math.nan)])
def test_bad_plan_is_refused(args):
    with pytest.raises(ValueError):
        plan(LEG, *args)


def test_step_goes_up_forward_down_and_straight_back():
    poses = poses_for_path(LEG, path(205, 30, 20, 5))
    feet = [LEG.foot(pose) for pose in poses]
    forward = [x * 1000 for x, _, _ in feet]
    down = [-z * 1000 for _, _, z in feet]
    middle = len(poses) // 2
    assert (forward[0], down[0]) == pytest.approx((-15, 205))
    assert (forward[middle], down[middle]) == pytest.approx((15, 205))
    assert (forward[-1], down[-1]) == pytest.approx((-15, 205))
    assert forward[:middle + 1] == sorted(forward[:middle + 1])
    assert forward[middle:] == sorted(forward[middle:], reverse=True)
    assert min(down) == pytest.approx(185)
    assert down[middle:] == pytest.approx([205] * (len(down) - middle))


@pytest.mark.parametrize('args', [
    (205, 30, 40, 5), (205, 200, 20, 10), (205, 30, 20, 0.5), (205, -30, 20, 3),
    (205, 30, 20, math.nan)])
def test_bad_step_is_refused(args):
    with pytest.raises(ValueError):
        poses_for_path(LEG, path(*args))


def test_step_works_with_servo_node(nodes):
    servo, mover = nodes
    set_enabled(servo, True)
    mover.move(poses_for_path(LEG, path(205, 20, 10, 3)), 1)
    angles = [servo.joints[f'front_right_{name}'].angle_rad for name in ('hip', 'thigh', 'knee')]
    x, _, z = LEG.foot(angles)
    assert (x, z) == pytest.approx((-0.010, -0.205), abs=0.002)


@pytest.fixture
def nodes():
    rclpy.init()
    namespace = f'/foot_test_{os.getpid()}'
    servo = ServoNode(namespace=namespace, parameter_overrides=parameters())
    executor = SingleThreadedExecutor()
    executor.add_node(servo)
    thread = threading.Thread(target=executor.spin)
    thread.start()
    mover = FootMover('front_right', namespace=namespace)
    yield servo, mover
    executor.shutdown()
    thread.join()
    mover.destroy_node()
    servo.destroy_node()
    rclpy.shutdown()


def set_enabled(servo, value):
    servo.on_enable(SetBool.Request(data=value), SetBool.Response())


def test_moves_with_servo_node_and_ends_low(nodes):
    servo, mover = nodes
    set_enabled(servo, True)
    mover.move(plan(LEG, 205, 195, 1.5), 1)
    angles = [servo.joints[f'front_right_{name}'].angle_rad for name in ('hip', 'thigh', 'knee')]
    assert -LEG.foot(angles)[2] == pytest.approx(0.205, abs=0.002)


def test_disabled_servos_are_not_moved(nodes):
    servo, mover = nodes
    with pytest.raises(RuntimeError, match='enable_servos'):
        mover.move(plan(LEG, 205, 195, 1.5), 1)
    assert not any(joint.active for joint in servo.joints.values())


def test_stops_when_servos_are_disabled_during_move(nodes):
    servo, mover = nodes
    set_enabled(servo, True)
    timer = threading.Timer(7, set_enabled, (servo, False))
    timer.start()
    with pytest.raises(RuntimeError, match='zamilkł|startowej'):
        mover.move(plan(LEG, 205, 195, 5), 5)
    timer.join()
