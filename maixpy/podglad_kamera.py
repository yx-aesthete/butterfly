# PODGLAD + DETEKCJE po serialu: co kilka klatek wysyla pomniejszony
# JPEG (base64) z narysowanymi detekcjami; miedzy ramkami normalnie
# wypisuje detekcje osob (14) i aut (6). Odbiornik: podglad.py na Macu.
import gc
import time
import ubinascii

import sensor
import KPU as kpu

PERSON, CAR = 14, 6
CO_KLATEK = 8        # co ktora klatke wysylac obraz (115200 bps!)

sensor.reset(dual_buff=False)   # pojedynczy bufor: +150 KB RAM
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.QVGA)
sensor.skip_frames(30)

task = kpu.load(0x500000)
anchor = (1.08, 1.19, 3.42, 4.41, 6.63, 11.38, 9.42, 5.11, 16.62, 10.52)
kpu.init_yolo2(task, 0.25, 0.3, 5, anchor)

maly_ok = True
klatka = 0
clock = time.clock()
print("=== PODGLAD START ===")
while True:
    clock.tick()
    img = sensor.snapshot()
    res = kpu.run_yolo2(task, img)
    t = time.ticks_ms()
    if res:
        for r in res:
            if r.classid() == PERSON:
                img.draw_rectangle(r.rect(), color=(255, 0, 0), thickness=2)
                print("INFO %d osoba %.2f w%d h%d" % (t, r.value(), r.w(), r.h()))
            elif r.classid() == CAR:
                img.draw_rectangle(r.rect(), color=(0, 255, 0), thickness=2)
                print("INFO %d auto %.2f w%d h%d" % (t, r.value(), r.w(), r.h()))
    klatka += 1
    if klatka % CO_KLATEK == 0:
        try:
            gc.collect()
            img.mean_pool(4, 4)           # 80x60 w miejscu
            img.compress(quality=45)      # bufor JPEG ~1.5 KB
            print("RAMKA:" + ubinascii.b2a_base64(img).decode().strip())
        except Exception as e:
            print("INFO blad ramki:", e)
    if klatka % 45 == 0:
        print("F %d fps %.1f" % (t, clock.fps()))
