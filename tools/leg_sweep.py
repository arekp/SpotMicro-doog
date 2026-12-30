#!/usr/bin/env python3
"""Prowadzi jeden staw przez listę impulsów i zatrzymuje się na zdjęcia.

Ruch:   python3 tools/leg_sweep.py --joint rear_right_knee --pulses 1500 1550
Kąty:   python3 tools/leg_sweep.py --joint rear_right_knee --angles 1500=17 2200=80
Próba:  dopisz --dry-run (nic nie trafia do płytki ani do pliku kalibracji)

Po pierwszym impulsie sygnał jest wyłączony, aż ktoś potwierdzi, że noga
niczego nie dotknęła. Dalej staw jedzie krokami po 10 us. Program nie
zastępuje wyłącznika zasilania serw, który musi być zawsze pod ręką.
"""

import argparse
import os
import signal
import sys
import tempfile
import termios
import time
import tty
from pathlib import Path

import servo_jog
from servo_jog import (HIGHEST_US, HOLD_STEP_S, LOWEST_US, PWM_HZ, QUIET_S, ROOT, STEP_US,
                       Calibration, DryRunBoard, describe_fit, fit_poses, read_key, to_yaml)

PHOTO_S = 60  # najdłuższe trzymanie na zdjęcie, potem sygnał się wyłącza
MAX_MOVE_S = 10  # najdłuższy ruch po jednym klawiszu
MAX_MOVE_US = round(MAX_MOVE_S / HOLD_STEP_S) * STEP_US
MAX_FIT_ERROR_DEG = 3

LEGS = {"front_right": 0, "front_left": 4, "rear_right": 8, "rear_left": 12}
JOINTS = {f"{leg}_{part}": first + offset for leg, first in LEGS.items()
          for offset, part in enumerate(("hip", "thigh", "knee"))}
STOP_SIGNALS = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP, signal.SIGQUIT, signal.SIGTSTP)


class Stopped(Exception):
    """Ruch przerwany przez człowieka, sygnał systemowy albo limit czasu."""


def check_pulses(pulses, saved):
    """Zgłasza ValueError, zanim cokolwiek się ruszy."""
    low = max(LOWEST_US, saved.get("min_us", LOWEST_US))
    high = min(HIGHEST_US, saved.get("max_us", HIGHEST_US))
    for pulse in pulses:
        if not low <= pulse <= high:
            raise ValueError(f"Impuls {pulse} us jest poza zakresem {low}-{high} us")
    for old, new in zip(pulses, pulses[1:]):
        if old == new:
            raise ValueError(f"Impuls {new} us jest podany dwa razy z rzędu")
        if abs(new - old) > MAX_MOVE_US:
            raise ValueError(f"Z {old} do {new} us jest za daleko na jeden odcinek, "
                             f"dodaj przystanek (najwyżej {MAX_MOVE_US} us)")


