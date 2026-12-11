#!/usr/bin/env python3
"""Przygotowanie dataset2.voc pod OV2640 / Maix Bit (QVGA) — wersja 2.

Cele (patrz optyka.md + plan):
  1) Domain-match: kazdy sample przepuszczony przez degradacje OV2640/QVGA
     (downscale ~200-260, blur, szum, kwantyzacja RGB565, jitter ekspozycji).
  2) Buckety skali dobrane pod obiektyw 6 mm, tak by sylwetki wygladaly jak z ~15 m:
       near  (final): osoba 45-90 px @224  (dominujacy)
       mid          : 25-45 px
       far/acquire  : 10-20 px + kontrast
  3) Preferuj realne klatki 15 m (nazwa "15m*") w buckecie near; 30 m glownie far/mid.
  4) Hard negatives + flip poziomy + rotacja +-180 (nadir) robi aXeleRate.

Wyjscie: dataset2_processed/, config_dataset2.json, kotwice_dataset2.txt
"""
from __future__ import annotations

import json
import random
import re
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

ROOT = Path(__file__).parent.resolve()
SRC = ROOT / "dataset2.voc"
OUT = ROOT / "dataset2_processed"
WYNIKI = ROOT / "wyniki_dataset2"

# Maix Bit / OV2640 — QVGA (wasz setup)
CAM_W, CAM_H = 320, 240
NET = 224
GRID = NET // 32
NUM_ANCHORS = 5
TRAIN_RATIO = 0.85
IGNORED = {"-", ""}
SEED = 42

# Buckety skali: (nazwa, docelowy max-side osoby @224 [min,max], udzial, krotnosc na osobe)
BUCKETS = {
    "near": {"px": (45, 90), "share": 0.55, "per_person": 4},
    "mid": {"px": (25, 45), "share": 0.30, "per_person": 2},
    "far": {"px": (10, 20), "share": 0.15, "per_person": 1},
}
NEG_PER_IMAGE = 4          # bylo 1 -> za malo negatywow (model przewraza klase)
# domain-match: przez ile px przepuscic obraz (symulacja slabej matrycy)
DEGRADE_THROUGH = (210, 224)   # LZEJ (bylo 200-260 -> zabijalo juz-rozmyte auta)

# FIX domain-gap: nie rozciagaj malych obiektow do duzych bucketow (to robilo
# rozmyte kleksy, na ktorych model uczyl sie "tekstura = pojazd").
MIN_NATIVE_PX = 18         # obiekt < 18 px w cam-space = nieuzyteczny, pomijamy
MAX_UPSCALE = 1.6          # cel moze urosnac max 1.6x wzgledem natywnego rozmiaru

# rozmiar celu @224 zalezy od KLASY: pojazd (1.8x4.5 m) jest ~9x wiekszy od
# osoby (0.5 m), wiec na tej samej wysokosci zajmuje wiecej px. Model ma sie
# uczyc "pojazd = duzy blob", a nie mylic go z osoba.
CLASS_PX = {
    "person": {"near": (45, 90), "mid": (25, 45), "far": (10, 20)},
    "vehicle": {"near": (70, 140), "mid": (40, 70), "far": (24, 40)},
}
# VisDrone ma 40+ aut i kilkanascie osob na klatce -> cap celow-do-cropowania
# per klasa, inaczej pojazdy zatopia osoby i powstanie ocean prawie
# identycznych cropow (przeuczenie na jednej scenie).
CAP_PER_FRAME = {"person": 4, "vehicle": 2}


def is_15m(stem: str) -> bool:
    return stem.lower().startswith("15m")


def find_image(xml_path: Path) -> Path | None:
    for ext in (".jpg", ".jpeg", ".png", ".JPG", ".PNG"):
        p = xml_path.with_suffix(ext)
        if p.exists():
            return p
    return None


def parse_objects(xml_path: Path):
    root = ET.parse(xml_path).getroot()
    size = root.find("size")
    iw = float(size.find("width").text)
    ih = float(size.find("height").text)
    objs = []
    for obj in root.iter("object"):
        # LOWERCASE: dane osob-nadir maja 'Person', VisDrone 'person' — bez
        # normalizacji sa to DWIE rozne klasy i model wychodzi 3-klasowy.
        name = obj.find("name").text.strip().lower()
        if name in IGNORED:
            continue
        b = obj.find("bndbox")
        box = (
            float(b.find("xmin").text),
            float(b.find("ymin").text),
            float(b.find("xmax").text),
            float(b.find("ymax").text),
        )
        if box[2] > box[0] and box[3] > box[1]:
            objs.append((name, box))
    return iw, ih, objs


