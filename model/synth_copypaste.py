#!/usr/bin/env python3
"""Synteza copy-paste: RZADKIE sceny 224x224 (1 obiekt + duzo tla).

Diagnoza 3 porazek: gesty VisDrone uczyl model "przewiduj pojazd WSZEDZIE".
Lek: sceny jak w deploymentcie — wieksza czesc kadru to puste tlo, a obiekt
(auto/osoba) to pojedynczy, konkretny ksztalt wklejony w losowe miejsce.

Foreground: ciasne wycinki DUZYCH, ostrych aut/osob z VisDrone (native >= prog),
            wklejane z PIÓRKOWANĄ alfą (bez twardej krawedzi prostokata).
Background: nadir SAR (dzicz/grunt) + kafle drog z VisDrone.
Rozklad:    35% scen PUSTYCH (negatywy), 45% z 1 obiektem, 20% z 2.
Skala:      auto 40-110 px @224, osoba 14-45 px  (realia 15-30 m).

Wyjscie prosto do dataset2_processed/ (bez bucket-crop) + config + kotwice.
"""
import glob
import json
import os
import random
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

ROOT = Path(__file__).parent.resolve()
VIS = ROOT / "dataset2.voc" / "visdrone"
NADIR = ROOT / "dataset2.voc" / "test"
OUT = ROOT / "dataset2_processed"
NET = 224
SEED = 42

N_TRAIN = 9000
N_VAL = 1000
P_EMPTY, P_ONE = 0.35, 0.45          # reszta -> 2 obiekty
VEH_MIN_NATIVE, PER_MIN_NATIVE = 50, 26
VEH_PX = (40, 110)                    # docelowy rozmiar @224
PER_PX = (14, 45)


def build_fg_index():
    """(img_path, (x1,y1,x2,y2), klasa) dla duzych, ostrych obiektow."""
    veh, per = [], []
    for xf in glob.glob(str(VIS / "*.xml")):
        img = xf[:-4] + ".jpg"
        if not os.path.exists(img):
            continue
        r = ET.parse(xf).getroot()
        for o in r.findall("object"):
            nm = o.find("name").text.strip().lower()
            b = o.find("bndbox")
            x1, y1, x2, y2 = (int(b.find(k).text) for k in
                              ("xmin", "ymin", "xmax", "ymax"))
            s = max(x2 - x1, y2 - y1)
            if nm == "vehicle" and s >= VEH_MIN_NATIVE:
                veh.append((img, (x1, y1, x2, y2)))
            elif nm == "person" and s >= PER_MIN_NATIVE:
                per.append((img, (x1, y1, x2, y2)))
    return veh, per


def cutout(entry, rng):
    """Wytnij obiekt z piorkowana alfa (RGBA), lekko ciasno."""
    img_path, (x1, y1, x2, y2) = entry
    im = Image.open(img_path).convert("RGB")
    w, h = x2 - x1, y2 - y1
    mx, my = int(w * 0.08), int(h * 0.08)
    cx1, cy1 = max(0, x1 - mx), max(0, y1 - my)
    cx2, cy2 = min(im.width, x2 + mx), min(im.height, y2 + my)
    crop = im.crop((cx1, cy1, cx2, cy2)).convert("RGBA")
    cw, ch = crop.size
    # alfa: pelna w prostokacie obiektu, piorkowana na marginesie
    mask = Image.new("L", (cw, ch), 0)
    d = ImageDraw.Draw(mask)
    ox1, oy1 = x1 - cx1, y1 - cy1
    d.rounded_rectangle([ox1, oy1, ox1 + w, oy1 + h],
                        radius=int(min(w, h) * 0.18), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(max(1, int(min(w, h) * 0.08))))
    crop.putalpha(mask)
    return crop, (ox1, oy1, ox1 + w, oy1 + h)


def _boxes_of(xml):
    r = ET.parse(xml).getroot()
    out = []
    for o in r.findall("object"):
        b = o.find("bndbox")
        out.append(tuple(int(b.find(k).text)
                         for k in ("xmin", "ymin", "xmax", "ymax")))
    return out


def bg_tiles():
    """(path, boxes) — boxes sluza do ODRZUCENIA kafli z obiektami (kontaminacja)."""
    tiles = []
    for p in glob.glob(str(NADIR / "*.jpg")):      # nadir dzicz/grunt
        xml = p[:-4] + ".xml"
        boxes = _boxes_of(xml) if os.path.exists(xml) else []
        tiles.append((p, boxes))
    vd = glob.glob(str(VIS / "*.jpg"))
    random.Random(1).shuffle(vd)
    for p in vd[:1200]:                            # drogi/pola z VisDrone
        tiles.append((p, _boxes_of(p[:-4] + ".xml")))
    return tiles


def _clean(x, y, boxes):
    """Czy kafel [x,y,x+NET,y+NET] jest WOLNY od obiektow zrodlowych."""
    return all(x + NET <= b[0] or x >= b[2] or y + NET <= b[1] or y >= b[3]
               for b in boxes)


