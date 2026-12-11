#!/usr/bin/env python3
"""VisDrone-DET -> Pascal VOC, mapowanie 2-klasowe person|vehicle.

Wpina sie pod istniejacy pipeline 1_przygotuj_dataset2.py: pisze XML + linkuje
obraz do dataset2.voc/visdrone/ (ten sam stem), a pipeline robi reszte
(bucket-crop, degradacja OV2640, split per scena).

Mapowanie (po indeksie 'category' w VisDrone, 0-indeksowane):
  1 pedestrian, 2 people        -> person
  4 car, 5 van, 6 truck, 9 bus  -> vehicle
  reszta (0 ignored, 3 bicycle, 7/8 tricycle, 10 motor, 11 others) -> POMIN
Pomijamy tez linie score==0 (regiony ignorowane).

Podprobkowanie: VisDrone ma ocean aut i malo osob. Zeby nie zatopic klasy
'person', preferujemy klatki Z OSOBAMI i ograniczamy liczbe klatek.

Uzycie:
  python3 visdrone_to_voc.py --limit-person 1200 --limit-vehicle-only 800
"""
import argparse
import os
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).parent.resolve()
SRC_DIRS = [ROOT / "visdrone" / "VisDrone2019-DET-train",
            ROOT / "visdrone" / "VisDrone2019-DET-val"]
OUT = ROOT / "dataset2.voc" / "visdrone"

CAT_MAP = {1: "person", 2: "person", 4: "vehicle", 5: "vehicle",
           6: "vehicle", 9: "vehicle"}


def parse_ann(txt_path):
    """Zwraca liste (name, xmin, ymin, xmax, ymax); pomija ignored/score0."""
    objs = []
    for line in txt_path.read_text().splitlines():
        p = line.strip().rstrip(",").split(",")
        if len(p) < 6:
            continue
        try:
            left, top, w, h = int(p[0]), int(p[1]), int(p[2]), int(p[3])
            score, cat = int(p[4]), int(p[5])
        except ValueError:
            continue
        if score == 0:                      # region do zignorowania
            continue
        name = CAT_MAP.get(cat)
        if name is None:                    # bicycle/motor/tricycle/others
            continue
        if w <= 1 or h <= 1:
            continue
        objs.append((name, left, top, left + w, top + h))
    return objs


def write_voc(xml_path, filename, w, h, objs):
    ann = ET.Element("annotation")
    ET.SubElement(ann, "filename").text = filename
    sz = ET.SubElement(ann, "size")
    ET.SubElement(sz, "width").text = str(w)
    ET.SubElement(sz, "height").text = str(h)
    ET.SubElement(sz, "depth").text = "3"
    for name, x1, y1, x2, y2 in objs:
        o = ET.SubElement(ann, "object")
        ET.SubElement(o, "name").text = name
        bb = ET.SubElement(o, "bndbox")
        ET.SubElement(bb, "xmin").text = str(max(0, x1))
        ET.SubElement(bb, "ymin").text = str(max(0, y1))
        ET.SubElement(bb, "xmax").text = str(min(w, x2))
        ET.SubElement(bb, "ymax").text = str(min(h, y2))
    ET.ElementTree(ann).write(xml_path)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit-person", type=int, default=1200,
                    help="ile klatek Z OSOBAMI wziac (priorytet)")
    ap.add_argument("--limit-vehicle-only", type=int, default=800,
                    help="ile klatek BEZ osob (same pojazdy) dorzucic")
    a = ap.parse_args()

    if OUT.exists():
        import shutil
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)

    # zbierz wszystkie adnotacje, podziel na "ma osobe" / "same pojazdy"
    with_person, vehicle_only = [], []
    for sd in SRC_DIRS:
        ann_dir = sd / "annotations"
        img_dir = sd / "images"
        if not ann_dir.exists():
            print("BRAK %s (jeszcze nie rozpakowane?)" % ann_dir)
            continue
        for txt in sorted(ann_dir.glob("*.txt")):
            img = img_dir / (txt.stem + ".jpg")
            if not img.exists():
                continue
            objs = parse_ann(txt)
            if not objs:
                continue
            if any(n == "person" for n, *_ in objs):
                with_person.append((txt, img, objs))
            else:
                vehicle_only.append((txt, img, objs))

    print("klatek z osoba: %d | samych-pojazdow: %d"
          % (len(with_person), len(vehicle_only)))
    chosen = with_person[:a.limit_person] + vehicle_only[:a.limit_vehicle_only]

    npers = nveh = 0
    for txt, img, objs in chosen:
        try:
            with Image.open(img) as im:
                w, h = im.size
        except Exception:
            continue
        stem = "vd_" + txt.stem                 # prefiks, by nie kolidowac
        write_voc(OUT / (stem + ".xml"), stem + ".jpg", w, h, objs)
        link = OUT / (stem + ".jpg")
        try:
            os.symlink(img.resolve(), link)     # link zamiast kopii (~GB)
        except FileExistsError:
            pass
        for n, *_ in objs:
            if n == "person":
                npers += 1
            else:
                nveh += 1

    print("zapisano %d klatek -> %s" % (len(chosen), OUT))
    print("instancje: person=%d vehicle=%d" % (npers, nveh))


if __name__ == "__main__":
    main()
