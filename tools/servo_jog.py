#!/usr/bin/env python3
"""Ostrożne poruszanie jednym serwem w złożonej nodze.

Przykład: python3 tools/servo_jog.py --channel 2
Próba bez płytki: python3 tools/servo_jog.py --channel 2 --dry-run

Spacja wysyła krótką serię impulsów i wyłącza sygnał. Serwo może mimo to
przejechać całą drogę do celu, a potem puścić nogę. Klawisz h trzyma nogę
i pozwala przesuwać ją małymi krokami. Wyłącznik zasilania serw musi być
zawsze pod ręką.
"""

import argparse
import json
import math
import os
import select
import signal
import sys
import termios
import time
import tty
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# Obsługa płytki jest w pakiecie ROS 2, ale sama nie wymaga ROS 2.
sys.path.insert(0, str(ROOT / "ros2_ws/src/spotmicro_servo"))
from spotmicro_servo.pca9685 import PCA9685, PWM_HZ, open_bus  # noqa: E402

LOWEST_US, HIGHEST_US = 600, 2400
STEP_US = 10
MAX_CHANGE_US = 50  # najwięcej, o ile kolejna seria może różnić się od poprzedniej
HOLD_S = 10  # po tylu sekundach bez klawisza trzymanie samo się wyłącza
HOLD_STEP_S = 0.1  # najkrótszy odstęp między krokami podczas trzymania
MIN_POSE_SPREAD_DEG = 30  # bliżej siebie położone kąty dają zbyt niedokładny wynik
QUIET_S = 0.25  # tyle bez klawiszy, zanim przyjmiemy następny

HELP = """
  spacja  krótki ruch w stronę ustawionego impulsu
  a / d   impuls krótszy / dłuższy o 10 us (rusza serwem tylko podczas trzymania)
  h       trzymaj nogę; spacja, x, h albo 10 s bez klawisza wyłącza trzymanie
  1-5     liczba impulsów w serii (więcej = większy ruch)
  c       zapisz środek
  [ / ]   zapisz dolną / górną granicę
  0 / 9   zapisz pozycję 0 / 90 stopni
  p       zapisz inny znany kąt: wpisz stopnie i naciśnij Enter
  r       usuń zapis tego kanału
  x       wyłącz wszystkie kanały
  q       wyłącz i zakończ
"""


class DryRunBoard:
    def set_pulse_us(self, channel, pulse_us):
        pass

    def all_off(self):
        pass


class Calibration:
    """Plik JSON z wynikami, osobno dla każdego kanału."""

    def __init__(self, path):
        self.path = Path(path)
        self.data = json.loads(self.path.read_text()) if self.path.exists() else {}

    def get(self, channel):
        return self.data.get(str(channel), {})

    def save(self, channel, values):
        self.data[str(channel)] = values
        temporary = self.path.with_name(self.path.name + ".tmp")
        temporary.write_text(json.dumps(self.data, indent=2, sort_keys=True) + "\n")
        os.replace(temporary, self.path)


def fit_poses(poses):
    """Dopasowuje prostą do zapisanych kątów.

    Zwraca (impuls dla 0 stopni, us na stopień ze znakiem, największy błąd w us)
    albo None, gdy kątów jest za mało lub leżą za blisko siebie.
    """
    points = [(float(angle), us) for angle, us in poses.items()]
    angles = [angle for angle, _ in points]
    if len(points) < 2 or max(angles) - min(angles) < MIN_POSE_SPREAD_DEG:
        return None
    mean_angle = sum(angles) / len(points)
    mean_us = sum(us for _, us in points) / len(points)
    slope = (sum((angle - mean_angle) * (us - mean_us) for angle, us in points)
             / sum((angle - mean_angle) ** 2 for angle in angles))
    if slope == 0:
        return None
    zero_us = mean_us - slope * mean_angle
    return zero_us, slope, max(abs(zero_us + slope * a - us) for a, us in points)


def describe_fit(poses):
    fit = fit_poses(poses)
    if fit is None:
        if len(poses) > 1 and len(set(poses.values())) == 1:
            return ("Różne kąty mają ten sam impuls, więc jeden zapis jest zły. "
                    "Ustaw właściwą pozycję i zapisz kąt jeszcze raz.")
        return f"Do obliczeń trzeba dwóch kątów odległych o co najmniej {MIN_POSE_SPREAD_DEG} stopni."
    zero_us, slope, error = fit
    text = f"0 stopni = {zero_us:.0f} us, {abs(slope):.1f} us na stopień, błąd do {error:.0f} us."
    if not 7 <= abs(slope) <= 16:
        text += " To nietypowe dla MG996R (zwykle ok. 11), sprawdź kąty."
    return text


