import pytest

from spotmicro_servo import pca9685


class FakeBus:
    def __init__(self):
        self.writes = []
        self.fail_block = False

    def write_byte_data(self, address, register, value):
        self.writes.append((register, value))

    def write_i2c_block_data(self, address, register, data):
        if self.fail_block:
            raise OSError('brak odpowiedzi')
        self.writes.append((register, data[2] | data[3] << 8))


@pytest.fixture
def driver(monkeypatch):
    bus = FakeBus()
    monkeypatch.setattr(pca9685.time, 'sleep', lambda s: bus.writes.append(('sleep', s)))
    driver = pca9685.PCA9685(bus)
    return driver


def test_starts_at_50hz_with_everything_off(driver):
    assert driver.bus.writes[:4] == [(0xFD, 0x10), (0x00, 0x30), (0xFE, 121), (0x00, 0x20)]


def test_pulse_is_not_cut_when_switching_off(driver):
    driver.set_pulse_us(2, 1500)
    driver.bus.writes.clear()
    driver.all_off()
    assert driver.bus.writes == [(0x0E, 1), ('sleep', pca9685.SETTLE_S), (0xFD, 0x10)]


def test_full_off_is_sent_even_after_an_error(driver):
    driver.set_pulse_us(0, 1500)
    driver.bus.fail_block = True
    with pytest.raises(OSError):
        driver.all_off()
    assert driver.bus.writes[-1] == (0xFD, 0x10)
