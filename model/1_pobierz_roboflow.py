#!/usr/bin/env python3
"""KROK 1: pobiera zbior z Roboflow i przygotowuje WSZYSTKO do treningu
pod K210 (aXeleRate legacy-yolov2).

Uzycie:
    python3 1_pobierz_roboflow.py "<URL lub workspace/projekt/wersja>" [--num_anchors N]

URL moze byc dowolny z tych:
    https://universe.roboflow.com/moj-workspace/moj-projekt/dataset/3
    https://app.roboflow.com/moj-workspace/moj-projekt/3
    moj-workspace/moj-projekt/3

Klucz API: zmienna srodowiskowa ROBOFLOW_API_KEY
           (https://app.roboflow.com/settings/api)

Co robi:
  1. pobiera zbior w formacie Pascal VOC
  2. skaluje obrazy do 224x224 i PRZELICZA ramki (bez tego sieci sie rozjada)
  3. uklada katalogi tak, jak wymaga aXeleRate
  4. liczy WLASNE kotwice k-means (w komorkach siatki 7x7!)
  5. generuje config.json do treningu i plik kotwic dla plytki
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

KLUCZ = os.environ.get("ROBOFLOW_API_KEY", "")
ROZMIAR = 224
SIATKA = ROZMIAR // 32          # 7
KATALOG = Path("dataset")


def zaloz_pakiety():
    for pakiet, importuj in (("roboflow", "roboflow"), ("pillow", "PIL"),
                             ("numpy", "numpy")):
        try:
            __import__(importuj)
        except ImportError:
            print(f"[setup] instaluje {pakiet}...")
            subprocess.run([sys.executable, "-m", "pip", "install", "-q", pakiet],
                           check=True)


def rozbierz_url(tekst):
    """Wyciaga (workspace, projekt, wersja) z dowolnego formatu."""
    t = tekst.strip().rstrip("/")
    t = re.sub(r"^https?://(universe|app)\.roboflow\.com/", "", t)
    t = t.replace("/dataset/", "/")
    czesci = [c for c in t.split("/") if c]
    if len(czesci) < 2:
        sys.exit("BLAD: podaj URL w formacie workspace/projekt/wersja")
    ws, proj = czesci[0], czesci[1]
    wersja = int(czesci[2]) if len(czesci) > 2 and czesci[2].isdigit() else 1
    return ws, proj, wersja


def pobierz(ws, proj, wersja):
    from roboflow import Roboflow
    rf = Roboflow(api_key=KLUCZ)
    p = rf.workspace(ws).project(proj)
    print(f"[roboflow] {ws}/{proj} wersja {wersja}, format voc")
    return Path(p.version(wersja).download("voc").location)


def przeskaluj(src_img, src_xml, dst_img, dst_xml):
    """Skaluje obraz do 224x224 i przelicza wspolrzedne ramek."""
    from PIL import Image
    im = Image.open(src_img).convert("RGB")
    sx, sy = ROZMIAR / im.width, ROZMIAR / im.height
    im.resize((ROZMIAR, ROZMIAR), Image.LANCZOS).save(dst_img, quality=92)
    root = ET.parse(src_xml).getroot()
    rozm = root.find("size")
    rozm.find("width").text = str(ROZMIAR)
    rozm.find("height").text = str(ROZMIAR)
    for obj in root.iter("object"):
        b = obj.find("bndbox")
        for pole, s in (("xmin", sx), ("xmax", sx), ("ymin", sy), ("ymax", sy)):
            v = int(round(float(b.find(pole).text) * s))
            b.find(pole).text = str(max(0, min(ROZMIAR, v)))
    ET.ElementTree(root).write(dst_xml)


def przeloz(zrodlo, docelowy_img, docelowy_xml):
    docelowy_img.mkdir(parents=True, exist_ok=True)
    docelowy_xml.mkdir(parents=True, exist_ok=True)
    n = 0
    for xml in sorted(zrodlo.glob("*.xml")):
        obraz = None
        for ext in (".jpg", ".jpeg", ".png"):
            k = xml.with_suffix(ext)
            if k.exists():
                obraz = k
                break
        if not obraz:
            continue
        przeskaluj(obraz, xml, docelowy_img / (xml.stem + ".jpg"),
                   docelowy_xml / xml.name)
        n += 1
    return n


def klasy_i_ramki(kat_xml):
    import numpy as np
    klasy, wh = set(), []
    for xml in kat_xml.glob("*.xml"):
        root = ET.parse(xml).getroot()
        rozm = root.find("size")
        iw = float(rozm.find("width").text)
        ih = float(rozm.find("height").text)
        for obj in root.iter("object"):
            klasy.add(obj.find("name").text.strip())
            b = obj.find("bndbox")
            w = (float(b.find("xmax").text) - float(b.find("xmin").text)) / iw
            h = (float(b.find("ymax").text) - float(b.find("ymin").text)) / ih
            if w > 0 and h > 0:
                wh.append([w * SIATKA, h * SIATKA])   # W KOMORKACH SIATKI!
    return sorted(klasy), np.array(wh)


def kmeans_iou(pudelka, k, iteracji=300):
    import numpy as np
    rng = np.random.default_rng(0)
    srodki = pudelka[rng.choice(len(pudelka), k, replace=False)]
    for _ in range(iteracji):
        prze = np.minimum(pudelka[:, None, 0], srodki[None, :, 0]) * \
               np.minimum(pudelka[:, None, 1], srodki[None, :, 1])
        iou = prze / (pudelka[:, 0:1] * pudelka[:, 1:2] +
                      (srodki[:, 0] * srodki[:, 1])[None, :] - prze)
        przypis = iou.argmax(1)
        nowe = np.array([pudelka[przypis == i].mean(0) if (przypis == i).any()
                         else srodki[i] for i in range(k)])
        if np.allclose(nowe, srodki):
            break
        srodki = nowe
    sredni_iou = iou.max(1).mean()
    return srodki[srodki[:, 0].argsort()], sredni_iou


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("url", help="URL albo workspace/projekt/wersja")
    parser.add_argument("--num_anchors", type=int, default=5,
                        help="liczba kotwic k-means (domyslnie 5)")
    args = parser.parse_args()
    liczba_kotwic = args.num_anchors
    if not KLUCZ:
        sys.exit("BLAD: brak klucza API. Ustaw zmienna srodowiskowa: "
                 "export ROBOFLOW_API_KEY=...")
    zaloz_pakiety()
    import numpy as np

    ws, proj, wersja = rozbierz_url(args.url)
    pobrane = pobierz(ws, proj, wersja)

    if KATALOG.exists():
        shutil.rmtree(KATALOG)
    n_tr = przeloz(pobrane / "train", KATALOG / "imgs", KATALOG / "anns")
    zrodlo_val = pobrane / "valid"
    if not zrodlo_val.exists():
        zrodlo_val = pobrane / "test"
    n_va = przeloz(zrodlo_val, KATALOG / "imgs_validation",
                   KATALOG / "anns_validation")
    print(f"[dane] trening {n_tr} obrazow, walidacja {n_va} obrazow "
          f"(przeskalowane do {ROZMIAR}x{ROZMIAR})")
    if n_tr < 200:
        print("  UWAGA: ponizej 200 obrazow treningowych — spodziewaj sie "
              "slabej generalizacji (cel roboczy to 1000+)")

    klasy, ramki = klasy_i_ramki(KATALOG / "anns")
    print(f"[klasy] {klasy}")
    print(f"[ramki] {len(ramki)} instancji")
    male = (np.maximum(ramki[:, 0], ramki[:, 1]) * 32 < 12).sum()
    if male:
        print(f"  UWAGA: {male} ramek ponizej 12 px — siec ich nie wykryje "
              f"(stride 32 px)")

    kotwice, iou = kmeans_iou(ramki, liczba_kotwic)
    plaskie = [round(float(v), 5) for v in kotwice.flatten()]
    print(f"[kotwice] srednie IoU {iou:.3f}  (>0.6 = dobre dopasowanie)")
    print(f"  {plaskie}")
    if max(plaskie) > SIATKA:
        print(f"  UWAGA: kotwica > {SIATKA} (rozmiar siatki) — cos nie tak")

    config = {
        "model": {
            "type": "Detector",
            "architecture": "MobileNet5_0",     # ~0.9 MB kmodel, miesci sie
            "input_size": ROZMIAR,
            "anchors": plaskie,
            "labels": klasy,
            "coord_scale": 1.0, "class_scale": 1.0,
            "object_scale": 5.0, "no_object_scale": 1.0,
        },
        "weights": {"full": "", "backend": "imagenet"},
        "train": {
            "actual_epoch": 100,
            "train_image_folder": "dataset/imgs",
            "train_annot_folder": "dataset/anns",
            "train_times": 1,
            "valid_image_folder": "dataset/imgs_validation",
            "valid_annot_folder": "dataset/anns_validation",
            "valid_times": 1,
            "valid_metric": "mAP",
            "batch_size": 16,
            "learning_rate": 1e-3,
            "saved_folder": "wyniki",
            "first_trainable_layer": "",
            "augumentation": True,              # LITEROWKA JEST CELOWA (legacy)
            "is_only_detect": False,
        },
        "converter": {"type": ["k210"]},
    }
    Path("config.json").write_text(json.dumps(config, indent=2))
    Path("kotwice.txt").write_text(
        "anchor = (" + ", ".join(str(v) for v in plaskie) + ")\n"
        "klasy = " + json.dumps(klasy, ensure_ascii=False) + "\n"
        f"wyjscia = kpu.set_outputs(task, 0, {SIATKA}, {SIATKA}, "
        f"{liczba_kotwic * (5 + len(klasy))})\n")
    print("\n[gotowe] config.json + kotwice.txt")
    print("Nastepny krok:  zip -r dataset.zip dataset config.json")
    print("                -> wrzuc na Dysk Google -> otworz trening_colab.ipynb")


if __name__ == "__main__":
    main()
