"""Węzeł ROS 2, który zamienia kąty stawów na sygnały dla serw."""

import math
import os
import signal

import rclpy
from rclpy.executors import SingleThreadedExecutor
from rclpy.node import Node
from rclpy.signals import SignalHandlerOptions
from sensor_msgs.msg import JointState
from std_srvs.srv import SetBool

from spotmicro_servo.joint import Joint
from spotmicro_servo.pca9685 import PCA9685, DryRunDriver, open_bus

RATE_HZ = 50  # tyle samo, ile impulsów na sekundę dostaje serwo
START_INTERVAL_S = 1.0  # odstęp między włączaniem kolejnych serw


class ServoNode(Node):
    def __init__(self, driver=None, **kwargs):
        super().__init__('servo_node', **kwargs)
        self.enabled = False
        self.waiting = []  # serwa, które czekają na włączenie sygnału
        self.ticks_to_start = 0

        self.max_speed = self.declare_parameter('max_speed_rad_s', 0.5).value
        if not self.max_speed > 0:
            raise ValueError('max_speed_rad_s musi być większe od 0')
        names = self.declare_parameter('joint_names', ['test_servo']).value
        self.joints = {name: self._load_joint(name) for name in names}
        channels = [joint.channel for joint in self.joints.values()]
        if len(self.joints) != len(names) or len(set(channels)) != len(channels):
            raise ValueError('Nazwy i kanały serw nie mogą się powtarzać')

        dry_run = self.declare_parameter('dry_run', True).value
        bus_number = self.declare_parameter('i2c_bus', 1).value
        address = self.declare_parameter('i2c_address', 0x40).value
        self.bus = None
        if driver is None and dry_run:
            driver = DryRunDriver()
        elif driver is None:
            self.bus = open_bus(bus_number)
            driver = PCA9685(self.bus, address)
        self.driver = driver
        self.dry_run = dry_run

        self.state_pub = self.create_publisher(JointState, 'joint_states', 10)
        self.create_subscription(JointState, 'joint_commands', self.on_command, 10)
        self.create_service(SetBool, 'enable_servos', self.on_enable)
        self.create_timer(1 / RATE_HZ, self.on_timer)

        mode = 'na sucho, bez sprzętu' if dry_run else 'ze sprzętem'
        self.get_logger().info(
            f'Tryb {mode}. Serwa wyłączone: {", ".join(self.joints)}')

    def _load_joint(self, name):
        def param(key, default):
            return self.declare_parameter(f'{name}.{key}', default).value

        return Joint(
            name=name,
            channel=param('channel', 0),
            center_us=param('center_us', 1500.0),
            min_us=param('min_us', 1300.0),
            max_us=param('max_us', 1700.0),
            direction=param('direction', 1),
            us_per_rad=param('us_per_rad', 636.6),
            calibrated=param('calibrated', False),
            center_angle_rad=param('center_angle_rad', 0.0),
        )

    def on_command(self, msg):
        if not self.enabled:
            self.get_logger().warning(
                'Pomijam polecenie: serwa są wyłączone', throttle_duration_sec=2.0)
            return
        # Błędne polecenie odrzucamy w całości, żeby pies nie wykonał jego połowy.
        if len(msg.name) != len(msg.position):
            self.get_logger().error('Pomijam polecenie: różna liczba nazw i kątów')
            return
        unknown = [name for name in msg.name if name not in self.joints]
        if unknown:
            self.get_logger().error(f'Pomijam polecenie: nieznane serwa {unknown}')
            return
        if not all(math.isfinite(angle) for angle in msg.position):
            self.get_logger().error('Pomijam polecenie: kąt nie jest liczbą')
            return
        uncalibrated = [name for name in msg.name if not self.joints[name].calibrated]
        if uncalibrated and not self.dry_run:
            self.get_logger().error(
                f'Pomijam polecenie: serwa bez kalibracji {uncalibrated}')
            return
        for name, angle in zip(msg.name, msg.position):
            if not self.joints[name].active and name not in self.waiting:
                self.waiting.append(name)
            if not self.joints[name].set_target(angle):
                self.get_logger().warning(
                    f'{name}: kąt {angle:.2f} rad poza zakresem, przycinam do granicy')

    def on_enable(self, request, response):
        if request.data and not self.enabled:
            for joint in self.joints.values():
                joint.reset()
            self.waiting.clear()
            self.ticks_to_start = 0
            self.enabled = True
            response.success = True
            response.message = (
                'Serwa gotowe. Każde ustawi się na środku po swoim pierwszym poleceniu')
        elif request.data:
            response.success = True
            response.message = 'Serwa były już gotowe'
        else:
            response.success = self.disable()
            response.message = (
                'Serwa wyłączone' if response.success
                else 'Błąd I2C: odłącz zasilanie serw')
        self.get_logger().info(response.message)
        return response

    def on_timer(self):
        if not self.enabled:
            return
        # Serwa włączamy po kolei: każde skacze na środek i pobiera wtedy duży prąd.
        self.ticks_to_start = max(0, self.ticks_to_start - 1)
        if self.waiting and self.ticks_to_start == 0:
            self.joints[self.waiting.pop(0)].active = True
            self.ticks_to_start = round(START_INTERVAL_S * RATE_HZ)
        else:
            for joint in self._active_joints():
                joint.step(self.max_speed / RATE_HZ)
        active = self._active_joints()
        if not active or not self._send_pulses():
            return
        state = JointState()
        state.header.stamp = self.get_clock().now().to_msg()
        state.name = [joint.name for joint in active]
        state.position = [joint.angle_rad for joint in active]
        self.state_pub.publish(state)

    def _active_joints(self):
        return [joint for joint in self.joints.values() if joint.active]

    def _send_pulses(self):
        try:
            for joint in self._active_joints():
                self.driver.set_pulse_us(joint.channel, joint.pulse_us)
        except OSError as error:
            self.get_logger().error(f'Błąd I2C: {error}. Wyłączam serwa.')
            self.disable()
            return False
        return True

    def disable(self):
        """Wyłącza sygnał wszystkich serw. Zwraca False przy błędzie I2C."""
        self.enabled = False
        try:
            self.driver.all_off()
        except OSError as error:
            # Po zamknięciu ROS 2 logger może już nie działać.
            print(f'Nie udało się wyłączyć sygnału ({error}). Odłącz zasilanie serw.')
            return False
        return True

    def destroy_node(self):
        self.disable()
        if self.bus is not None:
            self.bus.close()
        super().destroy_node()


def main():
    # Sygnał zatrzymania tylko ustawia flagę. Nie przerywa kodu w dowolnym miejscu,
    # więc nawet kilka sygnałów naraz nie zatrzyma wyłączania serw w połowie.
    stop_signals = []
    for signum in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(signum, lambda received, _frame: stop_signals.append(received))
    parent_pid = os.getppid()

    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node = None
    try:
        node = ServoNode()
        executor = SingleThreadedExecutor()
        executor.add_node(node)
        # Zmiana rodzica oznacza, że ros2 launch, ros2 run albo terminal zniknął.
        while not stop_signals and os.getppid() == parent_pid:
            executor.spin_once(timeout_sec=0.1)
    finally:
        if node is not None:
            node.destroy_node()
        rclpy.try_shutdown()


if __name__ == '__main__':
    main()
