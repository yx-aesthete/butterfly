# LICZNIK DETEKCJI do testow ekranowych: co klatke wypisuje detekcje
# osob (14) i aut (6) z ticks_ms plytki + wysokoscia bboxa w px.
# Prog NISKI (0.25) — mierzymy granice widzenia, nie pewnosc.
import time

import sensor
import KPU as kpu

PERSON, CAR = 14, 6

sensor.reset()
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.QVGA)
sensor.skip_frames(30)

task = kpu.load(0x500000)
anchor = (1.08, 1.19, 3.42, 4.41, 6.63, 11.38, 9.42, 5.11, 16.62, 10.52)
kpu.init_yolo2(task, 0.25, 0.3, 5, anchor)

klatka = 0
clock = time.clock()
print("=== LICZNIK DETEKCJI START ===")
while True:
    clock.tick()
    img = sensor.snapshot()
    res = kpu.run_yolo2(task, img)
    t = time.ticks_ms()
    if res:
        for r in res:
            if r.classid() == PERSON:
                print("D %d osoba %.2f w%d h%d" % (t, r.value(), r.w(), r.h()))
            elif r.classid() == CAR:
                print("D %d auto %.2f w%d h%d" % (t, r.value(), r.w(), r.h()))
    klatka += 1
    if klatka % 30 == 0:
        print("F %d fps %.1f" % (t, clock.fps()))
