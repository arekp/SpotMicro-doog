# Raport: kalibracja prawej przedniej nogi SpotMicro

30 grudnia 2026. Jedna noga, trzy serwa MG996R, PCA9685, Raspberry Pi 4 i ROS 2 Jazzy.

**Wynik:** noga jest skalibrowana i wykonała w powietrzu pierwszy krok sterowany przez ROS 2. Krok miał ok. 31 mm przy planowanych 30 mm. Od pierwszego zdjęcia z ruchem kolana do kroku minęły niecałe dwie godziny.

Jeśli chcesz to powtórzyć, zacznij od [instrukcji](instrukcja-kalibracji-nogi.md). Ten raport pokazuje, jak wyglądało to u nas, razem z pomyłkami.

![Pies na białym stojaku, prawa przednia noga wisi swobodnie](zdjecia/stanowisko.jpg)

## Jak pracowaliśmy

Arek pilnował psa, wtyczek i wyłącznika 6 V. Claude, asystent AI, sterował serwami przez Raspberry Pi i oglądał nogę kamerą laptopa. Każda próba wyglądała tak samo: **zdjęcie, mały ruch, zdjęcie, porównanie**. Kąty odczytaliśmy ze zdjęć, a dwie pozycje na staw wystarczyły do obliczenia reszty. Tę metodę opisał wcześniej projekt [mike4192/spotMicro](https://github.com/mike4192/spotMicro/blob/master/docs/servo_calibration.md).

## Kolano

![Kolano prawie wyprostowane, zgięte o 37 stopni i zgięte mocniej](zdjecia/kolano.jpg)

| Impuls | Kąt ze zdjęcia |
| --- | --- |
| 1300 us | ok. 0° |
| 1500 us | ok. 18° |
| 1750 us | ok. 37° |
| 2300 us | ok. 87° |

Dłuższy impuls podnosi goleń. Trzecie zdjęcie pochodzi z późniejszej próby przez ROS 2, a 69° to kąt zadany, nie zmierzony.

## Udo

![Udo prawie pionowo, 27 stopni do tyłu i 58 stopni do tyłu](zdjecia/udo.jpg)

Zmierzyliśmy osiem pozycji od 1550 do 730 us. Wszystkie pasują do jednej prostej z dokładnością ok. 2°. Dłuższy impuls przesuwa udo do przodu.

## Biodro

![Noga pionowo, 19 i 38 stopni na zewnątrz, widok z przodu](zdjecia/biodro.jpg)

Kamera stała z przodu. Dłuższy impuls odchyla nogę na zewnątrz. Ruchu do środka nie sprawdzaliśmy, bo stopa jest tam blisko stojaka.

## Wyniki kalibracji

To liczby **naszej** nogi. W Twojej orczyki mogą być założone inaczej.

| Staw | Kanał | Granice | Środek | us na stopień |
| --- | --- | --- | --- | --- |
| Biodro | 0 | 1390-1870 us, ok. 0° do 38° na zewnątrz | 1400 us | 12,2 |
| Udo | 1 | 730-1550 us, ok. 58° do tyłu do 9° do przodu | 950 us | 12,2 |
| Kolano | 2 | 1350-2300 us, ok. 4° do 87° | 1800 us | 11,5 |

Pełne ustawienia: [servos.yaml](../ros2_ws/src/spotmicro_servo/config/servos.yaml).

## Trzy stawy przez ROS 2

Najpierw ruszyło samo kolano, potem kolano z udem, a na końcu cała noga. Pierwsze ustawienie każdego stawu jest szybkie, następne ruchy szły ok. 14° na sekundę.

![Cała noga: przed startem, biodro na zewnątrz i trzy stawy naraz](zdjecia/cala-noga.jpg)

Sprawdziliśmy też, czy serwo naprawdę traci sygnał, gdy coś przerwie pracę. Czas odczytaliśmy z rejestrów płytki, po jednej próbie na sposób:

| Zatrzymanie | Sygnał zniknął po |
| --- | --- |
| Polecenie `/enable_servos` | 0,02 s |
| Ctrl+C | 0,17 s |
| Zerwane połączenie SSH | 0,20 s |

## Stopa w górę i w dół

Od tego miejsca nie zadajemy kątów. Mówimy, gdzie ma być stopa, a program liczy udo i kolano. Wymiary zmierzył Arek: udo 110 mm, goleń ze stopą 135 mm.

![Stopa na starcie, 2 cm wyżej i po powrocie](zdjecia/stopa.jpg)

Czerwona linia to dolne położenie stopy, niebieska górne. Stopa podniosła się o ok. 20 mm, czyli tyle, ile zaplanowaliśmy. W przód i w tył przesunęła się najwyżej o ok. 4 mm.

## Pierwszy krok w powietrzu

![Cztery fazy kroku: stopa z tyłu, w górze, z przodu i powrót](zdjecia/krok.jpg)

| Pomiar | Plan | Wyszło |
| --- | --- | --- |
| Długość kroku | 30 mm | ok. 31 mm |
| Podniesienie stopy | 20 mm | ok. 18-21 mm |
| Powrót do początku | 0 mm różnicy | ok. 1 mm |
| Wysokość z przodu i z tyłu | taka sama | z przodu ok. 4 mm niżej |

Noga wykonała cały krok płynnie. Do zdjęć powtórzyliśmy go z postojem w czterech miejscach, więc pomiary dotyczą tych czterech pozycji, a nie drogi między nimi.

## Co poszło nie tak i czego nas nauczyło

**Kolano skakało do góry przy wyłączaniu.** Program wysyłał na koniec bardzo krótki impuls, 5 us, i zakładał, że serwo go zignoruje. Nasze potraktowało go jak polecenie i pojechało na koniec zakresu, do ok. 115-120°. Po usunięciu tego impulsu skoki zniknęły. **Wyłączaj wyjście od razu, bez impulsów „na zero”.**

**Płytka wisiała na drodze nogi.** Zauważyliśmy to na zdjęciu przed pierwszym ruchem uda i poczekaliśmy, aż Arek położy ją na korpusie.

![Płytka sterownika wisząca przy nodze i ta sama płytka odłożona na korpus](zdjecia/plytka.jpg)

**„Noga się nie rusza”, a ruszała się.** Krok o 1° jest niewidoczny dla oka. Kolano przeszło z 24° na 42°, a wyglądało na to, że stoi. Dopiero dwa zdjęcia obok siebie pokazały różnicę.

**Przypadkowy klawisz zapisał granicę.** Program nie pozwalał potem zejść niżej. Po każdej serii warto zajrzeć do zapisanego pliku.

**Trzymanie wyłącza się po 10 sekundach.** To zabezpieczenie, ale za pierwszym razem zaskakuje.

## Jak bardzo ufać tym liczbom

- Kąty ze zdjęć mają błąd ok. 3°. Część zdjęć była ciemna, a na nodze nie było znaczników.
- Kolano prawdopodobnie zgina się o kilka stopni, może do 5°, mniej, niż każemy. Pasuje do tego różnica 4 mm wysokości stopy. Równie dobrze mogła ją dać lekko przekrzywiona kamera albo korpus. Zmierzymy to jeszcze raz, z trzema naklejkami i ekierką.
- Przesunięcie nogi od osi biodra, ok. 35 mm, zmierzyliśmy z grubsza.
- Noga wisiała w powietrzu i niczego nie dźwigała. Pod ciężarem psa zachowa się inaczej.
- Skalibrowana jest jedna noga z czterech.

## Co dalej

1. Dokładny pomiar prawego przedniego kolana.
2. Pozostałe trzy nogi według [planu](kalibracja-pozostalych-nog.md).
3. Mocniejszy zasilacz, zanim ruszą dwie nogi naraz.
4. Dopiero potem próba stania.

## Podziękowania

- [Model 3D SpotMicro](https://www.thingiverse.com/thing:3445283) i społeczność SpotMicroAI za [schematy elektroniki](https://gitlab.com/public-open-source/spotmicroai/electronics).
- [mike4192/spotMicro](https://github.com/mike4192/spotMicro) za opis kalibracji w dwóch pozycjach.
