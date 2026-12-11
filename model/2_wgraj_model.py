#!/usr/bin/env python3
"""KROK 3: sprawdza kmodel, generuje skrypt dla plytki i wgrywa.

Uzycie:
    python3 2_wgraj_model.py model.kmodel            # sprawdz + wygeneruj skrypt
    python3 2_wgraj_model.py model.kmodel --sd       # + skopiuj na karte SD
    python3 2_wgraj_model.py model.kmodel --flash    # + wgraj we flash (0x300000)
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

PORT = "/dev/cu.usbserial-89522CB75A"
ADRES = 0x300000

plik = Path(sys.argv[1] if len(sys.argv) > 1 else "model.kmodel")
if not plik.exists():
    sys.exit(f"BLAD: nie ma {plik}")

dane = plik.read_bytes()
naglowek = dane[:8]
if naglowek[:4] == b"LDMK":
    wersja = 4
elif int.from_bytes(naglowek[:4], "little") == 3:
    wersja = 3
else:
    wersja = 0
mb = len(dane) / 1e6
print(f"plik      : {plik}  ({mb:.2f} MB)")
print(f"kmodel    : V{wersja}" if wersja else "kmodel    : NIEROZPOZNANY (to na pewno kmodel?)")
if wersja == 4:
    print("  -> wymaga firmware MaixPy >= 0.6.2 ORAZ kpu.set_outputs() po kpu.load()")
if mb > 1.9:
    print(f"  UWAGA: {mb:.2f} MB to duzo. Firmware 'full' zostawia ~2 MB na model —")
    print("         spodziewaj sie 'Out of memory' przy kpu.load().")
    print("         Uzyj firmware 'minimum_with_ide_support' albo mniejszej sieci.")

kot = Path("kotwice.txt")
anchor = "(1.0, 1.0, 2.0, 2.0, 3.0, 3.0, 4.0, 4.0, 5.0, 5.0)"
klasy = ["obiekt"]
if kot.exists():
    for lin in kot.read_text().splitlines():
        if lin.startswith("anchor"):
            anchor = lin.split("=", 1)[1].strip()
        if lin.startswith("klasy"):
            klasy = json.loads(lin.split("=", 1)[1].strip())
    print(f"kotwice   : z kotwice.txt")
else:
    print("kotwice   : BRAK kotwice.txt — wstaw recznie do wygenerowanego skryptu!")
print(f"klasy     : {klasy}")

wyj = 5 * (5 + len(klasy))
zrodlo = f'''# WYGENEROWANE przez 2_wgraj_model.py — wlasny model na K210.
# VGA + windowing = 2x zasieg (zweryfikowane: crop, nie skalowanie).
import time

import sensor
import KPU as kpu
from machine import Timer, PWM

KLASY = {json.dumps(klasy, ensure_ascii=False)}
PROG = 0.3
MAX_ANGLE = 20.0
SMOOTH = 0.3
PINY = (17, 24, 25, 33)
DIR = (1, 1, -1, -1)

CH = (Timer.CHANNEL0, Timer.CHANNEL1, Timer.CHANNEL2, Timer.CHANNEL3)
serwa = [PWM(Timer(Timer.TIMER0, c, mode=Timer.MODE_PWM), freq=50, duty=7.5, pin=p)
         for c, p in zip(CH, PINY)]


def kat(i, a):
    a = max(-60.0, min(60.0, a))
    serwa[i].duty((a + 90.0) / 180.0 * 10.0 + 2.5)


sensor.reset(dual_buff=False)
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.VGA)          # duzy kadr...
sensor.set_windowing((224, 224))          # ...i CROP = 2x zasieg
sensor.set_auto_exposure(True)
sensor.skip_frames(30)

task = kpu.load("/sd/model.kmodel")       # albo kpu.load({hex(ADRES)})
{"kpu.set_outputs(task, 0, 7, 7, " + str(wyj) + ")   # OBOWIAZKOWE dla kmodel V4" if wersja == 4 else ""}
anchor = {anchor}
kpu.init_yolo2(task, PROG, 0.3, 5, anchor)

ax = ay = 0.0
clock = time.clock()
print("=== WLASNY MODEL START ===")
while True:
    clock.tick()
    img = sensor.snapshot()
    res = kpu.run_yolo2(task, img)
    if res:
        c = max(res, key=lambda r: r.w() * r.h())
        img.draw_rectangle(c.rect(), color=(255, 0, 0), thickness=2)
        cx, cy = c.x() + c.w() // 2, c.y() + c.h() // 2
        img.draw_cross(cx, cy, color=(255, 0, 0), size=10, thickness=2)
        ax = SMOOTH * ax + (1 - SMOOTH) * ((cx - 112) / 112.0) * MAX_ANGLE
        ay = SMOOTH * ay + (1 - SMOOTH) * ((cy - 112) / 112.0) * MAX_ANGLE
        print("%s %.2f w%d h%d | poziom %+.1f pion %+.1f | fps %.1f"
              % (KLASY[c.classid()] if c.classid() < len(KLASY) else "?",
                 c.value(), c.w(), c.h(), ax, ay, clock.fps()))
    else:
        ax *= 0.9
        ay *= 0.9
        print("szukam... fps %.1f" % clock.fps())
    kat(0, DIR[0] * ax); kat(2, DIR[2] * ax)
    kat(1, DIR[1] * ay); kat(3, DIR[3] * ay)
'''
Path("model_lot.py").write_text(zrodlo)
print("\n[gotowe] model_lot.py — skrypt dla plytki (kotwice i klasy juz wstawione)")

if "--sd" in sys.argv:
    karty = [p for p in Path("/Volumes").glob("*") if p.is_dir()]
    print("\nkarty:", [p.name for p in karty])
    cel = next((p for p in karty if p.name.upper() in ("K210", "NO NAME", "UNTITLED")), None)
    if cel:
        shutil.copy(plik, cel / "model.kmodel")
        shutil.copy("model_lot.py", cel / "model_lot.py")
        print(f"skopiowano na {cel}")
    else:
        print("nie znalazlem karty — skopiuj recznie model.kmodel na /Volumes/<karta>/")

if "--flash" in sys.argv:
    print(f"\nwgrywam pod {hex(ADRES)} ...")
    subprocess.run(["kflash", "-p", PORT, "-b", "1500000", "-B", "bit",
                    "-a", hex(ADRES), str(plik)])
