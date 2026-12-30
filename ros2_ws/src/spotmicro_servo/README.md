# spotmicro_servo

Pierwszy pakiet ROS 2 naszego psa. Zamienia kąty stawów na sygnały dla serw MG996R podłączonych do płytki PCA9685.

## Jak to działa

```text
/joint_commands  -->  servo_node  -->  I2C  -->  PCA9685  -->  serwo
 (kąt w radianach)        |
                          +-->  /joint_states (zadany kąt w tej chwili)
```

- **Węzeł** (node) to osobny program w ROS 2. Nasz nazywa się `servo_node` i tylko on rozmawia z płytką. Program, który później policzy chód, nie musi wiedzieć nic o I2C.
- **Temat** (topic) to kanał z wiadomościami. Kto chce ruszyć serwem, wysyła kąt na `/joint_commands`. Używamy standardowej wiadomości `JointState`, bo rozumieją ją też narzędzia do symulacji i podglądu 3D.
- **Usługa** (service) to pytanie z odpowiedzią. `/enable_servos` włącza albo wyłącza serwa i odpowiada, czy się udało.
- **Parametry** to ustawienia w `config/servos.yaml`: kanał, środek, granice i kierunek każdego serwa. Kalibracja będzie polegała na zmianie tego pliku, a nie kodu.
- **Plik launch** uruchamia węzeł razem z ustawieniami.

`/joint_states` pokazuje kąt, który węzeł zadał. MG996R nie mówi, gdzie naprawdę jest, więc nie jest to pomiar.

## Zabezpieczenia

- Domyślnie działa tryb na sucho (`dry_run`): węzeł nic nie wysyła do płytki.
- Po starcie serwa są wyłączone, dopóki nie wywołasz `/enable_servos`. Samo wywołanie też nic nie rusza.
- Serwo dostaje sygnał dopiero po pierwszym poleceniu dla niego. Kolejne serwa włączają się po jednym, co sekundę.
- Ze sprzętem węzeł nie rusza serwem, które ma `calibrated: false`.
- Ruch jest powolny (`max_speed_rad_s`), a kąt nigdy nie przekracza `min_us` i `max_us`.
- Węzeł wyłącza sygnał po Ctrl+C, wyłączeniu usługą, zerwaniu połączenia SSH, błędzie I2C i wtedy, gdy zniknie program, który go uruchomił (`ros2 launch` albo `ros2 run`).
- Tego zabezpieczenia nie ma, gdy węzeł zostanie zabity przez `kill -9` albo Pi się zawiesi. Płytka sama powtarza wtedy ostatni sygnał, więc **odłącz zasilanie serw**. To samo zrób, gdy płytka nie odpowiada.

**Uwaga:** po pierwszym poleceniu serwo skacze na zapisany środek z pełną prędkością, bo węzeł nie wie, gdzie ono stoi. Ograniczenie prędkości działa dopiero później. Bez sygnału serwo przestaje trzymać pozycję, więc stojący pies opadnie.

## Budowanie

```bash
sudo apt install -y python3-smbus2 i2c-tools
cd ros2_ws
colcon build --symlink-install
source install/setup.bash
```

`colcon` buduje pakiety, a `source` mówi terminalowi, gdzie je znaleźć. `source` powtarzasz w każdym nowym terminalu.

## Próba na sucho, bez ruchu

Terminal 1:

```bash
ros2 launch spotmicro_servo servo.launch.py
```

Terminal 2:

```bash
ros2 service call /enable_servos std_srvs/srv/SetBool "{data: true}"
ros2 topic pub --once /joint_commands sensor_msgs/msg/JointState "{name: [front_right_knee], position: [0.9]}"
ros2 topic echo --once /joint_states sensor_msgs/msg/JointState
```

W `position` powinno być około 0.9. To kąt w radianach, czyli mniej więcej 52 stopnie zgięcia kolana.

## Próba z prawdziwym serwem

Najpierw znajdź środek i granice programem [servo_jog.py](../../../README.md#pierwszy-ruch-serw-mg996r-w-złożonej-nodze). Wpisz je do `config/servos.yaml` i ustaw `calibrated: true`. Potem uruchom węzeł ze sprzętem i użyj tych samych poleceń co wyżej:

```bash
ros2 launch spotmicro_servo servo.launch.py dry_run:=false
```

Wyłączenie serwa:

```bash
ros2 service call /enable_servos std_srvs/srv/SetBool "{data: false}"
```

Jeśli podejrzewasz, że węzeł został w tle, sprawdź to i zatrzymaj go:

```bash
pgrep -af spotmicro_servo/servo_node      # nic nie wypisze, gdy węzeł nie działa
pkill -TERM -f spotmicro_servo/servo_node # wyłącza serwa i kończy węzeł
```

Nie używaj `kill -9`, bo wtedy serwa zostaną włączone.

Przy błędzie `Permission denied` dodaj się do grupy `i2c` poleceniem `sudo usermod -aG i2c $USER` i zaloguj się ponownie.

## Testy bez sprzętu

```bash
cd ros2_ws/src/spotmicro_servo
python3 -m pytest test
```
