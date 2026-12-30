# Jak skalibrować nogę SpotMicro

Instrukcja krok po kroku dla jednej nogi z trzema serwami MG996R, sterownikiem PCA9685 i Raspberry Pi. Tak skalibrowaliśmy prawą przednią nogę. Przebieg, zdjęcia i wyniki są w [raporcie](raport-prawa-przednia-noga.md).

**Po co to robić?** Serwo rozumie tylko długość impulsu w mikrosekundach (us). Program chodu myśli w kątach. Kalibracja mówi, jaki impuls daje jaki kąt i dokąd staw może bezpiecznie dojść. Każda noga wychodzi trochę inaczej, więc **nie przepisuj naszych liczb**.

Zarezerwuj ok. 2 godziny na pierwszą nogę.

## 1. Bezpieczeństwo

- **Wyłącznik zasilania serw masz cały czas pod ręką.** Program potrafi wyłączyć sygnał, ale po zawieszeniu się Raspberry Pi albo `kill -9` płytka powtarza ostatni impuls. Pomaga wtedy tylko odcięcie 6 V.
- **Pierwszy impuls jest szybki i może być duży.** Serwo nie wie, gdzie stoi, i jedzie na zadaną pozycję z pełną prędkością.
- **Wtyczki przepinaj tylko przy wyłączonym 6 V.** Podczas kalibracji wpięte jest jedno serwo.
- **Wyłącz 6 V od razu**, gdy noga czegoś dotknie, serwo buczy, grzeje się albo drga, albo rusza się nie ten staw.
- Trzymaj nogę pod sygnałem najwyżej minutę, potem zrób minutę przerwy.
- Baterii 7,6 V nie podłączaj do MG996R wprost. Potrzebna jest przetwornica obniżająca napięcie.

## 2. Czego potrzebujesz

