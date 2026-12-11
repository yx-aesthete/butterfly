# CELOWNIK SYLWETKI: wykrywa czlowieka (model 20 klas VOC @0x500000,
# klasa person=14), rysuje KRZYZ przez caly kadr + CZERWONY KWADRAT
# na srodku sylwetki i prowadzi za nim korekcje na 4 serwach.
#
# - prog obnizony do 0.3: lapie tez BOKIEM i pod katem / z gory
#   (uwaga: model VOC nie byl uczony widoku pionowo z gory — skosem
#   dziala, pionowo bywa slabo; dlatego zbieramy klatki na SD do
#   dotrenowania wlasnego modelu)
# - COAST: po utracie celu trzyma ostatnia pozycje przez ~0.5 s
#   (bokiem detekcja migocze — celownik nie skacze)
import time

import sensor
import KPU as kpu
from machine import Timer, PWM

THRESHOLD = 0.3      # nisko = lapie bok / skos / czesciowa sylwetke
MAX_ANGLE = 25.0
SMOOTH = 0.3         # zwawa reakcja
COAST_KLATKI = 8     # ile klatek trzymac cel po utracie detekcji
PERSON = 14
DIR = (1, 1, -1, -1)             # kierunki S1..S4 (zmien znaki wg potrzeb)
CZERWONY = (255, 0, 0)
BIALY = (255, 255, 255)

PINY = (17, 24, 25, 33)
CHANNELS = (Timer.CHANNEL0, Timer.CHANNEL1, Timer.CHANNEL2, Timer.CHANNEL3)
serwa = []
for ch, pin in zip(CHANNELS, PINY):
    t = Timer(Timer.TIMER0, ch, mode=Timer.MODE_PWM)
    serwa.append(PWM(t, freq=50, duty=7.5, pin=pin))


def kat(i, a):
    a = max(-60.0, min(60.0, a))
    serwa[i].duty((a + 90.0) / 180.0 * 10.0 + 2.5)


sensor.reset()
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.QVGA)
sensor.skip_frames(30)

task = kpu.load(0x500000)
anchor = (1.08, 1.19, 3.42, 4.41, 6.63, 11.38, 9.42, 5.11, 16.62, 10.52)
kpu.init_yolo2(task, THRESHOLD, 0.3, 5, anchor)

ax, ay = 0.0, 0.0
cel_x, cel_y = 160, 120
coast = 0
clock = time.clock()
print("=== CELOWNIK SYLWETKI START ===")
while True:
    clock.tick()
    img = sensor.snapshot()
    res = kpu.run_yolo2(task, img)
    ludzie = [r for r in res if r.classid() == PERSON] if res else []
    if ludzie:
        p = max(ludzie, key=lambda r: r.w() * r.h())
        cel_x = p.x() + p.w() // 2
        cel_y = p.y() + p.h() // 2
        coast = COAST_KLATKI
        # obrys sylwetki (bialy, cienki)
        img.draw_rectangle(p.rect(), color=BIALY, thickness=1)
        img.draw_string(p.x(), p.y() - 12,
                        "CEL %d%%" % int(p.value() * 100), color=CZERWONY)
    elif coast > 0:
        coast -= 1          # chwilowa utrata — trzymaj ostatni cel

    if coast > 0:
        # KRZYZ przez caly kadr + czerwony kwadrat na srodku sylwetki
        img.draw_line(0, cel_y, 319, cel_y, color=CZERWONY, thickness=1)
        img.draw_line(cel_x, 0, cel_x, 239, color=CZERWONY, thickness=1)
        img.draw_rectangle(cel_x - 22, cel_y - 22, 44, 44,
                           color=CZERWONY, thickness=2)
        img.draw_cross(cel_x, cel_y, color=CZERWONY, size=8, thickness=2)
        ex = (cel_x - 160) / 160.0
        ey = (cel_y - 120) / 120.0
        ax = SMOOTH * ax + (1 - SMOOTH) * ex * MAX_ANGLE
        ay = SMOOTH * ay + (1 - SMOOTH) * ey * MAX_ANGLE
        print("cel %3d,%3d | poziom %+5.1f pion %+5.1f | fps %.1f"
              % (cel_x, cel_y, ax, ay, clock.fps()))
    else:
        ax *= 0.9
        ay *= 0.9
        print("szukam sylwetki... fps %.1f" % clock.fps())

    kat(0, DIR[0] * ax); kat(2, DIR[2] * ax)   # poziom: S1 / S3
    kat(1, DIR[1] * ay); kat(3, DIR[3] * ay)   # pion:   S2 / S4
