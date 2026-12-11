#!/usr/bin/env python3
"""
KROK 1 (Lokalny): Przygotowanie i POŁĄCZENIE dwóch zbiorów danych:
  - Dataset 1: dataset/train (pojazdy wojskowe: TANK, BTR, KAMAZ, itd.)
  - Dataset 2: dataset2.voc (postacie/ludzie z góry: Person)

Co robi:
  1. Wykrywa pary obraz + XML z obu katalogów (dataset/train oraz dataset2.voc)
  2. Filtruje błędne Etykiety (np. '-')
  3. Skaluje wszystkie obrazy do 224x224 i PRZELICZA ramki ograniczaące (bounding boxes)
  4. Dzieli połączony zbiór na treningowy (85%) i walidacyjny (15%)
  5. Oblicza wspólną listę klas i optymalne kotwice k-means dla połączonych obiektów
  6. Generuje config.json oraz kotwice.txt dla K210
"""
import json
import os
import random
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROZMIAR = 224
SIATKA = ROZMIAR // 32          # 7x7 siatka dla K210 YOLOv2
KATALOGI_IN = [Path("dataset/train"), Path("dataset2.voc")]
KATALOG_OUT = Path("dataset_processed")
NUM_ANCHORS = 5
IGNORED_CLASSES = {"-", ""}

def przeskaluj(src_img, src_xml, dst_img, dst_xml, augment=False):
    """Skaluje obraz do 224x224 i przelicza wspolrzedne ramek, pomijajac nieprawidlowe etykiety.
    Opcjonalnie aplikuje augmentację symulującą kamerę OV2640 na dalekim dystansie."""
    from PIL import Image
    im = Image.open(src_img).convert("RGB")
    sx, sy = ROZMIAR / im.width, ROZMIAR / im.height
    im = im.resize((ROZMIAR, ROZMIAR), Image.LANCZOS)
    
    if augment:
        import random
        from PIL import ImageFilter
        low_res = random.randint(24, 64)
        im = im.resize((low_res, low_res), Image.BILINEAR)
        im = im.resize((ROZMIAR, ROZMIAR), Image.NEAREST)
        if random.random() < 0.5:
            im = im.filter(ImageFilter.GaussianBlur(radius=random.uniform(0.5, 1.2)))
            
    im.save(dst_img, quality=92)
    
    tree = ET.parse(src_xml)
    root = tree.getroot()
    rozm = root.find("size")
    if rozm is not None:
        if rozm.find("width") is not None: rozm.find("width").text = str(ROZMIAR)
        if rozm.find("height") is not None: rozm.find("height").text = str(ROZMIAR)
    
    do_usuniecia = []
    for obj in root.findall("object"):
        name_node = obj.find("name")
        if name_node is None or name_node.text.strip() in IGNORED_CLASSES:
            do_usuniecia.append(obj)
            continue
            
        b = obj.find("bndbox")
        if b is not None:
            for pole, s in (("xmin", sx), ("xmax", sx), ("ymin", sy), ("ymax", sy)):
                node = b.find(pole)
                if node is not None:
                    v = int(round(float(node.text) * s))
                    node.text = str(max(0, min(ROZMIAR, v)))
                    
    for obj in do_usuniecia:
        root.remove(obj)
        
    tree.write(dst_xml)