def scale_boxes(objs, sx, sy):
    return [(n, (x1 * sx, y1 * sy, x2 * sx, y2 * sy)) for n, (x1, y1, x2, y2) in objs]


def clip_box(box, w, h):
    x1, y1, x2, y2 = box
    x1 = max(0.0, min(w - 1.0, x1))
    y1 = max(0.0, min(h - 1.0, y1))
    x2 = max(0.0, min(w, x2))
    y2 = max(0.0, min(h, y2))
    if x2 <= x1 or y2 <= y1:
        return None
    return (x1, y1, x2, y2)


def boxes_in_crop(objs, cx1, cy1, cx2, cy2, min_area=4.0):
    out = []
    for name, (x1, y1, x2, y2) in objs:
        ix1, iy1 = max(x1, cx1), max(y1, cy1)
        ix2, iy2 = min(x2, cx2), min(y2, cy2)
        if ix2 - ix1 < 1 or iy2 - iy1 < 1:
            continue
        nb = (ix1 - cx1, iy1 - cy1, ix2 - cx1, iy2 - cy1)
        if (nb[2] - nb[0]) * (nb[3] - nb[1]) < min_area:
            continue
        out.append((name, nb))
    return out


def rgb565_quantize(im: Image.Image) -> Image.Image:
    """Symuluj RGB565: 5 bitow R, 6 G, 5 B."""
    a = np.asarray(im, dtype=np.uint8).astype(np.uint16)
    r = (a[..., 0] >> 3) << 3
    g = (a[..., 1] >> 2) << 2
    b = (a[..., 2] >> 3) << 3
    q = np.stack([r, g, b], axis=-1).astype(np.uint8)
    return Image.fromarray(q, "RGB")