class Sweep:
    def __init__(self, board, channel, should_stop, read=read_key, clock=time.monotonic,
                 sleep=time.sleep):
        self.board = board
        self.channel = channel
        self.should_stop = should_stop
        self.read = read
        self.clock = clock
        self.sleep = sleep
        self.reached = []

    def key(self, timeout):
        if self.should_stop():
            raise Stopped("Program dostał polecenie zakończenia.")
        key = self.read(timeout)
        if self.should_stop():
            raise Stopped("Program dostał polecenie zakończenia.")
        return key

    def drain(self, deadline):
        """Pomija wciśnięte wcześniej klawisze, ale x i q nadal kończą."""
        while (key := self.key(QUIET_S)) is not None:
            if key in "xq":
                raise Stopped("Zatrzymano klawiszem.")
            if self.clock() >= deadline:
                raise Stopped("Klawisz jest cały czas wciśnięty.")

    def wait_for(self, wanted, seconds):
        deadline = self.clock() + seconds
        self.drain(deadline)
        while self.clock() < deadline:
            key = self.key(0.1)
            if key is None:
                continue
            if key not in wanted:
                raise Stopped("Zatrzymano klawiszem.")
            self.drain(deadline)
            return
        raise Stopped(f"Minęło {seconds:g} s.")

    def first_pulse(self, pulse):
        try:
            self.board.set_pulse_us(self.channel, pulse)
            self.sleep(1 / PWM_HZ)
        finally:
            self.board.all_off()

    def move(self, start, target):
        """Jedzie krokami. Każdy klawisz w trakcie zatrzymuje ruch."""
        pulse = start
        while pulse != target:
            pulse += max(-STEP_US, min(STEP_US, target - pulse))
            self.board.set_pulse_us(self.channel, pulse)
            end = self.clock() + HOLD_STEP_S
            while (left := end - self.clock()) > 0:
                if self.key(left) is not None:
                    raise Stopped(f"Zatrzymano klawiszem przy {pulse} us.")

    def run(self, pulses):
        """Przechodzi całą listę. Sygnał jest wyłączony także po każdym błędzie."""
        try:
            print(f"Enter wyśle jeden impuls {pulses[0]} us. Staw może skoczyć szybko i daleko.")
            self.wait_for("\r\n", PHOTO_S)
            self.first_pulse(pulses[0])
            print("Sygnał wyłączony. Czy noga niczego nie dotknęła i nic nie buczało?\n"
                  "t = wszystko dobrze, każdy inny klawisz kończy.")
            self.wait_for("t", float("inf"))
            position = pulses[0]
            self.board.set_pulse_us(self.channel, position)
            for number, target in enumerate(pulses, 1):
                self.move(position, target)
                position = target
                self.reached.append(target)
                last = number == len(pulses)
                print(f"ZDJĘCIE {number} z {len(pulses)}: trzymam {target} us najwyżej "
                      f"{PHOTO_S} s. Enter = "
                      + ("koniec." if last else f"powoli do {pulses[number]} us.")
                      + " Inny klawisz wyłącza.")
                self.wait_for("\r\n", PHOTO_S)
        finally:
            self.board.all_off()


def parse_angle(text):
    pulse, _, angle = text.partition("=")
    try:
        result = int(pulse), float(angle)
    except ValueError:
        raise argparse.ArgumentTypeError(f"'{text}', a ma być np. 1500=17.5") from None
    if not -180 <= result[1] <= 180:
        raise argparse.ArgumentTypeError("kąt musi być od -180 do 180")
    return result


def save_angles(calibration, channel, angles, limits):
    """Zapisuje kąty ze zdjęć i opcjonalnie (dół, środek, góra) w us."""
    old = calibration.get(channel)
    pulses = [pulse for pulse, _ in angles]
    poses = {f"{angle:g}": pulse for pulse, angle in angles}
    if len(set(pulses)) != len(angles) or len(poses) != len(angles):
        raise ValueError("Każdy impuls i każdy kąt można podać tylko raz")
    unknown = sorted(set(pulses) - set(old.get("reached", [])))
    if unknown:
        raise ValueError(f"Staw nie był zatrzymany przy {unknown} us, więc nie ma czego zapisać")
    fit = fit_poses(poses)
    if fit is None:
        raise ValueError(describe_fit(poses))
    error = fit[2] / abs(fit[1])
    if error > MAX_FIT_ERROR_DEG:
        raise ValueError(f"Kąty nie pasują do siebie o {error:.1f} stopnia. Sprawdź zdjęcia")
    values = {**old, "poses": poses}
    if limits:
        low, center, high = limits
        if not min(pulses) <= low < center < high <= max(pulses):
            raise ValueError("Musi być dół < środek < góra, wszystko między zmierzonymi impulsami")
        values.update(min_us=low, center_us=center, max_us=high)
    calibration.save(channel, values)
    return values


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Pomiar jednego stawu z przerwami na zdjęcia")
    parser.add_argument("--joint", required=True, choices=JOINTS, metavar="STAW",
                        help=", ".join(JOINTS))
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--pulses", type=int, nargs="+", metavar="US",
                        help="pierwszy impuls i kolejne przystanki; rusza serwem")
    action.add_argument("--angles", type=parse_angle, nargs="+", metavar="US=STOPNIE",
                        help="zapisz kąty ze zdjęć; niczym nie rusza")
    parser.add_argument("--limits", type=int, nargs=3, metavar=("DÓŁ", "ŚRODEK", "GÓRA"),
                        help="razem z --angles: granice i środek w us")
    parser.add_argument("--file", help="plik z wynikami")
    parser.add_argument("--dry-run", action="store_true", help="bez płytki, osobny plik")
    parser.add_argument("--address", type=lambda s: int(s, 0), default=0x40)
    parser.add_argument("--bus", type=int, default=1)
    args = parser.parse_args(argv)
    if args.limits and not args.angles:
        parser.error("--limits działa tylko z --angles")
    if args.file is None:
        args.file = (Path(tempfile.gettempdir()) / "leg_sweep_dry_run.json" if args.dry_run
                     else ROOT / "servo_calibration.json")
    return args


