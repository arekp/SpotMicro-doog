# SpotMicro-doog

## Model 3D

Model do druku: https://www.thingiverse.com/thing:3445283

## Instalacja Raspberry Pi 4

System: Ubuntu Server 24.04 LTS (64-bit).

### Dodanie swap

```bash
# 1. Tworzenie pliku (2GB)
sudo fallocate -l 2G /swapfile

# 2. Nadanie uprawnień
sudo chmod 600 /swapfile

# 3. Formatowanie jako SWAP
sudo mkswap /swapfile

# 4. Włączenie pliku
sudo swapon /swapfile

# 5. Automatyczny start po restarcie (dodanie wpisu do fstab)
echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab

# 6. Weryfikacja
free -h
```

## Instalacja ROS 2 Jazzy

Na podstawie strony: https://docs.ros.org/en/jazzy/Installation/Ubuntu-Install-Debs.html

Na Raspberry Pi i na komputerze instalujemy tę samą wersję ROS 2.

### 1. Repozytorium ROS 2 (Raspberry Pi i komputer)

```bash
sudo apt update
sudo apt install -y software-properties-common curl
sudo add-apt-repository universe

export ROS_APT_SOURCE_VERSION=$(curl -fsSL -o /dev/null -w '%{url_effective}' https://github.com/ros-infrastructure/ros-apt-source/releases/latest | awk -F/ '{print $NF}')
curl -L -o /tmp/ros2-apt-source.deb "https://github.com/ros-infrastructure/ros-apt-source/releases/download/${ROS_APT_SOURCE_VERSION}/ros2-apt-source_${ROS_APT_SOURCE_VERSION}.$(. /etc/os-release && echo ${UBUNTU_CODENAME:-${VERSION_CODENAME}})_all.deb"
sudo dpkg -i /tmp/ros2-apt-source.deb

sudo apt update
sudo apt upgrade
```

### 2. Pakiety na Raspberry Pi

```bash
sudo apt install ros-jazzy-ros-base
```

### 3. Pakiety na komputerze z Ubuntu 24.04

```bash
sudo apt install ros-jazzy-desktop
sudo apt install ros-dev-tools
```

### 4. Włączenie środowiska ROS 2 w każdym nowym terminalu

```bash
echo 'source /opt/ros/jazzy/setup.bash' >> ~/.bashrc
source ~/.bashrc
```

## Podpiecia elektronika
schemat polaczen: https://gitlab.com/public-open-source/spotmicroai/electronics
Filmy: https://www.youtube.com/playlist?list=PLp5v7U2tXHs3BYfe93GZwuUZLGsisapic


## Pierwszy ruch serw MG996R w złożonej nodze

Połączenia sterownika PCA9685, wykonywane przy wyłączonym zasilaniu:

| PCA9685 | Dokąd |
| --- | --- |
| VCC | Raspberry Pi pin 1 (3,3 V) |
| SDA | Raspberry Pi pin 3 (GPIO2) |
| SCL | Raspberry Pi pin 5 (GPIO3) |
| GND | Raspberry Pi pin 6 (GND) |
| zielony zacisk V+ | plus osobnego zasilacza 5-6 V, min. 3 A |
| zielony zacisk GND | minus tego samego zasilacza |

Przewody serwa: brązowy do GND, czerwony do V+, pomarańczowy do PWM.
Nie łączymy V+ z pinami Raspberry Pi. Zasilacz 3 A wystarcza na test jednego serwa, nie na całego psa.

### Dlaczego tak ostrożnie

Serwo nie mówi, gdzie stoi, a po sygnale jedzie do zadanej pozycji z pełną prędkością. Nie wiemy, czy serwa były
ustawione na środek przy składaniu, więc nawet impuls 1500 us może pchać staw w ogranicznik. Program
`tools/servo_jog.py` wysyła dlatego tylko 1-5 impulsów i wyłącza sygnał.

**To nie zastępuje wyłącznika zasilania.** W pierwszych próbach kolano podnosiło się nawet o ok. 120 stopni.
Krótki sygnał nie gwarantuje więc małego ruchu.

### Przygotowanie

1. Pies stoi na stojaku, a noga wisi swobodnie. Palce i przewody są poza zasięgiem stawów.
2. Przy wyłączonym zasilaniu wypnij z płytki wtyczki serw, których teraz nie sprawdzasz. Nogi nie trzeba rozkręcać.
3. Zasilacz serw ma dać się wyłączyć jednym ruchem. Jeśli ma regulację prądu, ustaw na początek ok. 1 A.
4. Samo włączenie zasilania może lekko szarpnąć serwem.

### Uruchomienie

```bash
sudo apt install -y python3-smbus2
python3 tools/servo_jog.py --channel 2 --dry-run   # próba klawiszy bez płytki
python3 tools/servo_jog.py --channel 2             # prawdziwy ruch
```