def to_yaml(channel, values, name):
    """Fragment do servos.yaml. calibrated: true tylko przy komplecie danych."""
    fit = fit_poses(values.get("poses", {}))
    missing = [label for key, label in (
        ("center_us", "środek"), ("min_us", "dolna granica"), ("max_us", "górna granica"),
    ) if key not in values]
    if fit is None:
        missing.append("dwa kąty")
    lines = [f"    {name}:", f"      channel: {channel}"]
    lines += [f"      {key}: {float(values[key])}"
              for key in ("center_us", "min_us", "max_us") if key in values]
    if fit is not None:
        zero_us, slope, _ = fit
        lines += [f"      direction: {1 if slope > 0 else -1}",
                  f"      us_per_rad: {abs(slope) * 180 / math.pi:.1f}"]
        if "center_us" in values:
            angle = math.radians((values["center_us"] - zero_us) / slope)
            lines.append(f"      center_angle_rad: {angle:.4f}")
    lines.append("      calibrated: " + (
        f"false  # brakuje: {', '.join(missing)}" if missing else "true"))
    return "\n".join(lines)


class Jog:
    def __init__(self, board, channel, calibration, start_us=1500):
        self.board = board
        self.channel = channel
        self.calibration = calibration
        self.pulse_us = calibration.get(channel).get("center_us", start_us)
        self.sent_us = None
        self.count = 1
        self.hold_until = None
        self.entry = None  # wpisywany kąt, None poza wpisywaniem

    @property
    def holding(self):
        return self.hold_until is not None

    def start_hold(self):
        if self.sent_us != self.pulse_us:
            return "Nie trzymam: najpierw spacja, żeby sprawdzić tę pozycję."
        try:
            self.board.set_pulse_us(self.channel, self.pulse_us)
        except BaseException:
            self.stop()
            raise
        self.hold_until = time.monotonic() + HOLD_S
        return f"TRZYMAM {self.pulse_us} us. a / d przesuwa od razu, spacja wyłącza."

    def stop(self):
        self.hold_until = None
        self.board.all_off()
        return "Sygnał wyłączony. Noga może opaść."

    def check_timeout(self):
        """Wyłącza trzymanie, gdy nikt nie naciska klawiszy."""
        if self.holding and time.monotonic() >= self.hold_until:
            return f"{HOLD_S} s bez klawisza. " + self.stop()
        return None

    def burst(self):
        self.sent_us = self.pulse_us
        try:
            self.board.set_pulse_us(self.channel, self.pulse_us)
            time.sleep(self.count / PWM_HZ)
        finally:
            self.board.all_off()
        return f"Wysłano ok. {self.count} imp. po {self.pulse_us} us. Sygnał wyłączony."

    def change(self, delta):
        saved = self.calibration.get(self.channel)
        low = saved.get("min_us", LOWEST_US)
        high = saved.get("max_us", HIGHEST_US)
        if self.sent_us is not None:
            low = max(low, self.sent_us - MAX_CHANGE_US)
            high = min(high, self.sent_us + MAX_CHANGE_US)
        wanted = self.pulse_us + delta
        self.pulse_us = min(high, max(low, wanted))
        if self.holding:
            self.board.set_pulse_us(self.channel, self.pulse_us)
            self.sent_us = self.pulse_us
            limit = " To zapisana albo największa granica." if self.pulse_us != wanted else ""
            return f"TRZYMAM {self.pulse_us} us.{limit}"
        if self.pulse_us != wanted:
            return f"Impuls {self.pulse_us} us. Dalej nie można: granica albo najpierw spacja."
        return f"Impuls {self.pulse_us} us. Spacja wyśle ruch."

    def save(self, key):
        if self.sent_us != self.pulse_us:
            return "Nie zapisano: najpierw dojedź tam spacją, aż serwo przestanie się ruszać."
        values = {**self.calibration.get(self.channel), key: self.pulse_us}
        ordered = [values[k] for k in ("min_us", "center_us", "max_us") if k in values]
        if ordered != sorted(set(ordered)):
            return f"Nie zapisano: musi być min < środek < max, a jest {values}."
        self.calibration.save(self.channel, values)
        return f"Zapisano kanał {self.channel}: {values}"

    def save_pose(self, angle):
        if self.sent_us != self.pulse_us:
            return "Nie zapisano: najpierw dojedź tam spacją, aż serwo przestanie się ruszać."
        values = dict(self.calibration.get(self.channel))
        values["poses"] = {**values.get("poses", {}), f"{angle:g}": self.pulse_us}
        self.calibration.save(self.channel, values)
        return f"Zapisano {angle:g} stopni = {self.pulse_us} us. {describe_fit(values['poses'])}"

    def type_angle(self, key):
        if key in "\r\n":
            text, self.entry = self.entry, None
            try:
                angle = float(text)
            except ValueError:
                return f"Nie zapisano: '{text}' to nie liczba."
            if not -180 <= angle <= 180:
                return "Nie zapisano: kąt musi być od -180 do 180."
            return self.save_pose(angle)
        if key in "\x7f\b":
            self.entry = self.entry[:-1]
        elif key in "0123456789.-":
            self.entry += key
        else:
            self.entry = None
            return "Przerwano wpisywanie kąta."
        return f"Kąt: {self.entry}"

    def handle(self, key):
        """Wykonuje jeden klawisz i zwraca opis dla użytkownika."""
        if self.holding:
            if key in " hx":
                self.entry = None
                return self.stop()
            self.hold_until = time.monotonic() + HOLD_S
        if self.entry is not None:
            return self.type_angle(key)
        if key == "p":
            self.entry = ""
            return "Wpisz kąt w stopniach i naciśnij Enter. Litera przerywa."
        if key == "0":
            return self.save_pose(0)
        if key == "9":
            return self.save_pose(90)
        if key == "h":
            return self.start_hold()
        if key == " ":
            return self.burst()
        if key == "a":
            return self.change(-STEP_US)
        if key == "d":
            return self.change(STEP_US)
        if key in "12345":
            self.count = int(key)
            return f"Seria: {self.count} imp."
        if key == "c":
            return self.save("center_us")
        if key == "[":
            return self.save("min_us")
        if key == "]":
            return self.save("max_us")
        if key == "r":
            self.calibration.save(self.channel, {})
            return f"Usunięto zapis kanału {self.channel}."
        if key == "x":
            self.board.all_off()
            return "Wszystkie kanały wyłączone."
        return HELP


