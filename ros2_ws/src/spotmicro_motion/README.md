# spotmicro_motion

Powolne ruchy jednej nogi, gdy pies stoi na stojaku:

- `foot_updown`: stopa idzie do góry i wraca na dół.
- `air_step`: jeden krok w powietrzu, czyli stopa w górę, do przodu, w dół i z powrotem.

## Jak to działa

`foot_updown` prowadzi stopę po pionowej linii, z 205 mm do 185 mm pod osią biodra i z powrotem. 20 razy na sekundę pyta kinematykę o kąty stawów i wysyła je na `/joint_commands`. Serwami nadal steruje tylko `servo_node`.

Uda i kolana nie ustawiamy osobno. Mówimy tylko, gdzie ma być stopa, a stawy same muszą się zgrać. Tak samo później powstanie krok.

## Zabezpieczenia

- Cały ruch jest policzony i sprawdzony z góry. Jeśli wychodzi poza granice albo jest za szybki, program nie zaczyna.
- Program sam nie włącza serw. Bez `/enable_servos` nic się nie ruszy.
- Gdy serwa zostaną wyłączone albo węzeł serw zniknie, program przestaje wysyłać polecenia.
- Po zakończeniu i po Ctrl+C **noga trzyma ostatnią pozycję**. Wyłącza ją dopiero `/enable_servos` z `false` albo odłączenie 6 V.

## Próba na sucho

Terminal 1:

```bash
cd ~/SpotMicro-doog/ros2_ws
colcon build --symlink-install && source install/setup.bash
ros2 launch spotmicro_servo servo.launch.py max_speed:=0.25
```

Terminal 2:

```bash
cd ~/SpotMicro-doog/ros2_ws && source install/setup.bash
ros2 service call /enable_servos std_srvs/srv/SetBool "{data: true}"
ros2 run spotmicro_motion foot_updown
```

Program wypisuje „Cykl 1 z 3” i kolejne, a po około pół minuty kończy.

## Próba z prawdziwą nogą

Dopiero gdy przejdzie [próba 3 całej nogi](../spotmicro_servo/README.md#próba-3-cała-noga), z tymi samymi zasadami bezpieczeństwa. Pod osią biodra musi być co najmniej 26 cm wolnego miejsca, bo wyprostowana noga ma 24,5 cm.

W terminalu 1 dodaj `dry_run:=false`, a w terminalu 2 zacznij od jednego cyklu:

```bash
ros2 run spotmicro_motion foot_updown --cycles 1
```

Co zobaczysz:

1. Kolano, udo i biodro włączają się po kolei, co sekundę. **Każdy z tych pierwszych ruchów jest szybki.** Potem stawy powoli dochodzą do pozycji startowej.
2. Sekunda przerwy.
3. Stopa przez 3 sekundy podnosi się o 2 cm i przez 3 sekundy wraca. Kolano zgina się przy tym z 67 do 82 stopni.

Linijka postawiona obok nogi pokaże, czy stopa idzie pionowo i czy podnosi się o 2 cm. To pierwsze prawdziwe sprawdzenie kalibracji i wymiarów.

Na koniec:

```bash
ros2 service call /enable_servos std_srvs/srv/SetBool "{data: false}"
```

Potem wyłącz 6 V i zatrzymaj węzeł serw przez Ctrl+C.

## Krok w powietrzu

Dopiero gdy `foot_updown` prowadzi stopę prosto w górę i w dół. Uruchamia się tak samo, najpierw na sucho, a potem z `dry_run:=false` w terminalu 1:

```bash
ros2 run spotmicro_motion air_step --cycles 1
```

Krok ma dwie fazy po 5 sekund:

1. **Przeniesienie.** Stopa zaczyna 15 mm za osią biodra, idzie łukiem 20 mm w górę i kończy 15 mm przed osią.
2. **Podparcie.** Stopa wraca do tyłu po prostej, cały czas 205 mm pod biodrem. Na podłodze właśnie ta część przesuwałaby psa do przodu.

| Chwila | Stopa | Udo | Kolano |
| --- | --- | --- | --- |
| 0 s | 15 mm z tyłu, na dole | 41 stopni do tyłu | 66 stopni |
| 2,5 s | pod biodrem, 20 mm wyżej | 46 stopni do tyłu | 82 stopnie |
| 5 s | 15 mm z przodu, na dole | 33 stopnie do tyłu | 66 stopni |
| 7,5 s | pod biodrem, na dole | 37 stopni do tyłu | 67 stopni |
| 10 s | 15 mm z tyłu, na dole | 41 stopni do tyłu | 66 stopni |

Pod osią biodra zostaw 26 cm wolnego miejsca, a z przodu i z tyłu nogi po 25 cm, bo pierwsze ruchy stawów są szybkie i nie idą po ścieżce kroku. Stopa kończy z tyłu, a noga trzyma tę pozycję, dopóki nie wyłączysz serw.

Większy krok: `--length`, wyższe podniesienie: `--lift`, w milimetrach. Program sam odmówi, jeśli noga tego nie sięgnie albo ruch byłby za szybki.
