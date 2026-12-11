# SLEDZENIE TWARZY -> korekcje na 4 serwach (2 osie).
# Model twarzy pod 0x300000 (wejscie 320x240 = QVGA, bez okienkowania).
# Poziom (prawo/lewo)  -> para S1 (IO17) / S3 (IO25)
# Pion   (gora/dol)    -> para S2 (IO24) / S4 (IO33)
import time

import sensor
import KPU as kpu
from machine import Timer, PWM

MAX_ANGLE = 20.0     # maksymalna korekcja [st.]
SMOOTH = 0.5         # 0..0.9: wieksze = plynniej
THRESHOLD = 0.5
# kierunki na serwo (zmien znak, jesli lotka rusza sie odwrotnie niz chcesz)
DIR = (1, 1, -1, -1)   # S1, S2, S3, S4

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

task = kpu.load(0x300000)
anchor = (1.889, 2.5245, 2.9465, 3.94056, 3.99987, 5.3658,
          5.155437, 6.92275, 6.718375, 9.01025)
kpu.init_yolo2(task, THRESHOLD, 0.3, 5, anchor)

ax = 0.0   # korekcja pozioma (wygladzona)
ay = 0.0   # korekcja pionowa
clock = time.clock()
print("=== SLEDZENIE TWARZY START ===")
while True:
    clock.tick()
    img = sensor.snapshot()
    res = kpu.run_yolo2(task, img)
    if res:
        f = max(res, key=lambda r: r.w() * r.h())
        img.draw_rectangle(f.rect(), thickness=2)
        cx = f.x() + f.w() // 2
        cy = f.y() + f.h() // 2
        ex = (cx - 160) / 160.0          # prawo(+) / lewo(-)
        ey = (cy - 120) / 120.0          # dol(+) / gora(-)
        ax = SMOOTH * ax + (1 - SMOOTH) * ex * MAX_ANGLE
        ay = SMOOTH * ay + (1 - SMOOTH) * ey * MAX_ANGLE
        kat(0, DIR[0] * ax)   # S1 poziom
        kat(2, DIR[2] * ax)   # S3 poziom (lustrzanie)
        kat(1, DIR[1] * ay)   # S2 pion
        kat(3, DIR[3] * ay)   # S4 pion (lustrzanie)
        print("twarz cx=%3d cy=%3d | poziom %+5.1f pion %+5.1f | fps %.1f"
              % (cx, cy, ax, ay, clock.fps()))
    else:
        # brak twarzy: powoli wracaj na srodek
        ax *= 0.85
        ay *= 0.85
        kat(0, DIR[0] * ax); kat(2, DIR[2] * ax)
        kat(1, DIR[1] * ay); kat(3, DIR[3] * ay)
        print("brak twarzy, fps %.1f" % clock.fps())
