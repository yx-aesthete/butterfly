"""Podglad kamery Z DETEKCJA — rysuje ramki modelu Person i strumieniuje.

Sluzy do zobaczenia na zywo, co model faktycznie wykrywa (zmierzone: ~24%
detekcji przy progu 0.1 — wiec przez wiekszosc czasu ramek NIE bedzie, to
normalne dla obecnego, slabego modelu).

Model: /sd/model.kmodel (jednoklasowy Person, wejscie 224x224, siatka 7x7).
Kotwice i prog z firmware/mission.py.

Protokol:
  F:<jpeg_b64>                       (klatka z narysowanymi ramkami)
  Y <n> <cx> <cy> <w> <h> <conf>     (jedna linia na detekcje; wsp. w px 224)
  V <fps> <n_det>
  #<log>
Komendy: Q <10..90> (jakosc), T <0..90> (prog % *100, np. T 10 = 0.10)
"""
import gc
import sys
import time

import sensor
import image
import ubinascii
import KPU as kpu

from mission import (YOLO_ANCHORS, YOLO_GRID, YOLO_LABELS, YOLO_MODEL_PATH,
                     YOLO_NMS, YOLO_OUT_CH, YOLO_THRESHOLD)
from util.link import CommandReader

# kolor ramki wg klasy: osoba = zielony, pojazd = niebieski
_CLASS_COLOR = ((0, 255, 0), (60, 160, 255))


def run():
    try:
        sensor.reset(dual_buff=False)
        sensor.set_pixformat(sensor.RGB565)
        sensor.set_framesize(sensor.QVGA)      # 320x240
        sensor.set_windowing((224, 224))       # KPU wymaga 224x224
        sensor.skip_frames(time=800)
        sensor.run(1)
        print("#PODGLAD_YOLO kamera 224x224")

        task = None
        try:
            task = kpu.load(YOLO_MODEL_PATH)
            # kmodel v4 wymaga jawnego ksztaltu wyjscia PRZED run_yolo2
            kpu.set_outputs(task, 0, YOLO_GRID, YOLO_GRID, YOLO_OUT_CH)
            a = list(YOLO_ANCHORS)
            kpu.init_yolo2(task, YOLO_THRESHOLD, YOLO_NMS, len(a) // 2, a)
            print("#YOLO OK: %s prog=%.2f kotwic=%d wy=%dx%dx%d"
                  % (YOLO_MODEL_PATH, YOLO_THRESHOLD, len(a) // 2,
                     YOLO_GRID, YOLO_GRID, YOLO_OUT_CH))
        except Exception as e:
            print("#YOLO FAIL: %s" % e)

        cmd = CommandReader()
        clock = time.clock()
        quality = 60
        frame = 0
        while True:
            clock.tick()
            for line in cmd.poll():
                p = line.split()
                if not p:
                    continue
                if p[0] == "Q" and len(p) > 1:
                    quality = max(10, min(90, int(p[1])))
                elif p[0] == "T" and len(p) > 1 and task:
                    thr = max(1, min(90, int(p[1]))) / 100.0
                    kpu.init_yolo2(task, thr, YOLO_NMS,
                                   len(YOLO_ANCHORS) // 2, list(YOLO_ANCHORS))
                    print("#PROG %.2f" % thr)

            img = sensor.snapshot()
            n = 0
            if task:
                try:
                    dets = kpu.run_yolo2(task, img)
                except Exception as e:
                    dets = None
                    print("#YOLOERR %s" % e)
                if dets:
                    for d in dets:
                        cid = d.classid()
                        col = _CLASS_COLOR[cid] if cid < len(_CLASS_COLOR) else (255, 255, 0)
                        img.draw_rectangle(d.rect(), color=col, thickness=2)
                        cx = d.x() + d.w() // 2
                        cy = d.y() + d.h() // 2
                        img.draw_cross(cx, cy, color=(255, 0, 0), size=6)
                        lbl = YOLO_LABELS[cid] if cid < len(YOLO_LABELS) else "?"
                        img.draw_string(d.x(), max(0, d.y() - 12), lbl, color=col, scale=1.5)
                        # Y <n> <cx> <cy> <w> <h> <conf> <klasa>
                        print("Y %d %d %d %d %d %.2f %s"
                              % (n, cx, cy, d.w(), d.h(), d.value(), lbl))
                        n += 1

            gc.collect()
            img.compress(quality=quality)
            print("F:" + ubinascii.b2a_base64(img).decode().strip())
            if frame % 5 == 0:
                print("V %.1f %d" % (clock.fps(), n))
            frame += 1
    except Exception as e:
        print("#FATAL", e)
        sys.print_exception(e)
