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


## Test jednego serwa (MG996R)

Połączenia sterownika PCA9685, wykonywane przy wyłączonym zasilaniu:

| PCA9685 | Dokąd |
| --- | --- |
| VCC | Raspberry Pi pin 1 (3,3 V) |
| SDA | Raspberry Pi pin 3 (GPIO2) |
| SCL | Raspberry Pi pin 5 (GPIO3) |
| GND | Raspberry Pi pin 6 (GND) |
| zielony zacisk V+ | plus osobnego zasilacza 5-6 V, min. 3 A |
| zielony zacisk GND | minus tego samego zasilacza |

Serwo wpinamy w kanał 0: brązowy przewód do GND, czerwony do V+, pomarańczowy do PWM.
Nie łączymy V+ z pinami Raspberry Pi. Zasilacz 3 A wystarcza na test jednego serwa, nie na całego psa.

**Uwaga:** po starcie serwo od razu skacze na środek z pełną prędkością. Do pierwszego testu użyj serwa
odłączonego od nogi albo zdejmij orczyk.

```bash
sudo apt install -y i2c-tools python3-smbus2
sudo i2cdetect -y 1                              # powinno pokazać adres 40
sudo python3 tools/servo_test.py --channel 0     # mały ruch: środek ±200 us
```

Testy programu bez sprzętu: `python3 -m unittest discover tests`

## Pakiety ROS 2

- [spotmicro_servo](ros2_ws/src/spotmicro_servo/README.md): sterownik serw na PCA9685, z wyjaśnieniem podstaw ROS 2

# Przydatne linki do nauki 
- Odczyt czujnika ultradźwiękowego na Raspberry Pi przy użyciu ROS2, wyświetlanie danych w oknie GUI [https://samueladesola.medium.com/read-ultrasonic-sensor-on-raspberry-pi-using-ros2-display-the-data-on-a-qt-gui-window-48099271720c](https://samueladesola.medium.com/read-ultrasonic-sensor-on-raspberry-pi-using-ros2-display-the-data-on-a-qt-gui-window-48099271720c)
- Koljeny przyklad wykorzystania https://novaspotmicro.com/
-  Tutorial https://husarion.com/tutorials/ros2-tutorials/1-ros2-introduction/
