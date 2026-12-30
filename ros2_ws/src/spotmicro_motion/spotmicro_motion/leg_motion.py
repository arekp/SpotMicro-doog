"""Wspólna część ruchów nogi: sprawdzanie całej ścieżki i bezpieczne wysyłanie kątów."""

import math
import sys
import time

import rclpy
from rclpy.executors import ExternalShutdownException, SingleThreadedExecutor
from rclpy.node import Node
from sensor_msgs.msg import JointState

from spotmicro_kinematics.leg_angles import load_leg

RATE_HZ = 20
MAX_JOINT_SPEED = 0.2  # rad/s, trochę mniej niż max_speed:=0.25 w węźle serw
STATE_TIMEOUT_S = 0.5  # po takiej ciszy uznajemy, że węzeł serw nie działa
ORDER = ('knee', 'thigh', 'hip')  # w tej kolejności stawy się włączają


def sample_count(seconds):
    if not 0 < seconds <= 60:
        raise ValueError('Czas ruchu musi być większy od 0 i nie dłuższy niż 60 s')
    return max(2, round(seconds * RATE_HZ))


def ease(part):
    """Zamienia równy upływ czasu 0-1 na ruch z łagodnym startem i końcem."""
    return (1 - math.cos(math.pi * part)) / 2


def poses_for_path(leg, points):
    """Zamienia punkty (do przodu mm, w dół mm) na kąty.

    Liczy i sprawdza cały ruch z góry, więc noga nie zacznie czegoś,
    czego nie może skończyć.
    """
    poses = [leg.angles(forward / 1000, leg.hip_offset_m, -down / 1000)
             for forward, down in points]
    speed = max(abs(b - a) for old, new in zip(poses, poses[1:])
                for a, b in zip(old, new)) * RATE_HZ
    if speed > MAX_JOINT_SPEED:
        raise ValueError(
            f'Za szybko: {speed:.2f} rad/s, a dozwolone {MAX_JOINT_SPEED}. Zwiększ --seconds')
    return poses


class FootMover(Node):
    def __init__(self, prefix, **kwargs):
        super().__init__('leg_motion', **kwargs)
        self.names = {joint: f'{prefix}_{joint}' for joint in ORDER}
        self.state = {}
        self.state_time = None
        self.publisher = self.create_publisher(JointState, 'joint_commands', 10)
        self.create_subscription(JointState, 'joint_states', self.on_state, 10)
        self.executor_ = SingleThreadedExecutor()
        self.executor_.add_node(self)

    def on_state(self, msg):
        self.state = dict(zip(msg.name, msg.position))
        self.state_time = time.monotonic()

    def send(self, pose):
        message = JointState()
        message.header.stamp = self.get_clock().now().to_msg()
        message.name = [self.names[joint] for joint in ORDER]
        message.position = [getattr(pose, joint) for joint in ORDER]
        self.publisher.publish(message)

    def spin_until(self, end):
        while (left := end - time.monotonic()) > 0:
            self.executor_.spin_once(timeout_sec=left)

    def wait_for(self, condition, timeout):
        end = time.monotonic() + timeout
        while not condition():
            if time.monotonic() > end:
                return False
            self.executor_.spin_once(timeout_sec=0.05)
        return True

    def state_is_fresh(self):
        return (self.state_time is not None
                and time.monotonic() - self.state_time < STATE_TIMEOUT_S)

    def reached(self, pose):
        return all(
            abs(self.state.get(self.names[joint], math.inf) - getattr(pose, joint)) < 0.01
            for joint in ORDER)

    def move(self, poses, cycles):
        """Wykonuje ruch. RuntimeError oznacza, że przestał wysyłać polecenia."""
        if not self.wait_for(lambda: self.publisher.get_subscription_count() > 0, 5):
            raise RuntimeError('Węzeł serw nie działa. Uruchom servo.launch.py.')
        if self.publisher.get_subscription_count() > 1 or self.count_publishers(
                'joint_commands') > 1:
            raise RuntimeError('Działa drugi węzeł serw albo inny program ruchu. Zatrzymaj go.')

        self.get_logger().info('Pozycja startowa. Pierwsze ruchy stawów mogą być szybkie.')
        self.send(poses[0])
        if not self.wait_for(self.state_is_fresh, 3):
            raise RuntimeError('Serwa się nie włączyły. Najpierw wywołaj /enable_servos.')
        if not self.wait_for(lambda: self.reached(poses[0]) or not self.state_is_fresh(), 30):
            raise RuntimeError('Noga nie doszła do pozycji startowej.')
        self.spin_until(time.monotonic() + 1)

        for cycle in range(cycles):
            self.get_logger().info(f'Cykl {cycle + 1} z {cycles}')
            start = time.monotonic()
            for i, pose in enumerate(poses):
                self.spin_until(start + i / RATE_HZ)
                if not self.state_is_fresh():
                    raise RuntimeError('Węzeł serw zamilkł. Przerywam ruch.')
                self.send(pose)
        if not self.wait_for(lambda: self.reached(poses[-1]), 3):
            raise RuntimeError('Noga nie doszła do pozycji końcowej.')


def add_common_arguments(parser):
    parser.add_argument('--cycles', type=int, default=3, choices=range(1, 11), metavar='1-10')
    parser.add_argument('--leg', default='front_right')


def run_motion(args, plan):
    """Planuje ruch funkcją plan(leg), wykonuje go i kończy program."""
    try:
        poses = plan(load_leg(args.leg))
    except KeyError as error:
        sys.exit(f'Brak kalibracji: {error}')
    except ValueError as error:
        sys.exit(f'Nie zaczynam ruchu. {error}')

    rclpy.init()
    node = FootMover(args.leg)
    problem = None
    try:
        node.move(poses, args.cycles)
    except RuntimeError as error:
        problem = str(error)
    except (KeyboardInterrupt, ExternalShutdownException):
        problem = 'Przerwano.'
    finally:
        node.destroy_node()
        rclpy.try_shutdown()
    print('Jeśli serwa są włączone, noga nadal trzyma ostatnią pozycję. '
          'Wyłącz je przez /enable_servos albo odłącz 6 V.')
    if problem:
        sys.exit(problem)