| Klawisz | Działanie |
| --- | --- |
| spacja | krótki ruch w stronę ustawionego impulsu |
| a / d | impuls o 10 us krótszy / dłuższy; rusza serwem tylko podczas trzymania |
| h | trzymaj nogę w sprawdzonej pozycji; spacja, x, h albo 10 s bez klawisza wyłącza |
| 1-5 | liczba impulsów w serii, na początku 1 |
| c | zapisz środek |
| [ / ] | zapisz dolną / górną granicę |
| 0 / 9 | zapisz pozycję 0 / 90 stopni |
| p | zapisz inny znany kąt: wpisz stopnie i naciśnij Enter |
| r | usuń zapis tego kanału |
| x | wyłącz wszystkie kanały |
| q | wyłącz i zakończ |

### Kolejność

1. **Pierwsza spacja.** Staw może przejechać daleko i zaraz opaść. Jeśli uderzył w coś albo buczy, **wyłącz zasilanie serw** i nie próbuj dalej.
2. **Trzymaj.** Jeśli miał luz, naciśnij `h`. Noga wróci do tej samej pozycji i w niej zostanie.
3. **Jedź małymi krokami** klawiszem `a` albo `d`. Jeden krok to ok. 1 stopień. Spacja wyłącza sygnał, noga wtedy opada.
4. **Zapisz granice** wyraźnie przed miejscem, w którym części się stykają. Buczenie serwa oznacza, że pcha w przeszkodę: wyłącz zasilanie albo cofnij impuls.
5. **Zapisz środek** w wygodnej pozycji między granicami. Od niej serwo będzie zaczynać pracę.
6. **Zapisz dwa znane kąty.** Program obliczy z nich kierunek i liczbę us na stopień.

### Dwa znane kąty kolana

Kąt mierzymy między liniami łączącymi osie obrotu, a nie po krawędziach wydruku:

- **0 stopni:** goleń jest przedłużeniem uda. Klawisz `0`.
- **90 stopni:** goleń jest prostopadła do uda. Klawisz `9`.
- Jeśli któraś pozycja jest poza zasięgiem, ustaw inną, zmierz kąt i użyj `p`. Kąty muszą różnić się o co najmniej 30 stopni, a im dalej od siebie, tym lepiej.

Dwa kąty **nie mówią, gdzie noga się o coś oprze**, dlatego granice zapisujemy osobno.
Ponowny zapis tego samego kąta zastępuje poprzedni. Przy trzech i więcej kątach program podaje, jak bardzo do siebie nie pasują.

Wyniki trafiają do `servo_calibration.json`. Gotowy fragment do `servos.yaml` wypisze polecenie, które niczym nie rusza:

```bash
python3 tools/servo_jog.py --channel 2 --yaml front_right_knee
```

Wklej fragment do `servos.yaml` i dopisz nazwę stawu do `joint_names`.

Pełna instrukcja kalibracji jednej nogi: [docs/instrukcja-kalibracji-nogi.md](docs/instrukcja-kalibracji-nogi.md). Jak to wyszło u nas, ze zdjęciami: [docs/raport-prawa-przednia-noga.md](docs/raport-prawa-przednia-noga.md).

Plan dla trzech pozostałych nóg, z kanałami i zasadami zasilania: [docs/kalibracja-pozostalych-nog.md](docs/kalibracja-pozostalych-nog.md). Pomiar z przerwami na zdjęcia robi `tools/leg_sweep.py`, opisany w tym samym planie.

Kopia zapisanej kalibracji naszego psa jest w `calibration/servos.json`. Gotowe są tylko stawy wymienione w `servos.yaml`.

Pomysł na kalibrację w dwóch pozycjach pochodzi z [projektu mike4192/spotMicro](https://github.com/mike4192/spotMicro/blob/master/docs/servo_calibration.md).

Testy programu bez sprzętu: `python3 -m unittest discover tests`

## Pakiety ROS 2

- [spotmicro_servo](ros2_ws/src/spotmicro_servo/README.md): sterownik serw na PCA9685, z wyjaśnieniem podstaw ROS 2
- [spotmicro_kinematics](ros2_ws/src/spotmicro_kinematics/README.md): obliczanie kątów nogi z położenia stopy
- [spotmicro_motion](ros2_ws/src/spotmicro_motion/README.md): ruchy nogi: stopa góra-dół i krok w powietrzu

# Przydatne linki do nauki 
- Odczyt czujnika ultradźwiękowego na Raspberry Pi przy użyciu ROS2, wyświetlanie danych w oknie GUI [https://samueladesola.medium.com/read-ultrasonic-sensor-on-raspberry-pi-using-ros2-display-the-data-on-a-qt-gui-window-48099271720c](https://samueladesola.medium.com/read-ultrasonic-sensor-on-raspberry-pi-using-ros2-display-the-data-on-a-qt-gui-window-48099271720c)
- Koljeny przyklad wykorzystania https://novaspotmicro.com/
-  Tutorial https://husarion.com/tutorials/ros2-tutorials/1-ros2-introduction/
