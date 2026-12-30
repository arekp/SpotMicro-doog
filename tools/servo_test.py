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
from pathlib import Path

# Wspólna obsługa płytki jest w pakiecie ROS 2, ale sama nie wymaga ROS 2.
sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "ros2_ws/src/spotmicro_servo"))
from spotmicro_servo.pca9685 import PCA9685  # noqa: E402

CENTER_US = 1500
MAX_SPAN_US = 500  # 1000-2000 us: ostrożny zakres do pierwszych testów
STEP_US = 10
STOP_SIGNALS = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)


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
        # Kolejne Ctrl+C nie może przerwać wyłączania sygnału.
        for signum in STOP_SIGNALS:
            signal.signal(signum, signal.SIG_IGN)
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

    # SIGHUP przychodzi po zerwaniu połączenia SSH.
    for signum in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(signum, lambda received, _frame: sys.exit(128 + received))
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
