# spotmicro_motion

Ruchy psa. Na razie jeden: stopa powoli idzie do góry i wraca na dół.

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
