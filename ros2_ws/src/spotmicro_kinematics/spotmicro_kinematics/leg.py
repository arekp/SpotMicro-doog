"""Kinematyka jednej nogi. Ten plik nie zależy od ROS 2 i niczym nie rusza.

Położenie stopy liczymy od osi biodra, w metrach:
  x do przodu, y na zewnątrz psa, z do góry (stopa ma więc z ujemne).

Kąty w radianach, zgodnie z kalibracją serw:
  hip    0 = noga pionowo patrząc z przodu, plus na zewnątrz
  thigh  0 = udo prostopadle do korpusu, plus do przodu
  knee   0 = noga prosta, plus zgięcie goleni do przodu

"Na zewnątrz" jest po lewej i prawej stronie psa lustrzane, więc te same wzory
działają dla wszystkich nóg.
"""

import math
from typing import NamedTuple


class Angles(NamedTuple):
    hip: float
    thigh: float
    knee: float


class Leg:
    def __init__(self, thigh_m, shin_m, hip_offset_m, limits=None):
        """limits: słownik {'hip': (min, max), ...} w radianach albo None."""
        if thigh_m <= 0 or shin_m <= 0 or hip_offset_m < 0:
            raise ValueError('Wymiary nogi muszą być dodatnie')
        self.thigh_m = thigh_m
        self.shin_m = shin_m
        self.hip_offset_m = hip_offset_m
        self.limits = limits or {}

    def foot(self, angles):
        """Kąty -> położenie stopy (kinematyka prosta)."""
        hip, thigh, knee = angles
        x = self.thigh_m * math.sin(thigh) + self.shin_m * math.sin(thigh + knee)
        down = self.thigh_m * math.cos(thigh) + self.shin_m * math.cos(thigh + knee)
        y = self.hip_offset_m * math.cos(hip) + down * math.sin(hip)
        z = self.hip_offset_m * math.sin(hip) - down * math.cos(hip)
        return x, y, z

    def angles(self, x, y, z):
        """Położenie stopy -> kąty (kinematyka odwrotna).

        Zgłasza ValueError, gdy stopa jest poza zasięgiem albo któryś staw
        wyszedłby poza skalibrowane granice. Niczego nie przycina po cichu.
        """
        if not all(math.isfinite(value) for value in (x, y, z)):
            raise ValueError('Położenie stopy nie jest liczbą')
        # Patrząc z przodu: odejmij przesunięcie nogi od osi biodra.
        down_squared = y * y + z * z - self.hip_offset_m ** 2
        if down_squared <= 0:
            raise ValueError('Stopa jest za blisko osi biodra')
        down = math.sqrt(down_squared)
        hip = math.atan2(down * y + self.hip_offset_m * z, self.hip_offset_m * y - down * z)

        # Patrząc z boku: trójkąt udo - goleń - odcinek od biodra do stopy.
        cos_knee = ((x * x + down_squared - self.thigh_m ** 2 - self.shin_m ** 2)
                    / (2 * self.thigh_m * self.shin_m))
        if not -1 - 1e-9 <= cos_knee <= 1 + 1e-9:
            raise ValueError('Stopa jest poza zasięgiem nogi')
        knee = math.acos(max(-1.0, min(1.0, cos_knee)))
        thigh = math.atan2(x, down) - math.atan2(
            self.shin_m * math.sin(knee), self.thigh_m + self.shin_m * math.cos(knee))
        result = Angles(hip, thigh, knee)
        self.check(result)
        return result

    def check(self, angles):
        for name, (low, high) in self.limits.items():
            value = getattr(angles, name)
            if not low - 1e-9 <= value <= high + 1e-9:
                raise ValueError(
                    f'{name}: potrzeba {math.degrees(value):.0f} stopni, a granice to '
                    f'{math.degrees(low):.0f} do {math.degrees(high):.0f}')


def joint_limits(servo):
    """Granice kąta (min, max) z ustawień jednego serwa w servos.yaml."""
    if not servo.get('calibrated'):
        raise ValueError('Serwo nie jest skalibrowane')
    ends = [
        servo.get('center_angle_rad', 0.0)
        + servo['direction'] * (servo[key] - servo['center_us']) / servo['us_per_rad']
        for key in ('min_us', 'max_us')
    ]
    return min(ends), max(ends)


def make_leg(geometry, servos, prefix):
    """Tworzy nogę z wymiarów i ustawień serw o nazwach np. front_right_hip."""
    limits = {name: joint_limits(servos[f'{prefix}_{name}']) for name in Angles._fields}
    return Leg(geometry['thigh_m'], geometry['shin_m'], geometry['hip_offset_m'], limits)
