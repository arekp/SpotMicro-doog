"""Wykonuje powolny krok jedną nogą w powietrzu. Pies musi stać na stojaku."""

import argparse
import math
import sys

from rclpy.utilities import remove_ros_args

from spotmicro_motion.leg_motion import (
    add_common_arguments, ease, poses_for_path, run_motion, sample_count)


def path(height_mm, length_mm, lift_mm, seconds):
    """Punkty (do przodu mm, w dół mm) jednego kroku.

    Faza przeniesienia: stopa z tyłu idzie łukiem w górę, do przodu i w dół.
    Faza podparcia: stopa wraca do tyłu po prostej. Na podłodze ta część
    przesuwałaby psa do przodu.
    """
    if not (length_mm > 0 and lift_mm > 0):
        raise ValueError('Długość kroku i wysokość podniesienia muszą być większe od 0')
    count = sample_count(seconds)
    points = []
    for i in range(count + 1):
        part = ease(i / count)
        points.append((
            length_mm * (part - 0.5), height_mm - lift_mm * math.sin(math.pi * part)))
    for i in range(1, count + 1):
        points.append((length_mm * (0.5 - ease(i / count)), height_mm))
    return points


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--height', type=float, default=205, help='stopa na dole, mm pod biodrem')
    parser.add_argument('--length', type=float, default=30, help='długość kroku w mm')
    parser.add_argument('--lift', type=float, default=20, help='podniesienie stopy w mm')
    parser.add_argument('--seconds', type=float, default=5, help='czas każdej z dwóch faz')
    add_common_arguments(parser)
    args = parser.parse_args(remove_ros_args(sys.argv)[1:])
    run_motion(args, lambda leg: poses_for_path(
        leg, path(args.height, args.length, args.lift, args.seconds)))


if __name__ == '__main__':
    main()
