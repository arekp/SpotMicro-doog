import math

import pytest
import rclpy
from rclpy.parameter import Parameter
from sensor_msgs.msg import JointState
from std_srvs.srv import SetBool

from spotmicro_servo.joint import Joint
from spotmicro_servo.servo_node import ServoNode


class FakeDriver:
    def __init__(self):
        self.pulses = []
        self.off_count = 0
        self.fail = False

    def set_pulse_us(self, channel, pulse_us):
        if self.fail:
            raise OSError('brak odpowiedzi')
        self.pulses.append((channel, pulse_us))

    def all_off(self):
        self.off_count += 1


def make_node(**params):
    return ServoNode(
        driver=FakeDriver(),
        parameter_overrides=[Parameter(k.replace('__', '.'), value=v) for k, v in params.items()])


@pytest.fixture(autouse=True)
def ros():
    rclpy.init()
    yield
    rclpy.shutdown()


@pytest.fixture
def node():
    node = make_node()
    yield node
    node.destroy_node()


def enable(node, value=True):
    return node.on_enable(SetBool.Request(data=value), SetBool.Response())


def command(node, *pairs):
    node.on_command(JointState(
        name=[name for name, _ in pairs], position=[angle for _, angle in pairs]))


def test_no_signal_until_enabled_and_commanded(node):
    command(node, ('test_servo', 0.2))
    node.on_timer()
    assert enable(node).success
    node.on_timer()
    assert node.driver.pulses == []
    command(node, ('test_servo', 0.2))
    node.on_timer()
    assert node.driver.pulses == [(0, 1500.0)]


def test_servos_start_one_at_a_time():
    node = make_node(joint_names=['a', 'b', 'c'], b__channel=1, c__channel=2)
    enable(node)
    command(node, ('a', 0.1), ('b', 0.1))
    first_seen = {}
    for tick in range(200):
        node.driver.pulses.clear()
        node.on_timer()
        for channel, pulse in node.driver.pulses:
            if channel not in first_seen:
                first_seen[channel] = tick
                assert pulse == 1500.0
    assert first_seen == {0: 0, 1: 50}
    node.destroy_node()


def test_uncalibrated_servo_does_not_move_on_hardware():
    node = make_node(
        dry_run=False, joint_names=['ready', 'new'], ready__calibrated=True, new__channel=1)
    enable(node)
    command(node, ('new', 0.1))
    command(node, ('ready', 0.1), ('new', 0.1))
    node.on_timer()
    assert node.driver.pulses == []
    command(node, ('ready', 0.1))
    node.on_timer()
    assert node.driver.pulses == [(0, 1500.0)]
    node.destroy_node()


def test_moves_slowly_and_stops_at_limit(node):
    enable(node)
    command(node, ('test_servo', 3.0))
    for _ in range(100):
        node.on_timer()
    pulses = [pulse for _, pulse in node.driver.pulses]
    assert pulses[-1] == max(pulses) == 1700.0
    assert max(b - a for a, b in zip(pulses, pulses[1:])) <= 0.01 * 636.6 + 1e-6


def test_every_commanded_move_is_slow_after_the_start():
    node = make_node(
        max_speed_rad_s=0.25, joint_names=['a', 'b'], b__channel=1, b__us_per_rad=700.0,
        b__direction=-1)
    enable(node)
    command(node, ('a', 0.0), ('b', 0.0))
    for _ in range(100):
        node.on_timer()
    node.driver.pulses.clear()
    command(node, ('a', 0.2), ('b', 0.2))
    for _ in range(30):
        node.on_timer()
    command(node, ('a', -0.2), ('b', -0.2))
    for _ in range(200):
        node.on_timer()
    for channel, us_per_rad in ((0, 636.6), (1, 700.0)):
        pulses = [1500.0] + [us for c, us in node.driver.pulses if c == channel]
        steps = [abs(b - a) for a, b in zip(pulses, pulses[1:])]
        assert max(steps) <= 0.25 / 50 * us_per_rad + 1e-6
        assert max(steps) > 0
    assert node.joints['a'].angle_rad == pytest.approx(-0.2)
    node.destroy_node()


@pytest.mark.parametrize('pairs', [
    [('test_servo', math.nan)],
    [('test_servo', 0.1), ('nieznane', 0.1)],
])
def test_bad_command_is_rejected_whole(node, pairs):
    enable(node)
    command(node, *pairs)
    assert node.joints['test_servo'].target_us == 1500.0


def test_disable_and_i2c_error_switch_signal_off(node):
    enable(node)
    assert enable(node, False).success
    assert (node.enabled, node.driver.off_count) == (False, 1)
    enable(node)
    command(node, ('test_servo', 0.1))
    node.driver.fail = True
    node.on_timer()
    assert (node.enabled, node.driver.off_count) == (False, 2)


def test_direction_and_validation():
    joint = Joint('a', 0, 1500.0, 1000.0, 2000.0, -1, 100.0)
    joint.set_target(1.0)
    assert joint.step(10.0) == 1400.0
    assert joint.angle_rad == 1.0
    joint = Joint('a', 0, 1500.0, 1000.0, 2000.0, -1, 100.0, center_angle_rad=2.0)
    assert joint.angle_rad == 2.0
    joint.set_target(3.0)
    assert joint.step(10.0) == 1400.0
    assert joint.angle_rad == 3.0
    with pytest.raises(ValueError):
        Joint('a', 16, 1500.0, 1000.0, 2000.0, 1, 100.0)
    with pytest.raises(ValueError):
        Joint('a', 0, 1500.0, 1600.0, 2000.0, 1, 100.0)
