# POMIAR CZASOW POTOKU na K210: ile trwa snapshot, ile siec (KPU),
# ile cala petla. 200 klatek, potem podsumowanie i koniec.
import time

import sensor
import KPU as kpu

sensor.reset()
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.QVGA)
sensor.skip_frames(30)

task = kpu.load(0x500000)
anchor = (1.08, 1.19, 3.42, 4.41, 6.63, 11.38, 9.42, 5.11, 16.62, 10.52)
kpu.init_yolo2(task, 0.3, 0.3, 5, anchor)

N = 200
t_snap = []
t_kpu = []
t_petla = []
poprz = time.ticks_us()
for i in range(N):
    a = time.ticks_us()
    img = sensor.snapshot()
    b = time.ticks_us()
    res = kpu.run_yolo2(task, img)
    c = time.ticks_us()
    t_snap.append(time.ticks_diff(b, a))
    t_kpu.append(time.ticks_diff(c, b))
    t_petla.append(time.ticks_diff(c, poprz))
    poprz = c

def stat(nazwa, dane):
    dane = dane[5:]           # odetnij rozgrzewke
    sr = sum(dane) / len(dane) / 1000.0
    mx = max(dane) / 1000.0
    print("%s: srednio %.1f ms, max %.1f ms" % (nazwa, sr, mx))

print("=== POTOK (N=%d klatek) ===" % N)
stat("snapshot (kamera)", t_snap)
stat("KPU (siec YOLO2) ", t_kpu)
stat("cala petla       ", t_petla)
print("=> czestotliwosc: %.1f Hz" % (1000.0 / (sum(t_petla[5:]) / len(t_petla[5:]) / 1000.0)))
print("=== KONIEC POMIARU ===")