def degrade_ov2640(im: Image.Image, rng: random.Random) -> Image.Image:
    """Symulacja realnego obrazu z OV2640/QVGA: downscale->blur->szum->RGB565->jitter."""
    w, h = im.size
    # 1) downscale przez maly bufor i z powrotem (utrata detalu jak na tanim sensorze)
    through = rng.randint(*DEGRADE_THROUGH)
    small = im.resize((max(1, w * through // max(w, h)), max(1, h * through // max(w, h))),
                      Image.BILINEAR)
    im = small.resize((w, h), Image.BILINEAR)
    # 2) lekki blur — SLABSZY (bylo p=0.6, radius do 1.0 -> zabijalo auta)
    if rng.random() < 0.25:
        im = im.filter(ImageFilter.GaussianBlur(radius=rng.uniform(0.2, 0.5)))
    # 3) jitter ekspozycji / kontrastu / jasnosci
    im = ImageEnhance.Brightness(im).enhance(rng.uniform(0.8, 1.2))
    im = ImageEnhance.Contrast(im).enhance(rng.uniform(0.85, 1.2))
    im = ImageEnhance.Color(im).enhance(rng.uniform(0.8, 1.15))
    # 4) szum sensora — SLABSZY
    if rng.random() < 0.4:
        a = np.asarray(im, dtype=np.int16)
        noise = np.random.normal(0, rng.uniform(2, 6), a.shape).astype(np.int16)
        a = np.clip(a + noise, 0, 255).astype(np.uint8)
        im = Image.fromarray(a, "RGB")
    # 5) kwantyzacja RGB565 (format bufora K210)
    im = rgb565_quantize(im)
    return im


def write_voc(path: Path, filename: str, w: int, h: int, objs):
    ann = ET.Element("annotation")
    ET.SubElement(ann, "folder").text = ""
    ET.SubElement(ann, "filename").text = filename
    ET.SubElement(ann, "path").text = filename
    src = ET.SubElement(ann, "source")
    ET.SubElement(src, "database").text = "dataset2-qvga-buckets"
    size = ET.SubElement(ann, "size")
    ET.SubElement(size, "width").text = str(w)
    ET.SubElement(size, "height").text = str(h)
    ET.SubElement(size, "depth").text = "3"
    ET.SubElement(ann, "segmented").text = "0"
    for name, (x1, y1, x2, y2) in objs:
        obj = ET.SubElement(ann, "object")
        ET.SubElement(obj, "name").text = name
        ET.SubElement(obj, "pose").text = "Unspecified"
        ET.SubElement(obj, "truncated").text = "0"
        ET.SubElement(obj, "difficult").text = "0"
        bb = ET.SubElement(obj, "bndbox")
        ET.SubElement(bb, "xmin").text = str(int(round(x1)))
        ET.SubElement(bb, "ymin").text = str(int(round(y1)))
        ET.SubElement(bb, "xmax").text = str(int(round(x2)))
        ET.SubElement(bb, "ymax").text = str(int(round(y2)))
    ET.ElementTree(ann).write(path)


def save_sample(img: Image.Image, objs, dst_img: Path, dst_xml: Path, rng, degrade=True):
    sx, sy = NET / img.width, NET / img.height
    out = img.resize((NET, NET), Image.LANCZOS)
    if degrade:
        out = degrade_ov2640(out, rng)
    scaled = []
    for name, box in objs:
        b = clip_box((box[0] * sx, box[1] * sy, box[2] * sx, box[3] * sy), NET, NET)
        if b:
            scaled.append((name, b))
    out.save(dst_img, quality=90)
    write_voc(dst_xml, dst_img.name, NET, NET, scaled)
    return len(scaled)


def make_bucket_crop(cam, cam_objs, target_box, target_px_range, rng):
    """Crop na osobie tak, by po skalowaniu do 224 osoba miala max-side w target_px_range."""
    x1, y1, x2, y2 = target_box
    pside = max(x2 - x1, y2 - y1, 4.0)
    if pside < MIN_NATIVE_PX:          # za maly w cam-space -> kleks, pomijamy
        return None
    target_px = rng.uniform(*target_px_range)
    target_px = min(target_px, pside * MAX_UPSCALE)   # nie rozciagaj w blur
    # obiekt ma miec target_px @224 => crop_side = pside * 224 / target_px
    crop_side = pside * NET / target_px
    crop_side = max(24.0, min(crop_side, float(min(CAM_W, CAM_H))))
    cx = (x1 + x2) / 2 + rng.uniform(-0.15, 0.15) * pside
    cy = (y1 + y2) / 2 + rng.uniform(-0.15, 0.15) * pside
    half = crop_side / 2
    cx1, cy1, cx2, cy2 = cx - half, cy - half, cx + half, cy + half
    if cx1 < 0:
        cx2 -= cx1; cx1 = 0
    if cy1 < 0:
        cy2 -= cy1; cy1 = 0
    if cx2 > CAM_W:
        cx1 -= cx2 - CAM_W; cx2 = CAM_W
    if cy2 > CAM_H:
        cy1 -= cy2 - CAM_H; cy2 = CAM_H
    cx1, cy1 = max(0, cx1), max(0, cy1)
    cx2, cy2 = min(CAM_W, cx2), min(CAM_H, cy2)
    if cx2 - cx1 < 20 or cy2 - cy1 < 20:
        return None
    crop_objs = boxes_in_crop(cam_objs, cx1, cy1, cx2, cy2)
    if not crop_objs:
        return None
    return cam.crop((int(cx1), int(cy1), int(cx2), int(cy2))), crop_objs


def make_neg_crop(cam, cam_objs, rng):
    # mniejsze cropy (bylo 120+) -> lapie puste zaulki miedzy autami w gestym
    # VisDrone, wiec negatywow jest wiecej niz marne 287
    side = rng.randint(60, min(CAM_W, CAM_H))
    for _ in range(30):
        cx1 = rng.randint(0, CAM_W - side)
        cy1 = rng.randint(0, CAM_H - side)
        cx2, cy2 = cx1 + side, cy1 + side
        if boxes_in_crop(cam_objs, cx1, cy1, cx2, cy2, min_area=1.0):
            continue
        return cam.crop((cx1, cy1, cx2, cy2)), []
    return None


def kmeans_anchors(boxes, k, iters=300):
    rng = np.random.default_rng(0)
    centers = boxes[rng.choice(len(boxes), k, replace=False)]
    for _ in range(iters):
        inter = np.minimum(boxes[:, None, 0], centers[None, :, 0]) * \
                np.minimum(boxes[:, None, 1], centers[None, :, 1])
        union = boxes[:, 0:1] * boxes[:, 1:2] + (centers[:, 0] * centers[:, 1])[None, :] - inter
        iou = inter / np.maximum(union, 1e-6)
        assign = iou.argmax(1)
        new_c = np.array([
            boxes[assign == i].mean(0) if (assign == i).any() else centers[i]
            for i in range(k)
        ])
        if np.allclose(new_c, centers):
            break
        centers = new_c
    return centers[centers[:, 0].argsort()], float(iou.max(1).mean())


def buckets_for(stem: str, split: str, rng):
    """Zwroc liste (bucket_name, per_person) dla danej klatki.

    15 m -> preferuj near/mid; 30 m -> preferuj far/mid.
    """
    if split == "val":
        # w val trzymamy wszystkie buckety dla uczciwych metryk per-bucket
        return [("near", 2), ("mid", 1), ("far", 1)]
    near = is_15m(stem)
    plan = []
    for name, spec in BUCKETS.items():
        if name == "far":
            # far (10-20 px) w treningu tylko szkodzi (AP=0, szum labelek);
            # wysokie pulapy obsluguje faza A (bloby), nie CNN
            continue
        pp = spec["per_person"]
        if near and name == "near":
            pp += 1
        if (not near) and name == "far":
            pp += 1
        if near and name == "far":
            pp = max(0, pp - 1)
        if (not near) and name == "near":
            pp = max(1, pp - 1)
        if pp > 0:
            plan.append((name, pp))
    return plan


def px_for(name, bucket_name):
    """Docelowy zakres px celu wg klasy (fallback: jak dla osoby)."""
    d = CLASS_PX.get(name, CLASS_PX["person"])
    return d.get(bucket_name, BUCKETS[bucket_name]["px"])


def cap_targets(cam_objs, rng):
    """Ogranicz liczbe celow-do-cropowania per klasa na klatke."""
    by = {}
    for name, box in cam_objs:
        by.setdefault(name, []).append((name, box))
    out = []
    for name, lst in by.items():
        cap = CAP_PER_FRAME.get(name, 3)
        if len(lst) > cap:
            rng.shuffle(lst)
            lst = lst[:cap]
        out.extend(lst)
    return out


def scene_id(stem: str) -> str:
    """Bazowa scena: usun hash roboflow, sufiks zoom-aug i numer klatki.
    Klatki tej samej sceny NIE moga trafic po obu stronach splitu."""
    s = re.sub(r"\.rf\.[0-9a-f]+.*$", "", stem)   # roboflow hash
    s = re.sub(r"_z\d+.*$", "", s)                # zoom-aug z0..z3
    s = re.sub(r"_frame\d+.*$", "", s)            # numer klatki wideo
    s = re.sub(r"_\d+$", "", s)                   # koncowy licznik
    return s


def main():
    assert SRC.exists(), f"Brak {SRC}"
    rng = random.Random(SEED)
    np.random.seed(SEED)

    pairs = []
    for xml in sorted(SRC.rglob("*.xml")):
        img = find_image(xml)
        if img:
            pairs.append((xml, img))
    assert pairs, "Brak par xml+obraz"

    # SPLIT PER SCENA (nie per klatka!) — inaczej prawie identyczne klatki tej
    # samej sceny trafiaja i do train, i do val = wyciek, mAP zawyzony.
    scenes = {}
    for xml, img in pairs:
        scenes.setdefault(scene_id(xml.stem), []).append((xml, img))
    scene_ids = sorted(scenes)
    rng.shuffle(scene_ids)
    cut = int(len(scene_ids) * TRAIN_RATIO)
    train_pairs = [p for sid in scene_ids[:cut] for p in scenes[sid]]
    val_pairs = [p for sid in scene_ids[cut:] for p in scenes[sid]]
    splits = [("train", train_pairs), ("val", val_pairs)]
    print("scen: %d (train %d / val %d), klatek: %d/%d"
          % (len(scene_ids), cut, len(scene_ids) - cut,
             len(train_pairs), len(val_pairs)))

    if OUT.exists():
        shutil.rmtree(OUT)
    for sub in ("imgs", "anns", "imgs_validation", "anns_validation"):
        (OUT / sub).mkdir(parents=True)

    counts = {"near": 0, "mid": 0, "far": 0, "neg": 0}

    for split_name, split_pairs in splits:
        img_dir = OUT / ("imgs" if split_name == "train" else "imgs_validation")
        ann_dir = OUT / ("anns" if split_name == "train" else "anns_validation")
        idx = 0

        for xml, img_path in split_pairs:
            iw, ih, objs = parse_objects(xml)
            if not objs:
                continue
            im = Image.open(img_path).convert("RGB")
            sx, sy = CAM_W / iw, CAM_H / ih
            cam = im.resize((CAM_W, CAM_H), Image.LANCZOS)
            cam_objs = scale_boxes(objs, sx, sy)
            stem = xml.stem

            targets = cap_targets(cam_objs, rng)
            for bucket_name, per_person in buckets_for(stem, split_name, rng):
                for name, box in targets:
                    px_range = px_for(name, bucket_name)
                    for _z in range(per_person):
                        got = make_bucket_crop(cam, cam_objs, box, px_range, rng)
                        if not got:
                            continue
                        crop, crop_objs = got
                        fname = f"{stem}_{bucket_name}_{idx:04d}.jpg"
                        n = save_sample(crop, crop_objs, img_dir / fname,
                                        ann_dir / fname.replace(".jpg", ".xml"), rng)
                        if n:
                            counts[bucket_name] += 1
                            idx += 1

            if split_name == "train":
                for _n in range(NEG_PER_IMAGE):
                    got = make_neg_crop(cam, cam_objs, rng)
                    if not got:
                        continue
                    crop, crop_objs = got
                    fname = f"{stem}_neg_{idx:04d}.jpg"
                    save_sample(crop, crop_objs, img_dir / fname,
                                ann_dir / fname.replace(".jpg", ".xml"), rng)
                    counts["neg"] += 1
                    idx += 1

        print(f"[{split_name}] samples written, last idx={idx}")

    # anchors z train anns
    classes, wh = set(), []
    for xml in (OUT / "anns").glob("*.xml"):
        root = ET.parse(xml).getroot()
        for obj in root.iter("object"):
            name = obj.find("name").text.strip()
            if name in IGNORED:
                continue
            classes.add(name)
            b = obj.find("bndbox")
            w = (float(b.find("xmax").text) - float(b.find("xmin").text)) / NET * GRID
            h = (float(b.find("ymax").text) - float(b.find("ymin").text)) / NET * GRID
            if w > 0 and h > 0:
                wh.append([w, h])
    classes = sorted(classes)
    wh = np.array(wh)
    assert len(wh) > NUM_ANCHORS, "Za malo boxow do k-means"
    anchors_arr, mean_iou = kmeans_anchors(wh, NUM_ANCHORS)
    anchors = [round(float(v), 5) for v in anchors_arr.flatten()]
    print(f"classes={classes} instances={len(wh)} iou={mean_iou:.3f}")
    print(f"anchors={anchors}")
    print(f"counts={counts}")
    print(f"train imgs={len(list((OUT/'imgs').glob('*.jpg')))} val={len(list((OUT/'imgs_validation').glob('*.jpg')))}")

    WYNIKI.mkdir(parents=True, exist_ok=True)
    config = {
        "model": {
            "type": "Detector",
            "architecture": "MobileNet5_0",
            "input_size": NET,
            "anchors": anchors,
            "labels": classes,
            "coord_scale": 1.0,
            "class_scale": 1.0,
            "object_scale": 10.0,
            "no_object_scale": 0.5,
        },
        "weights": {"full": "", "backend": "imagenet"},
        "train": {
            "actual_epoch": 60,
            "train_image_folder": str((OUT / "imgs").resolve()),
            "train_annot_folder": str((OUT / "anns").resolve()),
            "train_times": 1,
            "valid_image_folder": str((OUT / "imgs_validation").resolve()),
            "valid_annot_folder": str((OUT / "anns_validation").resolve()),
            "valid_times": 1,
            "valid_metric": "mAP",
            "batch_size": 16,
            "learning_rate": 0.001,
            "saved_folder": str(WYNIKI.resolve()),
            "first_trainable_layer": "conv_pw_6",
            "augumentation": True,
            "is_only_detect": False,
        },
        "converter": {"type": ["k210"]},
    }
    (ROOT / "config_dataset2.json").write_text(json.dumps(config, indent=2, ensure_ascii=False))
    out_dim = NUM_ANCHORS * (5 + len(classes))
    (ROOT / "kotwice_dataset2.txt").write_text(
        "anchor = (" + ", ".join(str(v) for v in anchors) + ")\n"
        + "klasy = " + json.dumps(classes, ensure_ascii=False) + "\n"
        + f"wyjscia = kpu.set_outputs(task, 0, {GRID}, {GRID}, {out_dim})\n"
        + f"# sensor: QVGA {CAM_W}x{CAM_H} + obiektyw 6mm; final: VGA+windowing -> {NET}\n"
    )
    print("OK -> config_dataset2.json, kotwice_dataset2.txt, dataset2_processed/")


if __name__ == "__main__":
    main()