def read_key(timeout):
    """Czyta jeden bajt z terminala, None po upływie czasu, 'q' po zamknięciu."""
    if not select.select([sys.stdin], [], [], timeout)[0]:
        return None
    data = os.read(sys.stdin.fileno(), 1)
    return data.decode("latin-1") if data else "q"


def wait_for_release():
    """Czeka na puszczenie klawisza. Zwraca x albo q, jeśli ktoś je wcisnął."""
    while (key := read_key(QUIET_S)) is not None:
        if key in "xq":
            return key
    return None


def wait_between_steps():
    """Pomija powtórzone klawisze, żeby przytrzymanie a albo d było powolne."""
    end = time.monotonic() + HOLD_STEP_S
    while (left := end - time.monotonic()) > 0:
        key = read_key(left)
        if key is not None and key in " hxq":
            return key
    return None


def loop(jog, should_stop):
    pending = None
    while not should_stop():
        key, pending = pending or read_key(0.1), None
        if (message := jog.check_timeout()) is not None:
            print(message)
            if key != "q":
                continue
        if key is None:
            continue
        if key == "q":
            return
        print(jog.handle(key))
        if key == " ":
            pending = wait_for_release()
        elif jog.holding and jog.entry is None:
            pending = wait_between_steps()


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="Ostrożny ruch jednym serwem")
    parser.add_argument("--channel", type=int, required=True, help="kanał 0-15")
    parser.add_argument("--start", type=int, default=1500,
                        help="pierwszy impuls w us, gdy kanał nie ma zapisanego środka")
    parser.add_argument("--file", default=ROOT / "servo_calibration.json",
                        help="plik z wynikami")
    parser.add_argument("--yaml", metavar="NAZWA",
                        help="wypisz zapis kanału jako staw NAZWA do servos.yaml i zakończ")
    parser.add_argument("--dry-run", action="store_true", help="bez płytki")
    parser.add_argument("--address", type=lambda s: int(s, 0), default=0x40)
    parser.add_argument("--bus", type=int, default=1)
    args = parser.parse_args(argv)
    if not 0 <= args.channel <= 15:
        parser.error("--channel musi być z zakresu 0-15")
    if not LOWEST_US <= args.start <= HIGHEST_US:
        parser.error(f"--start musi być z zakresu {LOWEST_US}-{HIGHEST_US}")
    return args


def main():
    args = parse_args()
    if args.yaml:
        print(to_yaml(args.channel, Calibration(args.file).get(args.channel), args.yaml))
        return
    if not sys.stdin.isatty():
        sys.exit("Uruchom program w terminalu, bo czyta pojedyncze klawisze.")

    # Sygnał tylko ustawia flagę, więc nie przerwie wyłączania w połowie.
    stopped = []
    for signum in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(signum, lambda received, _frame: stopped.append(received))
    parent = os.getppid()

    calibration = Calibration(args.file)
    terminal = termios.tcgetattr(sys.stdin)
    bus = board = None
    try:
        if args.dry_run:
            board = DryRunBoard()
        else:
            bus = open_bus(args.bus)
            board = PCA9685(bus, args.address)
        jog = Jog(board, args.channel, calibration, args.start)
        mode = "BEZ PŁYTKI" if args.dry_run else "PRAWDZIWY RUCH"
        print(f"{mode}, kanał {args.channel}, impuls {jog.pulse_us} us, sygnał wyłączony.")
        print("Trzymaj rękę na wyłączniku zasilania serw.")
        print(HELP)
        tty.setcbreak(sys.stdin)
        loop(jog, lambda: stopped or os.getppid() != parent)
    except (OSError, RuntimeError) as error:
        sys.exit(f"Błąd: {error}\nOdłącz zasilanie serw.")
    finally:
        try:
            if board is not None:
                board.all_off()
        finally:
            try:
                termios.tcsetattr(sys.stdin, termios.TCSADRAIN, terminal)
            except termios.error:
                pass  # terminal zniknął razem z połączeniem SSH
            if bus is not None:
                bus.close()
    print("Sygnał wszystkich serw wyłączony.")


if __name__ == "__main__":
    main()
