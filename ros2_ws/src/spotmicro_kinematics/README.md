# spotmicro_kinematics

Odpowiada na pytanie: „jak ustawić biodro, udo i kolano, żeby stopa znalazła się w tym miejscu?”. To **kinematyka odwrotna**. Ten pakiet tylko liczy i niczym nie rusza.

## Jak to działa

1. **Patrzymy z przodu.** Położenie stopy na boki daje kąt biodra.
2. **Patrzymy z boku.** Udo, goleń i odcinek od biodra do stopy tworzą trójkąt. Znamy długości wszystkich boków, więc z twierdzenia cosinusów wychodzi kąt kolana, a potem uda.
3. **Sprawdzamy granice** z kalibracji serw. Jeśli staw by je przekroczył, program odmawia i mówi, który to staw.

Obliczenie w drugą stronę, z kątów do położenia stopy, to **kinematyka prosta**. Testy liczą tam i z powrotem w całym zakresie nogi i sprawdzają, czy wychodzi to samo.

## Wymiary

Są w [leg_geometry.yaml](config/leg_geometry.yaml): udo 110 mm i goleń 135 mm (zmierzone). Przesunięcie nogi od osi biodra, 55 mm, to na razie **założenie** z innego projektu. Wpływa na ruchy na boki, a nie na samo podnoszenie i kroki do przodu przy pionowej nodze.

## Co wychodzi dla naszej nogi

Policzone, jeszcze niesprawdzone na psie:

- Proponowana wysokość stania: ok. **205 mm** od osi biodra do podłogi, kolano zgięte ok. 67 stopni.
- Nogę można skrócić do ok. 180 mm, więc stopa uniesie się o ok. **25 mm**.
- Przy tej wysokości stopa może się przesuwać o ok. 30 mm do przodu i do tyłu.
- Niska pozycja, poniżej ok. 180 mm, i leżenie są poza zakresem kolana.

## Próba

```bash
cd ~/SpotMicro-doog/ros2_ws
colcon build --symlink-install && source install/setup.bash
ros2 run spotmicro_kinematics leg_angles --down 205
ros2 run spotmicro_kinematics leg_angles --down 185 --forward 30
```

`--down` to odległość stopy pod osią biodra w mm, `--forward` do przodu, `--out` na zewnątrz.

## Testy

```bash
cd ros2_ws/src/spotmicro_kinematics
python3 -m pytest test
```
