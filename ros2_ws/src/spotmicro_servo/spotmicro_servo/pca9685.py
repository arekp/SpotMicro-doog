"""Obsługa płytki PCA9685 przez I2C. Ten plik nie zależy od ROS 2."""

import fcntl
import time

MODE1 = 0x00
LED0_ON_L = 0x06
ALL_LED_OFF_H = 0xFD
PRESCALE = 0xFE

MODE1_AUTO_INCREMENT = 0x20
MODE1_SLEEP = 0x10
FULL_OFF = 0x10

OSCILLATOR_HZ = 25_000_000
PWM_HZ = 50
PERIOD_US = 1_000_000 / PWM_HZ


def open_bus(number):
    """Otwiera I2C tylko dla jednego naszego programu naraz."""
    from smbus2 import SMBus

    bus = SMBus(number)
    try:
        fcntl.flock(bus.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        bus.close()
        raise RuntimeError('Płytką steruje już inny program. Najpierw go zatrzymaj.') from None
    return bus


class PCA9685:
    def __init__(self, bus, address=0x40):
        self.bus = bus
        self.address = address
        self.all_off()
        # Częstotliwość można zmienić tylko w trybie uśpienia.
        self._write(MODE1, MODE1_AUTO_INCREMENT | MODE1_SLEEP)
        self._write(PRESCALE, round(OSCILLATOR_HZ / (4096 * PWM_HZ)) - 1)
        self._write(MODE1, MODE1_AUTO_INCREMENT)
        time.sleep(0.005)

    def _write(self, register, value):
        self.bus.write_byte_data(self.address, register, value)

    def set_pulse_us(self, channel, pulse_us):
        ticks = round(pulse_us * 4096 / PERIOD_US)
        self.bus.write_i2c_block_data(
            self.address,
            LED0_ON_L + 4 * channel,
            [0, 0, ticks & 0xFF, ticks >> 8],
        )

    def all_off(self):
        """Wyłącza wszystkie kanały.

        Nie wysyłaj przedtem bardzo krótkiego impulsu "na uspokojenie": serwo może
        go odczytać jako polecenie jazdy na sam koniec zakresu.
        """
        self._write(ALL_LED_OFF_H, FULL_OFF)


class DryRunDriver:
    """Udaje płytkę: niczego nie wysyła, więc żadne serwo się nie ruszy."""

    def set_pulse_us(self, channel, pulse_us):
        pass

    def all_off(self):
        pass
