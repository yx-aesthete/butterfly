#!/usr/bin/env python3
"""Metryka NAPROWADZANIA (nie mAP) dla modelu Person.

mAP@0.5 karze luzne ramki (wymaga IoU>=0.5). Ale kapsula nie potrzebuje
ciasnej ramki — potrzebuje SRODKA celu, zeby wiedziec, w ktora strone
wychylic lotki. Model o niskim mAP moze miec DOBRY srodek.

Ten skrypt liczy dla wytrenowanego modelu (.tflite) na zbiorze walidacyjnym:
  D(tau)      = detection rate: % obrazow z >=1 detekcja powyzej progu tau
  C@R(tau)    = warunkowe centrowanie: % WYKRYTYCH, w ktorych srodek predykcji
                (top-1 po pewnosci) lezy w promieniu R od najblizszego srodka GT
  CHR@R       = D * C@R : % obrazow dajacych UZYTECZNY wektor sterowania
  MCE         = mediana i p90 bledu srodka, w % szerokosci kadru
Wyniki stratyfikowane po rozmiarze celu (male <20 px / srednie / duze),
bo to rozmiar decyduje o wykrywalnosci.

Uzycie:
  python3 4_metryka_naprowadzania.py \
      --model wyniki_dataset2/<run>/YOLO_best_mAP.tflite \
      --config config_dataset2.json \
      [--tau 0.1,0.2,0.3] [--radius 5,8,10,15]
"""
import argparse
import glob
import json
import os
import xml.etree.ElementTree as ET

import numpy as np


def _sigmoid(x):
    return 1.0 / (1.0 + np.exp(-x))


def _load_gt(xml_path, net):
    """Srodki i przekatne GT, przeskalowane do wejscia sieci [net x net]."""
    root = ET.parse(xml_path).getroot()
    sz = root.find("size")
    iw, ih = int(sz.find("width").text), int(sz.find("height").text)
    out = []
    for o in root.findall("object"):
        b = o.find("bndbox")
        x1, y1, x2, y2 = (float(b.find(t).text)
                          for t in ("xmin", "ymin", "xmax", "ymax"))
        cx = (x1 + x2) / 2 * net / iw
        cy = (y1 + y2) / 2 * net / ih
        diag = (((x2 - x1) * net / iw) ** 2 + ((y2 - y1) * net / ih) ** 2) ** 0.5
        out.append((cx, cy, diag))
    return out


def _decode_yolo(pred, anchors, net, grid):
    """Dekoduje wyjscie tiny-YOLOv2 (1 klasa) -> lista (cx, cy, conf) w px sieci.

    pred: tablica [grid, grid, n_anchor*(5+1)]. Zwraca surowe detekcje
    (bez NMS — bierzemy i tak tylko top-1 po pewnosci)."""
    na = len(anchors) // 2
    p = pred.reshape(grid, grid, na, 6)
    cell = net / grid
    dets = []
    for gy in range(grid):
        for gx in range(grid):
            for a in range(na):
                tx, ty, tw, th, to, tc = p[gy, gx, a]
                obj = _sigmoid(to) * _sigmoid(tc)      # 1 klasa
                cx = (gx + _sigmoid(tx)) * cell
                cy = (gy + _sigmoid(ty)) * cell
                dets.append((cx, cy, obj))
    return dets


def _run(model_path, config_path, taus, radii):
    import tensorflow as tf

    cfg = json.load(open(config_path))["model"]
    net = int(cfg["input_size"])
    anchors = cfg["anchors"]
    val_dir = os.path.join(os.path.dirname(config_path), "dataset2_processed")
    img_dir = os.path.join(val_dir, "imgs_validation")
    ann_dir = os.path.join(val_dir, "anns_validation")

    interp = tf.lite.Interpreter(model_path=model_path)
    interp.allocate_tensors()
    inp = interp.get_input_details()[0]
    out = interp.get_output_details()[0]
    grid = out["shape"][1]

    anns = sorted(glob.glob(os.path.join(ann_dir, "*.xml")))
    print("model: %s" % os.path.basename(model_path))
    print("walidacja: %d obrazow | wejscie %d | siatka %d\n"
          % (len(anns), net, grid))

    # zbierz per-obraz: najlepsza detekcja i najblizszy GT
    rows = []            # (size_bin, best_conf, center_err_or_None)
    for ann in anns:
        gts = _load_gt(ann, net)
        if not gts:
            continue
        base = os.path.splitext(os.path.basename(ann))[0]
        img_path = None
        for ext in (".jpg", ".jpeg", ".png"):
            c = os.path.join(img_dir, base + ext)
            if os.path.exists(c):
                img_path = c
                break
        if not img_path:
            continue

        raw = tf.io.decode_image(tf.io.read_file(img_path), channels=3)
        img = tf.image.resize(raw, (net, net)).numpy().astype("float32") / 255.0
        interp.set_tensor(inp["index"], img[None, ...])
        interp.invoke()
        pred = interp.get_tensor(out["index"])[0]

        dets = _decode_yolo(pred, anchors, net, grid)
        best = max(dets, key=lambda d: d[2]) if dets else (0, 0, 0.0)
        bx, by, bconf = best

        # najblizszy GT do predykcji (43% obrazow to >1 osoba)
        d = min(((bx - g[0]) ** 2 + (by - g[1]) ** 2) ** 0.5 for g in gts)
        gdiag = np.median([g[2] for g in gts])
        sbin = ("maly" if gdiag < 20 else "sredni" if gdiag < 35 else "duzy")
        rows.append((sbin, bconf, d))

    _report(rows, taus, radii, net)


def _report(rows, taus, radii, net):
    bins = ("maly", "sredni", "duzy", "WSZYSTKIE")
    print("=" * 68)
    for tau in taus:
        print("\n### prog pewnosci tau = %.2f" % tau)
        print("%-10s %6s %8s %8s   %s" % (
            "rozmiar", "N", "D(det)", "MCE%", "  ".join("CHR@%d%%" % r for r in radii)))
        for b in bins:
            sub = [r for r in rows if b == "WSZYSTKIE" or r[0] == b]
            if not sub:
                continue
            n = len(sub)
            det = [r for r in sub if r[1] >= tau]
            drate = len(det) / n
            errs = [r[2] for r in det]
            mce = (np.median(errs) / net * 100) if errs else float("nan")
            chr_cols = []
            for R in radii:
                rpx = R / 100.0 * net
                hit = sum(1 for e in errs if e <= rpx)
                chr_ = hit / n                       # D*C@R zlozone
                chr_cols.append("%5.0f%%" % (100 * chr_))
            print("%-10s %6d %7.0f%% %7.1f   %s"
                  % (b, n, 100 * drate, mce, "   ".join(chr_cols)))
    print("\nD(det)=% obrazow z detekcja | MCE=mediana bledu srodka (% kadru)")
    print("CHR@R=% obrazow, gdzie srodek predykcji jest w promieniu R% kadru")
    print("Do naprowadzania liczy sie CHR i MCE, NIE mAP.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--config", default="config_dataset2.json")
    ap.add_argument("--tau", default="0.1,0.2,0.3")
    ap.add_argument("--radius", default="5,8,10,15")
    a = ap.parse_args()
    taus = [float(x) for x in a.tau.split(",")]
    radii = [int(x) for x in a.radius.split(",")]
    _run(a.model, a.config, taus, radii)


if __name__ == "__main__":
    main()
