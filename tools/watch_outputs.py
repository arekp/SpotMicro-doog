#!/usr/bin/env python3
"""Pokazuje, które wyjścia PCA9685 mają teraz sygnał i jaki. Tylko czyta, niczym nie rusza.

python3 tools/watch_outputs.py              # jeden odczyt
python3 tools/watch_outputs.py --seconds 40 # każda zmiana przez 40 sekund
"""

import argparse
import time

LED0_OFF_L = 0x08  # rejestry końca impulsu, po cztery bajty na kanał
FULL_OFF = 0x10
PERIOD_US = 20_000  # 50 Hz


def active_outputs(bus, address):
    """Zwraca {kanał: impuls w us} dla wyjść, które nie są wyłączone."""
    result = {}
    for channel in range(16):
        low, high = bus.read_i2c_block_data(address, LED0_OFF_L + 4 * channel, 2)
        if not high & FULL_OFF:
            result[channel] = round(((high & 0x0F) * 256 + low) * PERIOD_US / 4096)
    return result


def main():
    parser = argparse.ArgumentParser(description="Podgląd wyjść PCA9685, tylko odczyt")
    parser.add_argument("--seconds", type=float, default=0, help="jak długo obserwować")
    parser.add_argument("--address", type=lambda s: int(s, 0), default=0x40)
    parser.add_argument("--bus", type=int, default=1)
    args = parser.parse_args()

    from smbus2 import SMBus
    with SMBus(args.bus) as bus:
        end = time.monotonic() + args.seconds
        last = None
        while True:
            now = active_outputs(bus, args.address)
            if now != last:
                print(time.strftime("%H:%M:%S"), now or "wszystkie wyjścia wyłączone", flush=True)
                last = now
            if time.monotonic() >= end:
                return
            time.sleep(0.05)


if __name__ == "__main__":
    main()
