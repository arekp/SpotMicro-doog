"""Jedno serwo: przeliczanie kąta na impuls, granice i ograniczenie prędkości."""

from dataclasses import dataclass


@dataclass
class Joint:
    name: str
    channel: int
    center_us: float
    min_us: float
    max_us: float
    direction: int
    us_per_rad: float
    calibrated: bool = False
    center_angle_rad: float = 0.0  # kąt stawu przy impulsie center_us

    def __post_init__(self):
        if not 0 <= self.channel <= 15:
            raise ValueError(f'{self.name}: channel musi być z zakresu 0-15')
        if not 500 <= self.min_us <= self.center_us <= self.max_us <= 2500:
            raise ValueError(
                f'{self.name}: wymagane 500 <= min_us <= center_us <= max_us <= 2500')
        if self.direction not in (1, -1):
            raise ValueError(f'{self.name}: direction musi być 1 albo -1')
        if not self.us_per_rad > 0:
            raise ValueError(f'{self.name}: us_per_rad musi być większe od 0')
        self.reset()

    def reset(self):
        """Wraca do środka, bez sygnału."""
        self.active = False
        self.pulse_us = self.center_us
        self.target_us = self.center_us

    def set_target(self, angle_rad):
        """Ustawia cel. Zwraca False, gdy kąt trzeba było przyciąć do granicy."""
        offset = angle_rad - self.center_angle_rad
        wanted = self.center_us + self.direction * offset * self.us_per_rad
        self.target_us = min(self.max_us, max(self.min_us, wanted))
        return self.target_us == wanted

    def step(self, max_step_rad):
        """Przesuwa impuls w stronę celu, najwyżej o max_step_rad."""
        limit = max_step_rad * self.us_per_rad
        self.pulse_us += max(-limit, min(limit, self.target_us - self.pulse_us))
        return self.pulse_us

    @property
    def angle_rad(self):
        offset = self.direction * (self.pulse_us - self.center_us) / self.us_per_rad
        return self.center_angle_rad + offset
