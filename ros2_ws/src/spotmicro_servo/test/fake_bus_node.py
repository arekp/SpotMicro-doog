"""Uruchamia prawdziwy węzeł z podrobionym smbus2. Zapisuje każdy zapis do pliku."""

import os
import sys
import time
import types


class SMBus:
    def __init__(self, bus):
        self.log = open(os.environ['FAKE_BUS_LOG'], 'a', buffering=1)
        self.fd = self.log.fileno()

    def write_byte_data(self, address, register, value):
        time.sleep(0.2)  # wolne wyłączanie, żeby kolejne sygnały trafiły w jego środek
        self.log.write(f'byte {register:#x} {value:#x}\n')

    def write_i2c_block_data(self, address, register, data):
        self.log.write('pulse\n')

    def close(self):
        self.log.write('close\n')


# Podmiana przed importem węzła: test nigdy nie dotyka prawdziwej płytki.
sys.modules['smbus2'] = types.SimpleNamespace(SMBus=SMBus)

from spotmicro_servo.servo_node import main  # noqa: E402

main()
