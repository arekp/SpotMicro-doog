import math

import pytest
import rclpy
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


@pytest.fixture
def node():
    rclpy.init()
    node = ServoNode(driver=FakeDriver())
    yield node
    node.destroy_node()
    rclpy.shutdown()


def enable(node, value=True):
    return node.on_enable(SetBool.Request(data=value), SetBool.Response())


def command(node, *pairs):
    node.on_command(JointState(
        name=[name for name, _ in pairs], position=[angle for _, angle in pairs]))


def test_no_signal_until_enabled(node):
    command(node, ('test_servo', 0.2))
    node.on_timer()
    assert node.driver.pulses == []
    assert enable(node).success
    assert node.driver.pulses == [(0, 1500.0)]


def test_moves_slowly_and_stops_at_limit(node):
    enable(node)
    command(node, ('test_servo', 3.0))
    for _ in range(100):
        node.on_timer()
    pulses = [pulse for _, pulse in node.driver.pulses]
    assert pulses[-1] == max(pulses) == 1700.0
    assert max(b - a for a, b in zip(pulses, pulses[1:])) <= 0.01 * 636.6 + 1e-6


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
    node.driver.fail = True
    node.on_timer()
    assert (node.enabled, node.driver.off_count) == (False, 2)


def test_direction_and_validation():
    joint = Joint('a', 0, 1500.0, 1000.0, 2000.0, -1, 100.0)
    joint.set_target(1.0)
    assert joint.step(10.0) == 1400.0
    assert joint.angle_rad == 1.0
    with pytest.raises(ValueError):
        Joint('a', 16, 1500.0, 1000.0, 2000.0, 1, 100.0)
    with pytest.raises(ValueError):
        Joint('a', 0, 1500.0, 1600.0, 2000.0, 1, 100.0)