- Raspberry Pi z ROS 2 Jazzy i płytką PCA9685. Połączenia opisuje [README](../README.md#pierwszy-ruch-serw-mg996r-w-złożonej-nodze).
- Osobnego zasilacza 6 V do serw, podłączonego do zielonego złącza śrubowego płytki. Nasz ma mieć 4 A i wystarcza na jedną nogę w powietrzu, nie na stojącego psa.
- Stojaka, na którym noga wisi swobodnie.
- Aparatu albo kamery, która stoi nieruchomo.
- Najlepiej także trzech małych naklejek na nogę i ekierki do zdjęcia. My zaczęliśmy bez nich i kolano trzeba będzie zmierzyć dokładniej.

Na Raspberry Pi:

```bash
sudo apt install -y python3-smbus2 i2c-tools
git clone https://github.com/arekp/SpotMicro-doog.git
cd SpotMicro-doog
python3 -m unittest discover tests                 # testy bez sprzętu
python3 tools/servo_jog.py --channel 2 --dry-run   # nauka klawiszy bez płytki
```

## 3. Przygotowanie stanowiska

1. Postaw psa na stojaku. Pod osią biodra zostaw co najmniej 26 cm, a z przodu, z tyłu i z boku po 25 cm.
2. **Połóż płytkę i przewody na korpusie.** Nie mogą zwisać tam, gdzie przejdzie noga.
3. Naklej na zewnętrznej stronie nogi trzy kropki: na osi uda, na osi kolana i na końcu stopy. Oś uda to punkt, który stoi w miejscu, gdy ręką ruszasz udem.
4. Ustaw kamerę prostopadle do nogi: **z boku** dla kolana i uda, **z przodu** dla biodra. Zapal światło. Kamery już nie przesuwaj.
5. Przeprowadź każdy staw powoli ręką przez cały ruch, przy wyłączonym 6 V. Zapamiętaj, gdzie o coś zahacza.

## 4. Kalibracja jednego stawu

Rób stawy w kolejności **kolano, udo, biodro**. Dla każdego powtórz te same kroki.

### Krok 1. Jeden impuls

Wepnij wtyczkę badanego stawu, włącz 6 V i uruchom program. Przykład dla kolana na kanale 2:

```bash
python3 tools/servo_jog.py --channel 2
```

Zrób zdjęcie, naciśnij `spację` raz i zrób drugie zdjęcie. Idź dalej tylko wtedy, gdy ruszył się właściwy staw i niczego nie dotknął.

### Krok 2. Trzymanie i kierunek

Naciśnij `h`. Noga wróci do tej samej pozycji i w niej zostanie. Klawisz `d` wydłuża impuls o 10 us, `a` skraca. Zrób 5 kroków w jedną stronę i sprawdź na zdjęciu, dokąd noga poszła.

- Klawisze `a` i `d` ruszają nogą **tylko podczas trzymania**.
- Jeden krok to ok. 1 stopień, więc gołym okiem go nie widać. Porównuj zdjęcia sprzed i po kilku krokach.
- Trzymanie kończy się po 10 sekundach bez klawisza. Klawisze `1`-`5` przedłużają je i nie ruszają nogą.

### Krok 3. Dwie pozycje o znanym kącie

Kąt mierz między osiami obrotu, a nie po krawędziach wydruku.

| Staw | 0 stopni | Plus | Druga pozycja |
| --- | --- | --- | --- |
| Kolano | goleń w linii z udem | goleń do przodu | ok. 80-90 stopni |
| Udo | udo prostopadłe do korpusu | do przodu | ok. 50-60 stopni do tyłu |
| Biodro | noga pionowo, patrząc z przodu | na zewnątrz | ok. 35-40 stopni na zewnątrz |

1. Dojedź do 0 stopni i naciśnij `0`.
2. Dojedź do drugiej pozycji, zrób zdjęcie i zmierz kąt. Naciśnij `p`, wpisz kąt i Enter.
3. Pozycje muszą się różnić o co najmniej 30 stopni. Zmierz też jedną lub dwie po drodze, żeby sprawdzić wynik.

Biodra nie prowadź do środka, bo stopa jest tam blisko stojaka i drugiej nogi.

### Krok 4. Środek i granice

- `c` zapisuje środek, od którego staw będzie zaczynał pracę. Wybierz wygodną pozycję w środku zakresu, a dla biodra pion.
- `[` i `]` zapisują dolną i górną granicę. Zapisuj tylko pozycje, do których noga dojechała bez kontaktu, z zapasem przed przeszkodą.
- `q` wyłącza sygnał i kończy. Przypadkowy zapis usuwa `r`, ale kasuje cały kanał.

### Krok 5. Wynik

Program wypisze gotowy fragment ustawień i niczym nie ruszy:

```bash
python3 tools/servo_jog.py --channel 2 --yaml front_right_knee
```

Wklej go do [servos.yaml](../ros2_ws/src/spotmicro_servo/config/servos.yaml) i dopisz nazwę stawu do `joint_names`. Wyłącz 6 V, zanim przepniesz wtyczkę do następnego stawu.

## 5. Sprawdzenie przez ROS 2

Zbuduj pakiety i najpierw przejdź wszystko na sucho:

```bash
cd ros2_ws
colcon build --symlink-install && source install/setup.bash
ros2 launch spotmicro_servo servo.launch.py max_speed:=0.25
```

Potem dopisz `dry_run:=false` i idź po kolei. Następna próba zaczyna się dopiero wtedy, gdy poprzednia się udała.

| Próba | Co sprawdza | Polecenia |
| --- | --- | --- |
| 1. Samo kolano | ruch i trzy sposoby zatrzymania: usługa, Ctrl+C, zerwane SSH | [spotmicro_servo](../ros2_ws/src/spotmicro_servo/README.md#próba-z-prawdziwą-nogą) |
| 2. Kolano i udo | dwa serwa naraz | ten sam opis |
| 3. Cała noga | trzy serwa i zasilanie | ten sam opis |
| 4. Stopa w górę i w dół | czy obliczenia kątów prowadzą stopę pionowo | `ros2 run spotmicro_motion foot_updown --cycles 1` |
| 5. Krok w powietrzu | czy stopa rysuje krok | `ros2 run spotmicro_motion air_step --cycles 1` |

Próby 4 i 5 opisuje [spotmicro_motion](../ros2_ws/src/spotmicro_motion/README.md). Po nich noga **nadal trzyma pozycję**. Wyłącz ją:

```bash
ros2 service call /enable_servos std_srvs/srv/SetBool "{data: false}"
```

W drugim terminalu możesz podejrzeć, co płytka naprawdę wysyła. Ten program tylko czyta:

```bash
python3 tools/watch_outputs.py --seconds 40
```

Po każdej próbie powinien pokazać „wszystkie wyjścia wyłączone”.

### Czy wynik jest dobry?

Zrób zdjęcia tą samą nieruchomą kamerą na początku, w górze i na końcu ruchu. Znana długość goleni daje skalę: ile pikseli to milimetr. Porównaj podniesienie stopy i długość kroku z planem.

## 6. Najczęstsze kłopoty

| Objaw | Przyczyna i rada |
| --- | --- |
| `d` nic nie robi | nie ma trzymania: naciśnij `spację`, potem `h`; albo ruch jest za mały, by go zauważyć |
| Noga opadła sama | minęło 10 sekund bez klawisza |
| Kolano skoczyło do góry przy wyłączaniu | stara wersja programu wysyłała na koniec impuls 5 us; użyj obecnej |
| Program nie pozwala jechać dalej | wcześniej zapisana granica; sprawdź plik, a zbędny zapis usuń klawiszem `r` |
| Nic się nie rusza | sprawdź 6 V i numer kanału |
| Udo opada po wyłączeniu | to normalne, serwo bez sygnału nie trzyma |

## 7. Pomocnicze programy

- `tools/servo_jog.py`: ręczne sterowanie jednym stawem i zapis kalibracji.
- `tools/leg_sweep.py`: prowadzi staw przez listę impulsów z przerwami na zdjęcia. Przeszedł próby na sucho, ale **nie ruszał jeszcze prawdziwą nogą**.
- `tools/watch_outputs.py`: podgląd wyjść płytki, tylko odczyt.
- `tools/kamera/klatka.ps1`: jedno zdjęcie z kamery laptopa z Windows. Zapisuje je obok skryptu, a git je pomija.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File tools\kamera\klatka.ps1 -Name kolano-1500
```

Plan dla pozostałych nóg, z numerami kanałów i lustrzanymi kierunkami: [kalibracja-pozostalych-nog.md](kalibracja-pozostalych-nog.md).
