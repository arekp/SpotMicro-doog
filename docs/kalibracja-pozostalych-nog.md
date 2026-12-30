# Kalibracja trzech pozostałych nóg

Plan, jeszcze niewykonany. Cel: mniej przepinania, mniej ustawiania laptopa i jedna zgoda na większy kawałek pracy.

Skróty: PP = prawa przednia (gotowa), LP = lewa przednia, PT = prawa tylna, LT = lewa tylna.

**Model:** [SpotMicro, Deok-yeon Kim](https://www.thingiverse.com/thing:3445283), wersja z serwami MG996R. Ten model ma osobne części dla innych serw: pliki `_cls` są do CLS6336HV, a `_mg` do MG995 i MG996R. Pliki bez dopisku pasują do obu. Przy dodruku wybieraj `_mg`.

## 1. Kanały

Płytka ma cztery grupy po cztery wtyczki, więc każda noga dostaje swoją grupę. Ostatnia wtyczka w grupie zostaje pusta i trudniej się pomylić.

| Noga | Biodro | Udo | Kolano | Puste | Nazwy stawów |
| --- | --- | --- | --- | --- | --- |
| PP | 0 | 1 | 2 | 3 | `front_right_hip`, `front_right_thigh`, `front_right_knee` |
| LP | 4 | 5 | 6 | 7 | `front_left_hip`, `front_left_thigh`, `front_left_knee` |
| PT | 8 | 9 | 10 | 11 | `rear_right_hip`, `rear_right_thigh`, `rear_right_knee` |
| LT | 12 | 13 | 14 | 15 | `rear_left_hip`, `rear_left_thigh`, `rear_left_knee` |

Strony liczymy tak, jak patrzy pies. Podpisz każdą wtyczkę, np. „LP udo”. Jeśli któryś przewód nie sięga, numer można zmienić, bo to tylko wpis w ustawieniach.

## 2. Co jest lustrzane

**Kąty znaczą to samo we wszystkich nogach:** biodro plus = na zewnątrz psa, udo plus = do przodu, kolano plus = goleń do przodu. Tylne nogi zginają się w tę samą stronę co przednie. Zmienia się tylko to, w którą stronę kręci się serwo.

Przewidywany `direction` (1 = dłuższy impuls zwiększa kąt):

| Noga | Biodro | Udo | Kolano |
| --- | --- | --- | --- |
| PP, zmierzone | 1 | 1 | 1 |
| LP | -1 | -1 | -1 |
| PT | -1 | 1 | 1 |
| LT | 1 | -1 | -1 |

- **Udo i kolano** zależą od strony psa, bo serwa po lewej są zamontowane lustrzanie.
- **Biodro** zależy też od tego, czy noga jest z przodu, czy z tyłu.

To przewidywanie z [ustawień mike4192/spotMicro](https://github.com/mike4192/spotMicro/blob/master/spot_micro_motion_cmd/config/spot_micro_motion_cmd.yaml), przeliczone na nasze kąty. Dla PP zgadza się z pomiarem we wszystkich trzech stawach. Istnieją jednak wydruki z odwróconymi serwami bioder, dlatego **kierunek każdego stawu sprawdzamy pierwszym małym krokiem**. Do `servos.yaml` trafia tylko wynik pomiaru.

Impulsów PP nie wolno przepisywać do innych nóg, bo orczyki mogą być założone inaczej.

### Pierwszy ruch i przeszkody

**Każdy pierwszy impuls może skoczyć**, w każdym stawie i o nieznany kąt. W PP impuls 1500 us oznacza: biodro 8 stopni na zewnątrz, udo 5 do przodu, kolano 17 zgięcia. Jeśli pozostałe nogi składano tak samo, ustawienie stawu ręką blisko tych kątów da mały skok. Tego nie wiemy, dopóki nie sprawdzimy.

| Staw | Dokąd może iść | W co może uderzyć |
| --- | --- | --- |
| Biodro | tylko na zewnątrz, do ok. 38 stopni | do środka: stojak, korpus i druga noga; na zewnątrz: stopa odchodzi o ok. 14 cm, np. w ścianę |
| Udo, przednie nogi | od 58 do tyłu do 9 do przodu | z tyłu stojak i kable, z przodu osłona korpusu |
| Udo, tylne nogi | ten sam zakres, jeśli próba ręką go potwierdzi | z przodu stojak i przednia noga |
| Kolano, przednie nogi | od ok. 5 do 85 stopni | przedmioty przed psem |
| Kolano, tylne nogi | ten sam zakres, **udo pionowo albo do tyłu** | przednia noga po tej samej stronie |

Dlaczego ostrożniej z tyłu: przy pionowym udzie i kolanie 87 stopni stopa wysuwa się 13,5 cm do przodu. Osie przednich i tylnych nóg w podobnym modelu dzieli ok. 18,6 cm, więc zostaje ok. 5 cm minus grubość nogi. Naszego rozstawu nie zmierzono.

Na zdjęciu pies stoi blisko ściany. Przed lewymi nogami trzeba go odsunąć albo obrócić.

## 3. Procedura

### Raz, na początku, 6 V wyłączone (Arek)

1. Podpisz wtyczki i wepnij je według tabeli **tylko dla badanej nogi**.
2. Naklej na zewnętrznej stronie nogi trzy małe kropki: oś uda, oś kolana, koniec stopy. Oś uda to punkt, który nie przesuwa się, gdy kręcisz udem ręką. Zmierz odległości między kropkami.
3. Postaw laptop z boku, na wysokości kolana, prostopadle do nogi. W kadrze mają być wszystkie trzy kropki, a na jednym zdjęciu także ekierka przy nodze.

Kropki są po to, żeby Claude mógł liczyć kąt z trzech punktów, a nie zgadywać osi z krawędzi wydruku. Nikt nie mierzy linijką nogi, która jest pod napięciem.

### Kolano i udo jednej nogi, jedna zgoda

Kolejność: **PT, LP, LT**. PT ma laptop po tej samej stronie co PP, a LP i LT razem po drugiej.

1. **Ręką, 6 V wyłączone:** przeprowadź powoli każdy staw przez zakres z tabeli. Jeśli o coś zahacza, zmniejsz zakres. Potem ustaw udo prawie pionowo i kolano lekko zgięte, ok. 17 stopni.
2. **Zgoda na tę nogę.** Ręka na wyłączniku, 6 V włączone.
3. **Kolano, 1500 us, jeden impuls**, potem trzymanie i zdjęcie. Kąt przy 1500 us od razu mówi, czy orczyk pozwala nodze pracować:

   | Zgięcie przy 1500 us | Co dalej |
   | --- | --- |
   | 7-45 stopni | dobrze, serwo sięgnie potrzebnych 85 stopni |
   | mniej niż 7 | za mało zgięcia, stop; trzeba przestawić orczyk albo zmienić pozycję stania |
   | więcej niż 45 | można mierzyć dalej, ale prosta noga może być poza zasięgiem |

4. **Kolano dalej:** jeden krok, żeby poznać kierunek, potem zdjęcie przy prawie prostej nodze i przy ok. 80 stopniach.
5. **Udo:** 1500 us, kierunek, potem zdjęcie z tyłu przy ok. 50 stopniach i zdjęcie blisko pionu. Kolano wisi wtedy luźno.
6. 6 V wyłączone. Claude liczy środek, granice i kierunek.

Granic nie szukamy przez dojeżdżanie do oporu. Wystarczą kąty już sprawdzone na PP, z zapasem.

### Biodra na końcu, jedna zgoda na każde ustawienie laptopa

Laptop z przodu dla LP, potem z tyłu dla PT i LT. Przed pierwszym impulsem ustaw nogę ok. 8 stopni **na zewnątrz**. Impuls 1500 us, krok na kierunek, zdjęcie przy pionowej nodze i przy ok. 35 stopniach na zewnątrz. Ruchu do środka nie sprawdzamy.

### Zdjęcia

Kolano 3, udo 3, biodro 2, czyli **8 na nogę**. Trzecie zdjęcie kolana i uda sprawdza dwa pozostałe.

### Zgoda nie obejmuje niespodzianek

Wyłącz 6 V i zapytaj od nowa, gdy: rusza się inny staw niż miał, skok jest większy niż 30 stopni od przewidywania, coś się styka, buczy, grzeje albo kabel się napina, albo trzy zdjęcia nie zgadzają się o więcej niż 3 stopnie.

Po wpisaniu wyników do `servos.yaml` noga robi `foot_updown --leg NAZWA --cycles 1`. To osobna zgoda, bo pierwszy raz włączają się trzy stawy. Prób zatrzymywania węzła nie trzeba powtarzać na każdej nodze.

## 4. Dokładny kąt kolana

Kąt kolana wynika z odległości D między kropką uda i kropką stopy. Dla uda 110 mm i goleni 135 mm:

| Kolano | 0 | 45 | 60 | 66 | 80 | 85 | 90 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| D w mm | 245 | 227 | 212 | 206 | 188 | 181 | 174 |

- **Przy mocnym zgięciu** 1 stopień zmienia D o ok. 1,4 mm, więc ta metoda jest dokładna.
- **Przy prostej nodze** D prawie się nie zmienia. Tam sprawdzamy, czy trzy kropki leżą na jednej linii: 1 stopień to ok. 1 mm odchylenia kolana.
- **Ekierka na zdjęciu** pokazuje, czy obraz nie jest przekrzywiony: jej kąt musi wyjść 90 stopni, z błędem do 1 stopnia.
- **Udo** porównujemy z nitką z ciężarkiem. Korpus musi stać poziomo.

### Szablon 45° jako wspólny wzorzec kolana

Żółty szablon „Femur / Tibia / 45°” to [Nova Spotmicro leg Calibration tool](https://www.printables.com/model/182239-nova-spotmicro-leg-calibration-tool). Według autora służy do ustawienia 45 stopni obu części nogi i powinien pasować także do oryginalnego SpotMicro, czyli naszego. Rozumiemy to tak: udo i goleń są po 45 stopni od pionu, więc kolano jest zgięte o ok. 90 stopni. Autor tego nie potwierdził.

**Nie wpisuj 90 stopni jako wyniku.** Szablon opiera się o obudowy, a my liczymy kąt między osiami. Za to w każdej nodze ustawia prawie ten sam kąt, więc dobrze wyrównuje nogi między sobą.

**Raz, na prawej przedniej nodze, 6 V wyłączone:**

1. Ustaw nogę ręką w szablonie, bez dociskania. Obie krawędzie mają przylegać do obudów.
2. Zrób zdjęcie z trzema kropkami i ekierką i policz kąt między osiami. To jest **kąt szablonu**.
3. Powtórz całość trzy razy, za każdym razem zakładając szablon od nowa. Jeśli wyniki różnią się o więcej niż 2 stopnie, szablon nie nadaje się na wzorzec.

Ten sam kąt szablonu przyjmujemy potem dla każdej nogi.

**Na każdej nodze:**

1. **6 V wyłączone:** ustaw nogę w szablonie i zrób zdjęcie. To jest wzór dla tej nogi. Wyjmij szablon i nie ruszaj kamery.
2. **6 V włączone, ręce z dala:** doprowadź kolano w pobliże tej pozycji i zrób zdjęcie podczas trzymania.
3. Porównaj kąt z kropek na obu zdjęciach i popraw o 10-20 us. Powtarzaj, aż różnica spadnie poniżej 1-2 stopni.
4. Zapisz impuls razem ze zmierzonym kątem szablonu.

- **Szablon zakładamy tylko przy wyłączonym 6 V.** Zostawiony w nodze zablokowałby serwo.
- **Nie mierzymy szczeliny po wyłączeniu sygnału.** Serwo przestaje wtedy trzymać i goleń może opaść, więc szablon pokazałby inną pozycję niż ta, którą dało serwo. Dlatego porównujemy zdjęcia.
- Jeśli kąt szablonu jest większy niż 85 stopni albo leży poza zapisaną granicą kolana, nie dojeżdżaj do niego na siłę. Użyj wtedy metody z kropkami przy ok. 80 stopniach.
- Szablon daje jeden punkt. Drugi, przy prawie prostej nodze, nadal mierzymy z kropek.

### Prawe przednie kolano trzeba zmierzyć jeszcze raz

W próbie `foot_updown` stopa była ok. 10-14 mm za osią i 210 mm pod nią, zamiast 0 i 205. Jeśli kolano naprawdę zgina się o 5 stopni mniej, niż każemy, obliczenia dają 9 mm za osią i 210 mm. Jeden błąd kolana tłumaczy więc prawie całą różnicę. To mocna poszlaka, ale nie dowód, bo wszystko odczytano z tych samych zdjęć.

Pomiar trzema zdjęciami z kropkami (1350, 1800 i 2300 us) zrób razem z PT, bo laptop stoi po tej samej stronie. Musi być gotowy, zanim wszystkie nogi mają równo stać. Kroku w powietrzu nie blokuje. Do tego czasu nie zmieniamy wpisu w `servos.yaml`.

## 5. Zasilanie

[Karta katalogowa MG996R](https://people.ece.cornell.edu/land/courses/ece4760/FinalProjects/f2017/kmv48_rp625/kmv48_rp625/kmv48_rp625/MG996RTowerPro.pdf) podaje przy 6 V ok. 0,9 A w ruchu i 2,5 A przy zablokowaniu. Liczymy, że zasilacz daje 4 A.

| Praca | Wpięte | Z sygnałem naraz | Obecny zasilacz |
| --- | --- | --- | --- |
| Kalibracja | 3, jedna noga | 1 | wystarcza |
| Wolny ruch jednej nogi w powietrzu | 3 | 3, ok. 2,7 A | wystarcza, jeśli nic się nie zablokuje |
| Dwie nogi naraz | 6 | 6, ok. 5,4 A | **za słaby** |
| Stanie i chód | 12 | 12, do 30 A przy zablokowaniu wszystkich | **za słaby** |

- Wpięte serwo bez sygnału nie trzyma nogi, ale może drgnąć przy włączaniu 6 V. Dlatego wpinamy jedną nogę, a nie wszystkie.
- **Mocniejszy zasilacz jest potrzebny, zanim ruszą dwie nogi naraz**, i na pewno przed postawieniem psa.
- Do stania celujemy w dwa obwody 6 V po co najmniej 15 A pracy ciągłej, przód i tył osobno. To zapas policzony z karty, a nie pomiar.
- Takiego prądu nie prowadzimy przez płytkę PCA9685. Plus i minus serw idą z rozdzielacza, a z płytki tylko sygnał i wspólna masa.

## 6. Program `leg_sweep.py`

`servo_jog.py` trzyma nogę 10 sekund, a to za krótko na zdjęcie i odczyt kąta. `leg_sweep.py` prowadzi jeden staw przez listę impulsów, przy każdym czeka na zdjęcie do 60 sekund, a kąty zapisuje się na końcu. `servo_jog.py` zostaje jako zapas.

Program sprawdzono tylko bez sprzętu.

### Jak przebiega ruch

1. **Enter:** jeden impuls i sygnał wyłączony. Ten ruch może być szybki i daleki.
2. **`t`:** potwierdzasz, że noga niczego nie dotknęła. Bez tego program dalej nie pójdzie.
3. **ZDJĘCIE 1:** staw jest trzymany. Enter prowadzi go powoli do następnego przystanku.
4. Po ostatnim przystanku sygnał się wyłącza, a noga może opaść.

Do przystanków staw jedzie krokami po 10 us co 0,1 sekundy, najwyżej 1000 us na jeden Enter. Każdy klawisz podczas ruchu wyłącza sygnał. Tak samo działa każdy klawisz inny niż Enter podczas trzymania, 60 sekund bez Entera, Ctrl+C, Ctrl+Z, zerwanie SSH i błąd I2C. Nie pomoże tylko przy `kill -9` albo zawieszeniu Pi, dlatego ręka zostaje na wyłączniku.

### Polecenia dla prawej tylnej nogi

Na Pi, w katalogu repo. Najpierw to samo z `--dry-run`. Przez SSH potrzebne jest `ssh -t`.

```bash
# Kolano: kąt przy 1500 us i kierunek
python3 tools/leg_sweep.py --joint rear_right_knee --pulses 1500 1550
# Udo: kąt przy 1500 us i kierunek
python3 tools/leg_sweep.py --joint rear_right_thigh --pulses 1500 1450
# Biodro, w ostatniej rundzie
python3 tools/leg_sweep.py --joint rear_right_hip --pulses 1500 1450
```

Kolejne przystanki liczymy dopiero ze zdjęcia przy 1500 us:

`impuls = 1500 + kierunek x (kąt docelowy - kąt przy 1500 us) x us na stopień`

Kolano ma ok. 11,5 us na stopień, a udo i biodro ok. 12,2. Cele: kolano 5 i 80 stopni, udo 0 i 50 do tyłu, biodro 0 i 35 na zewnątrz. Wartości z tabeli obowiązują tylko, jeśli próba ręką je potwierdziła.

Przykład, **gdyby** kolano wyszło tak samo jak w PP (17 stopni, kierunek 1):

```bash
python3 tools/leg_sweep.py --joint rear_right_knee --pulses 1500 1360 2220
python3 tools/leg_sweep.py --joint rear_right_knee --angles 1500=17 1360=5 2220=80 --limits 1360 1800 2220
```

Drugie polecenie niczym nie rusza. Zastępuje poprzednie kąty stawu, wypisuje stary zapis i gotowy fragment do `servos.yaml`. Odmówi, jeśli staw nie był zatrzymany przy podanym impulsie, kąty nie pasują do siebie o więcej niż 3 stopnie albo granica wychodzi poza zmierzone impulsy.