def klasy_i_ramki(kat_xml):
    import numpy as np
    klasy, wh = set(), []
    for xml in kat_xml.glob("*.xml"):
        root = ET.parse(xml).getroot()
        rozm = root.find("size")
        iw = float(rozm.find("width").text) if rozm is not None and rozm.find("width") is not None else float(ROZMIAR)
        ih = float(rozm.find("height").text) if rozm is not None and rozm.find("height") is not None else float(ROZMIAR)
        for obj in root.iter("object"):
            name = obj.find("name").text.strip()
            if name in IGNORED_CLASSES:
                continue
            klasy.add(name)
            b = obj.find("bndbox")
            if b is not None:
                w = (float(b.find("xmax").text) - float(b.find("xmin").text)) / iw
                h = (float(b.find("ymax").text) - float(b.find("ymin").text)) / ih
                if w > 0 and h > 0:
                    wh.append([w * SIATKA, h * SIATKA])   # W KOMORKACH SIATKI 7x7!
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
    wyszukane_pary = []
    
    for folder in KATALOGI_IN:
        if not folder.exists():
            print(f"[warning] Katalog {folder} nie istnieje, pomijanie...")
            continue
            
        xml_files = sorted(list(folder.rglob("*.xml")))
        folder_pary = []
        for xml in xml_files:
            obraz = None
            for ext in (".jpg", ".jpeg", ".png", ".JPG", ".PNG"):
                img_candidate = xml.with_suffix(ext)
                if img_candidate.exists():
                    obraz = img_candidate
                    break
            if obraz:
                folder_pary.append((xml, obraz))
        print(f"[dataset] Z katalogu {folder} pobrano {len(folder_pary)} par obraz + XML")
        wyszukane_pary.extend(folder_pary)
        
    print(f"\n[ŁĄCZENIE] Łącznie pobrano {len(wyszukane_pary)} obrazów ze wszystkich zbiór danych!")
    if not wyszukane_pary:
        sys.exit("BŁĄD: Brak pasujących plików obrazków i XML!")
        
    random.seed(42)
    random.shuffle(wyszukane_pary)
    split_idx = int(len(wyszukane_pary) * 0.85)
    train_pairs = wyszukane_pary[:split_idx]
    val_pairs = wyszukane_pary[split_idx:]
    
    if KATALOG_OUT.exists():
        shutil.rmtree(KATALOG_OUT)
        
    for sub in ("imgs", "anns", "imgs_validation", "anns_validation"):
        (KATALOG_OUT / sub).mkdir(parents=True, exist_ok=True)
        
    print("[skalowanie] Procesowanie połączonych obrazów do 224x224 oraz przeliczanie ramek XML...")
    for idx, (xml, img) in enumerate(train_pairs):
        stem_name = f"ds_{idx:04d}_{xml.stem}"
        przeskaluj(img, xml, KATALOG_OUT / "imgs" / (stem_name + ".jpg"), KATALOG_OUT / "anns" / (stem_name + ".xml"), augment=False)
        stem_name_aug = f"ds_aug_{idx:04d}_{xml.stem}"
        przeskaluj(img, xml, KATALOG_OUT / "imgs" / (stem_name_aug + ".jpg"), KATALOG_OUT / "anns" / (stem_name_aug + ".xml"), augment=True)
    for idx, (xml, img) in enumerate(val_pairs):
        stem_name = f"ds_val_{idx:04d}_{xml.stem}"
        przeskaluj(img, xml, KATALOG_OUT / "imgs_validation" / (stem_name + ".jpg"), KATALOG_OUT / "anns_validation" / (stem_name + ".xml"), augment=False)
        
    print(f"[dane] Połączony zbiór | Trening: {len(train_pairs)} obrazów | Walidacja: {len(val_pairs)} obrazów")
    
    klasy, ramki = klasy_i_ramki(KATALOG_OUT / "anns")
    print(f"[klasy] Połączone i przefiltrowane klasy ({len(klasy)}): {klasy}")
    print(f"[ramki] Łączna liczba instancji obiektów: {len(ramki)}")
    
    import numpy as np
    kotwice, iou = kmeans_iou(ramki, NUM_ANCHORS)
    plaskie = [round(float(v), 5) for v in kotwice.flatten()]
    print(f"[kotwice] Średnie IoU kotwic: {iou:.3f}")
    print(f"[kotwice] Nowe kotwice k-means (komórki siatki 7x7): {plaskie}")
    
    abs_out = KATALOG_OUT.resolve()
    config = {
        "model": {
            "type": "Detector",
            "architecture": "MobileNet5_0",     # K210 friendly backbone (~0.9 MB)
            "input_size": ROZMIAR,
            "anchors": plaskie,
            "labels": klasy,
            "coord_scale": 1.0, "class_scale": 1.0,
            "object_scale": 5.0, "no_object_scale": 1.0,
        },
        "weights": {"full": "", "backend": "imagenet"},
        "train": {
            "actual_epoch": 50,                 # 50 epok dla szybkiego lokalnego treningu
            "train_image_folder": str(abs_out / "imgs"),
            "train_annot_folder": str(abs_out / "anns"),
            "train_times": 1,
            "valid_image_folder": str(abs_out / "imgs_validation"),
            "valid_annot_folder": str(abs_out / "anns_validation"),
            "valid_times": 1,
            "valid_metric": "mAP",
            "batch_size": 16,
            "learning_rate": 1e-3,
            "saved_folder": str(Path("wyniki").resolve()),
            "first_trainable_layer": "",
            "augumentation": True,              # legacy aXeleRate augmentation
            "is_only_detect": False,
        },
        "converter": {"type": ["k210"]},
    }
    
    Path("config.json").write_text(json.dumps(config, indent=2, ensure_ascii=False))
    wyj = NUM_ANCHORS * (5 + len(klasy))
    Path("kotwice.txt").write_text(
        "anchor = (" + ", ".join(str(v) for v in plaskie) + ")\n"
        "klasy = " + json.dumps(klasy, ensure_ascii=False) + "\n"
        f"wyjscia = kpu.set_outputs(task, 0, {SIATKA}, {SIATKA}, {wyj})\n"
    )
    print("\n[SUKCES] Pomyślnie połączono obydwa zbiory danych i zaktualizowano config.json oraz kotwice.txt!")

if __name__ == "__main__":
    main()
