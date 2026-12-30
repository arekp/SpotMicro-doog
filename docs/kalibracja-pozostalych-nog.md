# Kalibracja trzech pozostałych nóg

Plan, jeszcze niewykonany. Cel: mniej przepinania, mniej ustawiania laptopa i jedna zgoda na większy kawałek pracy.

Skróty: PP = prawa przednia (gotowa), LP = lewa przednia, PT = prawa tylna, LT = lewa tylna.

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

## 6. Propozycja zmiany programu, jeszcze niezbudowana

Teraz trzymanie kończy się po 10 sekundach. Jeśli liczenie kąta ze zdjęcia trwa dłużej, noga opada i trzeba zaczynać od nowa. Dochodzi osobne uruchamianie dla każdego kanału.

Propozycja: mały program `tools/leg_sweep.py`, który korzysta z obecnego `servo_jog.py`.

- Prowadzi jeden staw przez podaną listę impulsów i przy każdym zatrzymuje się na zdjęcie. Kąty wpisuje się na końcu, wszystkie naraz.
- Przyjmuje nazwę stawu zamiast numeru kanału, więc trudniej ruszyć zły staw.
- **Bez zmian zostają:** krok 10 us, przerwa 0,1 s, najpierw jeden impuls, wyłączenie po 10 sekundach bez klawisza i zatrzymanie po zerwaniu połączenia. Każdy odcinek trzeba zacząć klawiszem, a dowolny klawisz w trakcie wyłącza sygnał.

Bez tego programu procedura też działa, tylko wolniej. Pierwsza noga zajęła ok. 33 minuty samej kalibracji, z trzema osobnymi zgodami i ustawieniami. Ile zyskamy, pokaże pierwsza tylna noga.
