"""Liczy kąty nogi dla podanego położenia stopy. Tylko wypisuje, niczym nie rusza."""

import argparse
import math
import sys
from pathlib import Path

import yaml

from spotmicro_kinematics.leg import make_leg


def load_leg(prefix):
    from ament_index_python.packages import get_package_share_directory

    def read(package, name):
        path = Path(get_package_share_directory(package)) / 'config' / name
        return yaml.safe_load(path.read_text())

    servos = read('spotmicro_servo', 'servos.yaml')['servo_node']['ros__parameters']
    return make_leg(read('spotmicro_kinematics', 'leg_geometry.yaml'), servos, prefix)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--down', type=float, required=True,
                        help='ile mm stopa jest poniżej osi biodra')
    parser.add_argument('--forward', type=float, default=0.0,
                        help='ile mm stopa jest z przodu osi biodra (minus: z tyłu)')
    parser.add_argument('--out', type=float, default=0.0,
                        help='ile mm na zewnątrz od pionowo ustawionej nogi')
    parser.add_argument('--leg', default='front_right')
    args = parser.parse_args()

    try:
        leg = load_leg(args.leg)
    except KeyError as error:
        sys.exit(f'Brak kalibracji: {error}')
    try:
        angles = leg.angles(
            args.forward / 1000, leg.hip_offset_m + args.out / 1000, -args.down / 1000)
    except ValueError as error:
        sys.exit(f'Nie da się tak ustawić stopy. {error}')
    for name, value in angles._asdict().items():
        print(f'{args.leg}_{name}: {value:.3f} rad ({math.degrees(value):.0f} stopni)')


if __name__ == '__main__':
    main()
