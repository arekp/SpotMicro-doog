"""Powoli podnosi i opuszcza stopę jednej nogi. Pies musi stać na stojaku."""

import argparse
import sys

from rclpy.utilities import remove_ros_args

from spotmicro_motion.leg_motion import (
    add_common_arguments, ease, poses_for_path, run_motion, sample_count)


def plan(leg, low_mm, high_mm, seconds):
    """Kąty jednego cyklu: stopa w dole, w górze i znowu w dole."""
    if not high_mm < low_mm:
        raise ValueError('Podniesiona stopa musi być bliżej biodra niż opuszczona')
    count = sample_count(2 * seconds)
    return poses_for_path(leg, [
        (0.0, low_mm - ease(2 * i / count) * (low_mm - high_mm)) for i in range(count + 1)])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--low', type=float, default=205, help='opuszczona stopa, mm pod biodrem')
    parser.add_argument('--high', type=float, default=185, help='podniesiona stopa, mm pod biodrem')
    parser.add_argument('--seconds', type=float, default=3, help='czas ruchu w jedną stronę')
    add_common_arguments(parser)
    args = parser.parse_args(remove_ros_args(sys.argv)[1:])
    run_motion(args, lambda leg: plan(leg, args.low, args.high, args.seconds))


if __name__ == '__main__':
    main()