def switch_off(board):
    """Próbuje kilka razy, bo pojedynczy błąd I2C zostawiłby serwo włączone."""
    for attempt in range(3):
        try:
            return board.all_off()
        except OSError:
            if attempt == 2:
                raise
            time.sleep(0.02)


def main():
    args = parse_args()
    channel = JOINTS[args.joint]
    calibration = Calibration(args.file)
    try:
        if args.angles:
            old = calibration.get(channel)
            values = save_angles(calibration, channel, args.angles, args.limits)
            print(f"Poprzedni zapis: {old}\nZapisano w {args.file}. "
                  f"{describe_fit(values['poses'])}\n")
            print(to_yaml(channel, values, args.joint))
            return
        check_pulses(args.pulses, calibration.get(channel))
    except ValueError as error:
        sys.exit(f"{error}.")
    if not sys.stdin.isatty():
        sys.exit("Uruchom program w terminalu (przez SSH: ssh -t), bo czyta klawisze.")

    # Sygnały tylko ustawiają flagę, więc nie przerwą wyłączania w połowie.
    # Ctrl+Z też kończy: wstrzymany program zostawiłby serwo włączone.
    stopped = []
    for signum in STOP_SIGNALS:
        signal.signal(signum, lambda received, _frame: stopped.append(received))
    parent = os.getppid()

    terminal = termios.tcgetattr(sys.stdin)
    bus = board = sweep = None
    problem = None
    try:
        if args.dry_run:
            board = DryRunBoard()
        else:
            bus = servo_jog.open_bus(args.bus)
            board = servo_jog.PCA9685(bus, args.address)
        sweep = Sweep(board, channel, lambda: stopped or os.getppid() != parent)
        tty.setcbreak(sys.stdin)
        # Bez Ctrl+S, bo zatrzymany ekran zatrzymałby też program.
        settings = termios.tcgetattr(sys.stdin)
        settings[0] &= ~termios.IXON
        termios.tcsetattr(sys.stdin, termios.TCSANOW, settings)
        print(f"{'BEZ PŁYTKI' if args.dry_run else 'PRAWDZIWY RUCH'}, {args.joint}, "
              f"kanał {channel}. Ręka na wyłączniku zasilania serw.")
        sweep.run(args.pulses)
    except Stopped as reason:
        problem = str(reason)
    except (OSError, RuntimeError) as error:
        problem = f"Błąd: {error}\nOdłącz zasilanie serw."
    finally:
        try:
            if board is not None:
                switch_off(board)
        finally:
            if sweep is not None and sweep.reached:
                values = calibration.get(channel)
                values["reached"] = sorted({*values.get("reached", []), *sweep.reached})
                calibration.save(channel, values)
            try:
                termios.tcsetattr(sys.stdin, termios.TCSADRAIN, terminal)
            except termios.error:
                pass  # terminal zniknął razem z połączeniem SSH
            if bus is not None:
                bus.close()
    print("Sygnał wszystkich serw wyłączony. Noga może opaść.")
    if sweep.reached:
        print(f"Przystanki zrobione: {sweep.reached}")
    if problem:
        sys.exit(problem)


if __name__ == "__main__":
    main()