def random_bg(tiles, rng):
    for _try in range(40):
        p, boxes = rng.choice(tiles)
        im = Image.open(p).convert("RGB")
        if min(im.size) < NET:
            im = im.resize((max(NET, im.width), max(NET, im.height)))
        x = rng.randint(0, im.width - NET)
        y = rng.randint(0, im.height - NET)
        if _clean(x, y, boxes):                     # tylko czyste tlo
            return im.crop((x, y, x + NET, y + NET))
    # awaryjnie: nadir (rzadki), przeskaluj caly
    p, _ = tiles[0]
    return Image.open(p).convert("RGB").resize((NET, NET))


def degrade(im, rng):
    im = ImageEnhance.Brightness(im).enhance(rng.uniform(0.85, 1.15))
    im = ImageEnhance.Contrast(im).enhance(rng.uniform(0.9, 1.15))
    if rng.random() < 0.2:
        im = im.filter(ImageFilter.GaussianBlur(rng.uniform(0.2, 0.5)))
    a = np.asarray(im, np.int16)
    a = np.clip(a + np.random.normal(0, rng.uniform(1, 4), a.shape), 0, 255)
    # RGB565
    a = a.astype(np.uint8)
    a[..., 0] &= 0xF8
    a[..., 1] &= 0xFC
    a[..., 2] &= 0xF8
    return Image.fromarray(a, "RGB")


def paste_one(canvas, boxes, fg_entry, cls, rng):
    crop, (bx1, by1, bx2, by2) = cutout(fg_entry, rng)
    bw, bh = bx2 - bx1, by2 - by1
    target = rng.uniform(*(VEH_PX if cls == "vehicle" else PER_PX))
    scale = target / max(bw, bh)
    nw, nh = max(6, int(crop.width * scale)), max(6, int(crop.height * scale))
    crop = crop.resize((nw, nh), Image.LANCZOS)
    ang = rng.uniform(-20, 20) if cls == "vehicle" else rng.uniform(-180, 180)
    crop = crop.rotate(ang, expand=True, resample=Image.BICUBIC)
    if rng.random() < 0.5:
        crop = crop.transpose(Image.FLIP_LEFT_RIGHT)
    cw, ch = crop.size
    for _try in range(12):
        px = rng.randint(0, NET - cw) if cw < NET else 0
        py = rng.randint(0, NET - ch) if ch < NET else 0
        nb = (px, py, px + cw, py + ch)
        if all(nb[2] < b[0] or nb[0] > b[2] or nb[3] < b[1] or nb[1] > b[3]
               for b in boxes):
            canvas.paste(crop, (px, py), crop)
            boxes.append(nb)
            return (cls, nb)
    return None


def write_voc(path, fname, objs):
    ann = ET.Element("annotation")
    ET.SubElement(ann, "filename").text = fname
    sz = ET.SubElement(ann, "size")
    ET.SubElement(sz, "width").text = str(NET)
    ET.SubElement(sz, "height").text = str(NET)
    ET.SubElement(sz, "depth").text = "3"
    for cls, (x1, y1, x2, y2) in objs:
        o = ET.SubElement(ann, "object")
        ET.SubElement(o, "name").text = cls
        bb = ET.SubElement(o, "bndbox")
        for k, v in zip(("xmin", "ymin", "xmax", "ymax"), (x1, y1, x2, y2)):
            ET.SubElement(bb, k).text = str(int(max(0, min(NET, v))))
    ET.ElementTree(ann).write(path)


def n_objects(rng):
    r = rng.random()
    return 0 if r < P_EMPTY else 1 if r < P_EMPTY + P_ONE else 2


def main():
    rng = random.Random(SEED)
    np.random.seed(SEED)
    veh, per = build_fg_index()
    tiles = bg_tiles()
    print("foreground: veh=%d per=%d | tla=%d" % (len(veh), len(per), len(tiles)))

    if OUT.exists():
        shutil.rmtree(OUT)
    for s in ("imgs", "anns", "imgs_validation", "anns_validation"):
        (OUT / s).mkdir(parents=True)

    inst = {"vehicle": 0, "person": 0, "empty": 0}
    for split, n, idir, adir in (("train", N_TRAIN, "imgs", "anns"),
                                 ("val", N_VAL, "imgs_validation",
                                  "anns_validation")):
        for i in range(n):
            canvas = random_bg(tiles, rng).convert("RGB")
            boxes, objs = [], []
            for _ in range(n_objects(rng)):
                cls = "vehicle" if rng.random() < 0.55 else "person"
                pool = veh if cls == "vehicle" else per
                got = paste_one(canvas, boxes, rng.choice(pool), cls, rng)
                if got:
                    objs.append(got)
                    inst[got[0]] += 1
            if not objs:
                inst["empty"] += 1
            canvas = degrade(canvas, rng)
            fn = "syn_%s_%05d.jpg" % (split, i)
            canvas.save(OUT / idir / fn, quality=90)
            write_voc(OUT / adir / (fn[:-4] + ".xml"), fn, objs)
        print("[%s] %d scen" % (split, n))
    print("instancje:", inst)


if __name__ == "__main__":
    main()
