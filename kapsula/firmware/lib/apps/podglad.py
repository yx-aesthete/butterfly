"""Podglad samej kamery w PELNEJ dostepnej rozdzielczosci — bez modelu.

Sluzy do oceny obrazu z kamery: ostrosc, kadr, jasnosc, realny FPS przy
danej rozdzielczosci. Zadnej sieci, zadnej detekcji — czysty tor wizyjny.

Rozdzielczosc wybierasz komenda z panelu (litera R), bo kazda ma inny
kompromis rozdzielczosc/FPS na laczu szeregowym:
  R 0  -> QQVGA 160x120   (najszybszy podglad)
  R 1  -> QVGA  320x240   (domyslny, dobry kompromis)
  R 2  -> VGA   640x480   (pelna matryca OV2640 — najwolniej po serialu)

WASKIM GARDLEM JEST LACZE, NIE KAMERA. Kamera robi VGA bez trudu; to
115200-baud UART + base64 sprawia, ze VGA schodzi do ~1 kl/s. Prawdziwie
pelna rozdzielczosc obejrzysz przez zapis na karte SD (osobny tryb), nie
przez podglad na zywo. Tu chodzi o SPRAWDZENIE obrazu, nie o plynny stream.

Protokol:
  F:<jpeg_base64>
  V <w> <h> <fps> <bajty_jpeg>     (status podgladu)
  #<log>
Komendy: R <0|1|2> | Q <10..90>  (jakosc JPEG)
"""
import gc
import sys
import time

import sensor
import ubinascii

from util.link import CommandReader

_MODES = (
    ("QQVGA", sensor.QQVGA, 160, 120),
    ("QVGA", sensor.QVGA, 320, 240),
    ("VGA", sensor.VGA, 640, 480),
)


def _set_mode(idx):
    name, fs, w, h = _MODES[idx]
    sensor.set_framesize(fs)
    try:
        sensor.set_windowing((w, h))   # pelna klatka, bez przycinania
    except Exception:
        pass
    sensor.skip_frames(time=300)
    print("#PODGLAD %s %dx%d" % (name, w, h))
    return w, h


def run():
    try:
        sensor.reset(dual_buff=False)
        sensor.set_pixformat(sensor.RGB565)
        mode = 1
        w, h = _set_mode(mode)
        quality = 60
        cmd = CommandReader()
        clock = time.clock()
        print("#READY podglad (pelny obraz, bez modelu)")

        frame = 0
        while True:
            clock.tick()
            for line in cmd.poll():
                p = line.split()
                if not p:
                    continue
                if p[0] == "R" and len(p) > 1:
                    m = int(p[1])
                    if 0 <= m < len(_MODES):
                        mode = m
                        w, h = _set_mode(mode)
                elif p[0] == "Q" and len(p) > 1:
                    quality = max(10, min(90, int(p[1])))
                    print("#JAKOSC %d" % quality)

            img = sensor.snapshot()
            gc.collect()
            img.compress(quality=quality)         # PELNA rozdzielczosc, bez mean_pool
            b64 = ubinascii.b2a_base64(img).decode().strip()
            print("F:" + b64)
            if frame % 5 == 0:
                # img.size() = rozmiar skompresowanego JPEG w bajtach
                print("V %d %d %.1f %d" % (w, h, clock.fps(), img.size()))
            frame += 1
    except Exception as e:
        print("#FATAL", e)
        sys.print_exception(e)
