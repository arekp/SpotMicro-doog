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
- Ruch jest powolny (parametr `max_speed` przy starcie), a kąt nigdy nie przekracza `min_us` i `max_us`.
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

## Próba z prawdziwą nogą

Najpierw skalibruj staw programem [servo_jog.py](../../../README.md#pierwszy-ruch-serw-mg996r-w-złożonej-nodze) i wpisz wynik do `config/servos.yaml`.

### Co jest wolne, a co szybkie

- **Pierwszy ruch każdego stawu po włączeniu jest szybki.** Węzeł nie wie, gdzie staw stoi, więc serwo samo jedzie na zapisany środek z pełną prędkością. Nie da się tego spowolnić.
- **Każdy następny zadany ruch jest wolny.** Ogranicza go `max_speed`, w tych próbach 0.25 rad/s, czyli ok. 14 stopni na sekundę.

| Staw | Środek | Pierwszy, szybki ruch |
| --- | --- | --- |
| front_right_knee | zgięcie 43 stopnie | do 43 stopni w dowolną stronę |
| front_right_thigh | 40 stopni do tyłu | do 50 stopni, z nogi zwisającej prosto ok. 40 do tyłu |
| front_right_hip | noga pionowo | do 39 stopni do środka; ustaw nogę ręką blisko pionu |

Liczby dotyczą stawu, który stoi w skalibrowanym zakresie.

### Zanim włączysz 6 V

- Korpus jest zamocowany na stojaku, a cały zakres ruchu nogi jest wolny. Kable i ręce są z dala.
- Wpięte są tylko wtyczki stawów z danej próby. Wtyczki zmieniasz przy wyłączonym 6 V.
- Jedna osoba trzyma rękę na wyłączniku 6 V.

**Wyłącz 6 V od razu**, gdy staw dotknie przeszkody, buczy, grzeje się, drga, rusza się nie ten staw albo ruch jest większy, niż opisano.

### Uruchomienie

Terminal 1 na Pi, przy wyłączonym 6 V:

```bash
cd ~/SpotMicro-doog/ros2_ws && source install/setup.bash
ros2 launch spotmicro_servo servo.launch.py dry_run:=false max_speed:=0.25
```

Ma się pojawić „Tryb ze sprzętem. Serwa wyłączone”. Potem włącz 6 V. Serwo może lekko drgnąć.

Terminal 2 na Pi:

```bash
cd ~/SpotMicro-doog/ros2_ws && source install/setup.bash
ros2 service call /enable_servos std_srvs/srv/SetBool "{data: true}"
```

To jeszcze niczym nie rusza.

### Próba 1: samo kolano i zatrzymywanie

Wpięty tylko kanał 2.

```bash
# A. szybki ruch na środek, 43 stopnie
ros2 topic pub --once /joint_commands sensor_msgs/msg/JointState "{name: [front_right_knee], position: [0.76]}"
# B. powoli do 69 stopni, ok. 2 sekundy
ros2 topic pub --once /joint_commands sensor_msgs/msg/JointState "{name: [front_right_knee], position: [1.2]}"
# C. wyłączenie sygnału
ros2 service call /enable_servos std_srvs/srv/SetBool "{data: false}"
```

Po C kolano ma zostać w miejscu albo lekko opaść. Nie może skoczyć.

Potem powtórz włączenie, A i B, ale zamiast C zatrzymaj węzeł inaczej, za każdym razem od nowa:

1. Ctrl+C w terminalu 1.
2. Zamknięcie okna terminala 1, czyli zerwanie SSH.

Po każdym zatrzymaniu `pgrep -af spotmicro_servo/servo_node` nie może nic wypisać.

**Ostatni impuls może zostać ucięty** (szacunkowo najwyżej w kilku do kilkunastu procentach wyłączeń, zależnie od długości impulsu). Serwo może wtedy szarpnąć. Dlatego ręce trzymaj z dala także przy wyłączaniu. Jeśli to się zdarzy, przerwij próby.

### Próba 2: kolano i udo

Dopiero gdy próba 1 się udała. Wpięte kanały 1 i 2.

```bash
# A. najpierw kolano, po sekundzie udo; oba szybko na środek
ros2 topic pub --once /joint_commands sensor_msgs/msg/JointState "{name: [front_right_knee, front_right_thigh], position: [0.76, -0.70]}"
# B. udo powoli do przodu, z 40 do 26 stopni do tyłu
ros2 topic pub --once /joint_commands sensor_msgs/msg/JointState "{name: [front_right_thigh], position: [-0.45]}"
# C. oba powoli naraz
ros2 topic pub --once /joint_commands sensor_msgs/msg/JointState "{name: [front_right_knee, front_right_thigh], position: [1.1, -0.70]}"
```

Po wyłączeniu sygnału udo opadnie o ok. 10 stopni.

### Próba 3: cała noga

Dopiero gdy próba 2 się udała, a 6 V jest podłączone do zielonego zacisku śrubowego sterownika. Przy wyłączonym 6 V ustaw nogę ręką blisko pionu, patrząc z przodu. Wpięte kanały 0, 1 i 2.

```bash
# A. kolano, udo i biodro ruszają po kolei, co sekundę
ros2 topic pub --once /joint_commands sensor_msgs/msg/JointState "{name: [front_right_knee, front_right_thigh, front_right_hip], position: [0.76, -0.70, 0.0]}"
# B. samo biodro powoli na zewnątrz, 11 stopni
ros2 topic pub --once /joint_commands sensor_msgs/msg/JointState "{name: [front_right_hip], position: [0.2]}"
# C. wszystkie trzy powoli naraz
ros2 topic pub --once /joint_commands sensor_msgs/msg/JointState "{name: [front_right_knee, front_right_thigh, front_right_hip], position: [1.0, -0.60, 0.1]}"
```

Zasilacz liczymy jako 4 A. Jedno zablokowane serwo MG996R pobiera ok. 2,5 A, więc dwa zablokowane naraz to już za dużo. Jeśli serwa słabną, drgają albo zasilacz gaśnie, wyłącz 6 V i nie ponawiaj.

Biodro nie ma sprawdzonego ruchu do środka, więc węzeł przytnie ujemne kąty do prawie pionowej nogi.

### Koniec każdej próby

Wyłącz sygnał (`data: false`), wyłącz 6 V, a na końcu zatrzymaj węzeł przez Ctrl+C.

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
