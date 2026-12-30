"""Powoli podnosi i opuszcza stopę jednej nogi. Pies musi stać na stojaku."""

import argparse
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


def plan(leg, low_mm, high_mm, seconds):
    """Kąty jednego cyklu: stopa w dole, w górze i znowu w dole.

    Liczy i sprawdza cały ruch z góry, więc noga nie zacznie czegoś,
    czego nie może skończyć.
    """
    if not high_mm < low_mm:
        raise ValueError('Podniesiona stopa musi być bliżej biodra niż opuszczona')
    if not seconds > 0:
        raise ValueError('Czas ruchu musi być większy od 0')
    count = max(2, round(2 * seconds * RATE_HZ))
    poses = []
    for i in range(count + 1):
        lift = (1 - math.cos(2 * math.pi * i / count)) / 2  # łagodny start i koniec
        down = low_mm - lift * (low_mm - high_mm)
        poses.append(leg.angles(0.0, leg.hip_offset_m, -down / 1000))
    speed = max(abs(b - a) for old, new in zip(poses, poses[1:])
                for a, b in zip(old, new)) * RATE_HZ
    if speed > MAX_JOINT_SPEED:
        raise ValueError(
            f'Za szybko: {speed:.2f} rad/s, a dozwolone {MAX_JOINT_SPEED}. Zwiększ --seconds')
    return poses


class FootMover(Node):
    def __init__(self, prefix, **kwargs):
        super().__init__('foot_updown', **kwargs)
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


def parse_args(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--low', type=float, default=205, help='opuszczona stopa, mm pod biodrem')
    parser.add_argument('--high', type=float, default=185, help='podniesiona stopa, mm pod biodrem')
    parser.add_argument('--seconds', type=float, default=3, help='czas ruchu w jedną stronę')
    parser.add_argument('--cycles', type=int, default=3, choices=range(1, 11), metavar='1-10')
    parser.add_argument('--leg', default='front_right')
    return parser.parse_args(argv)


def main():
    args = parse_args(rclpy.utilities.remove_ros_args(sys.argv)[1:])
    try:
        poses = plan(load_leg(args.leg), args.low, args.high, args.seconds)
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


if __name__ == '__main__':
    main()
