#!/usr/bin/env python3
"""Powolny test jednego serwa (np. MG996R) na sterowniku PCA9685.

Przykład: python3 tools/servo_test.py --channel 0
Najpierw serwo ustawia się na środku, potem wychyla się w obie strony i wraca.
Po zakończeniu, także po Ctrl+C, sygnał sterujący jest wyłączany.
"""

import argparse
import signal
import sys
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

CENTER_US = 1500
MAX_SPAN_US = 500  # 1000-2000 us: ostrożny zakres do pierwszych testów
STEP_US = 10


class PCA9685:
    def __init__(self, bus, address=0x40):
        self.bus = bus
        self.address = address
        self._write(ALL_LED_OFF_H, FULL_OFF)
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

    def off(self, channel):
        self._write(LED0_ON_L + 4 * channel + 3, FULL_OFF)


def sweep(span_us):
    """Kolejne impulsy: środek, +span, -span, środek."""
    position = CENTER_US
    for target in (CENTER_US + span_us, CENTER_US - span_us, CENTER_US):
        while position != target:
            delta = max(-STEP_US, min(STEP_US, target - position))
            position += delta
            yield position


def run(driver, channel, span_us, delay_s):
    try:
        driver.set_pulse_us(channel, CENTER_US)
        time.sleep(1)
        for pulse_us in sweep(span_us):
            driver.set_pulse_us(channel, pulse_us)
            time.sleep(delay_s)
        time.sleep(0.5)
    finally:
        driver.off(channel)


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Test jednego serwa na PCA9685")
    parser.add_argument("--channel", type=int, required=True, help="kanał 0-15")
    parser.add_argument(
        "--span", type=int, default=200,
        help=f"wychylenie od środka w mikrosekundach, 1-{MAX_SPAN_US} (domyślnie 200)",
    )
    parser.add_argument("--address", type=lambda s: int(s, 0), default=0x40)
    parser.add_argument("--bus", type=int, default=1)
    args = parser.parse_args(argv)
    if not 0 <= args.channel <= 15:
        parser.error("--channel musi być z zakresu 0-15")
    if not 1 <= args.span <= MAX_SPAN_US:
        parser.error(f"--span musi być z zakresu 1-{MAX_SPAN_US}")
    return args


def main():
    args = parse_args()
    from smbus2 import SMBus

    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))
    try:
        with SMBus(args.bus) as bus:
            driver = PCA9685(bus, args.address)
            print(f"Kanał {args.channel}: środek, potem ±{args.span} us. Ctrl+C przerywa.")
            run(driver, args.channel, args.span, delay_s=0.03)
    except OSError as error:
        sys.exit(f"Błąd I2C: {error}. Odłącz zasilanie serwa i sprawdź przewody.")
    except KeyboardInterrupt:
        sys.exit("Przerwano, sygnał serwa wyłączony.")
    print("Gotowe, sygnał serwa wyłączony.")


if __name__ == "__main__":
    main()
