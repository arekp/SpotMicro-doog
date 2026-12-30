"""Każdy sposób zatrzymania węzła musi wyłączyć sygnał serw."""

import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest
import rclpy
from sensor_msgs.msg import JointState
from std_srvs.srv import SetBool

FAKE_NODE = Path(__file__).with_name('fake_bus_node.py')


def wait_until(condition, timeout=10):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if condition():
            return True
        time.sleep(0.02)
    return False


def is_running(pid):
    try:
        return Path(f'/proc/{pid}/stat').read_text().rsplit(')', 1)[1].split()[0] != 'Z'
    except (FileNotFoundError, ProcessLookupError):
        return False


@pytest.fixture
def running(tmp_path):
    """Węzeł z włączonymi serwami, uruchomiony przez proces-rodzica jak w ros2 launch."""
    log = tmp_path / 'bus.log'
    log.touch()
    # Własna nazwa usługi, żeby test nie włączył innego, prawdziwego węzła.
    prefix = f'/shutdown_test_{os.getpid()}'
    service = f'{prefix}/enable_servos'
    topic = f'{prefix}/joint_commands'
    parent = subprocess.Popen(
        [sys.executable, '-c',
         'import subprocess, sys; p = subprocess.Popen(sys.argv[1:]); '
         'print(p.pid, flush=True); p.wait()',
         sys.executable, str(FAKE_NODE), '--ros-args', '-p', 'dry_run:=false',
         '-p', 'test_servo.calibrated:=true', '-r', f'joint_commands:={topic}',
         '-r', f'joint_states:={prefix}/joint_states', '-r', f'enable_servos:={service}'],
        stdout=subprocess.PIPE, text=True, env={**os.environ, 'FAKE_BUS_LOG': str(log)})
    pid = int(parent.stdout.readline())
    rclpy.init()
    client_node = rclpy.create_node('shutdown_test')
    client = client_node.create_client(SetBool, service)
    publisher = client_node.create_publisher(JointState, topic, 10)
    try:
        assert client.wait_for_service(timeout_sec=15)
        future = client.call_async(SetBool.Request(data=True))
        rclpy.spin_until_future_complete(client_node, future, timeout_sec=10)
        assert future.result().success
        assert wait_until(lambda: publisher.get_subscription_count() == 1)
        publisher.publish(JointState(name=['test_servo'], position=[0.1]))
        assert wait_until(lambda: 'pulse' in log.read_text())
        yield parent, pid, log
    finally:
        client_node.destroy_node()
        rclpy.shutdown()
        for leftover in (pid, parent.pid):
            if is_running(leftover):
                os.kill(leftover, signal.SIGKILL)
        parent.wait()


def assert_stopped_with_signal_off(pid, log):
    assert wait_until(lambda: not is_running(pid)), 'węzeł nadal działa'
    assert log.read_text().splitlines()[-2:] == ['byte 0xfd 0x10', 'close']


@pytest.mark.parametrize('signum', [signal.SIGINT, signal.SIGTERM, signal.SIGHUP])
def test_repeated_signals_do_not_interrupt_switching_off(running, signum):
    _, pid, log = running
    for _ in range(15):
        if is_running(pid):
            os.kill(pid, signum)
        time.sleep(0.03)
    assert_stopped_with_signal_off(pid, log)


def test_node_stops_when_parent_dies(running):
    parent, pid, log = running
    parent.kill()
    assert_stopped_with_signal_off(pid, log)
