#!/usr/bin/env python3
"""Ewaluacja best .h5: per-bucket mAP (near/mid/far) + overlaye sim-to-real (RGB565).

Uzycie: venv_dataset2/bin/python sprawdz_detekcje_dataset2.py [sciezka_do_h5]
Wyjscie: wyniki_dataset2/preview/ + wyniki_dataset2/eval_buckets.json
"""
import glob
import importlib.util
import json
import random
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).parent.resolve()
OUT = ROOT / "wyniki_dataset2" / "preview"
CFG = ROOT / "config_dataset2.json"
VAL_IMGS = ROOT / "dataset2_processed" / "imgs_validation"
VAL_ANNS = ROOT / "dataset2_processed" / "anns_validation"
IOU_T = 0.3
SCORE_T = 0.1
BUCKETS = ("near", "mid", "far")
OVERLAYS_PER_BUCKET = 8

# import prep module (nazwa zaczyna sie cyfra)
_spec = importlib.util.spec_from_file_location("prep2", ROOT / "1_przygotuj_dataset2.py")
prep2 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(prep2)


def predict_img(yolo, bgr, threshold):
    """bgr (dowolny rozmiar) -> boxes w pikselach oryginalu, probs."""
    h, w = bgr.shape[:2]
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    net = cv2.resize(rgb, (224, 224)).astype(np.float32)
    net = (net / 255.0 - 0.5) * 2.0  # normalizacja MobileNet aXeleRate
    _, boxes, probs = yolo.predict(net[None, ...], h, w, threshold=threshold)
    return boxes, probs


def load_gt(xml_path: Path):
    boxes = []
    root = ET.parse(xml_path).getroot()
    for obj in root.iter("object"):
        b = obj.find("bndbox")
        boxes.append([float(b.find("xmin").text), float(b.find("ymin").text),
                      float(b.find("xmax").text), float(b.find("ymax").text)])
    return np.array(boxes) if boxes else np.zeros((0, 4))


def iou_matrix(a, b):
    if len(a) == 0 or len(b) == 0:
        return np.zeros((len(a), len(b)))
    iw = np.minimum(a[:, None, 2], b[None, :, 2]) - np.maximum(a[:, None, 0], b[None, :, 0])
    ih = np.minimum(a[:, None, 3], b[None, :, 3]) - np.maximum(a[:, None, 1], b[None, :, 1])
    iw, ih = np.maximum(iw, 0), np.maximum(ih, 0)
    inter = iw * ih
    ua = ((a[:, 2] - a[:, 0]) * (a[:, 3] - a[:, 1]))[:, None] + \
         ((b[:, 2] - b[:, 0]) * (b[:, 3] - b[:, 1]))[None, :] - inter
    return inter / np.maximum(ua, 1e-9)


def compute_ap(tp, fp, num_gt):
    if num_gt == 0:
        return 0.0
    fp, tp = np.cumsum(fp), np.cumsum(tp)
    recall = tp / num_gt
    precision = tp / np.maximum(tp + fp, np.finfo(np.float64).eps)
    mrec = np.concatenate(([0.0], recall, [1.0]))
    mpre = np.concatenate(([0.0], precision, [0.0]))
    for i in range(mpre.size - 1, 0, -1):
        mpre[i - 1] = max(mpre[i - 1], mpre[i])
    idx = np.where(mrec[1:] != mrec[:-1])[0]
    return float(np.sum((mrec[idx + 1] - mrec[idx]) * mpre[idx + 1]))


def draw(img, boxes, probs, gt, out_path):
    vis = img.copy()
    for g in gt:
        cv2.rectangle(vis, (int(g[0]), int(g[1])), (int(g[2]), int(g[3])), (255, 160, 0), 1)
    for i, box in enumerate(boxes if len(boxes) else []):
        x1, y1, x2, y2 = [int(v) for v in box[:4]]
        conf = float(np.max(probs[i])) if probs is not None and len(probs) else 0.0
        cv2.rectangle(vis, (x1, y1), (x2, y2), (0, 255, 0), 2)
        cv2.putText(vis, f"{conf:.2f}", (x1, max(12, y1 - 4)),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 0), 1)
    cv2.imwrite(str(out_path), vis)


def main():
    if len(sys.argv) > 1:
        weights = sys.argv[1]
    else:
        h5s = sorted(glob.glob(str(ROOT / "wyniki_dataset2" / "**" / "YOLO_best_*.h5"),
                               recursive=True), key=lambda p: Path(p).stat().st_mtime)
        if not h5s:
            sys.exit("Brak YOLO_best_*.h5 — najpierw trening")
        weights = h5s[-1]
    print("weights:", weights)

    cfg = json.loads(CFG.read_text())
    from axelerate.networks.yolo.frontend import create_yolo
    inp = cfg["model"]["input_size"]
    if isinstance(inp, int):
        inp = [inp, inp]
    yolo = create_yolo(cfg["model"]["architecture"], cfg["model"]["labels"],
                       inp, cfg["model"]["anchors"], weights="imagenet")
    yolo.load_weights(weights)
    OUT.mkdir(parents=True, exist_ok=True)

    # ── per-bucket mAP na calym val ──
    stats = {b: {"tp": [], "fp": [], "gt": 0, "imgs": 0, "hit_imgs": 0} for b in BUCKETS}
    overlay_quota = {b: OVERLAYS_PER_BUCKET for b in BUCKETS}

    for p in sorted(VAL_IMGS.glob("*.jpg")):
        bucket = next((b for b in BUCKETS if f"_{b}_" in p.name), None)
        if bucket is None:
            continue
        gt = load_gt(VAL_ANNS / p.name.replace(".jpg", ".xml"))
        img = cv2.imread(str(p))
        boxes, probs = predict_img(yolo, img, SCORE_T)
        det = np.array([b[:4] for b in (boxes if len(boxes) else [])], dtype=float)

        s = stats[bucket]
        s["gt"] += len(gt)
        s["imgs"] += 1
        matched = set()
        n_tp = 0
        for d in det:
            ious = iou_matrix(d[None, :], gt)
            j = int(ious.argmax(1)[0]) if len(gt) else -1
            if j >= 0 and ious[0, j] >= IOU_T and j not in matched:
                s["tp"].append(1); s["fp"].append(0)
                matched.add(j)
                n_tp += 1
            else:
                s["tp"].append(0); s["fp"].append(1)
        if n_tp:
            s["hit_imgs"] += 1
        if overlay_quota[bucket] > 0:
            draw(img, boxes, probs, gt, OUT / f"bucket_{p.name}")
            overlay_quota[bucket] -= 1

    report = {}
    for b in BUCKETS:
        s = stats[b]
        ap = compute_ap(np.array(s["tp"]), np.array(s["fp"]), s["gt"])
        recall_imgs = s["hit_imgs"] / max(s["imgs"], 1)
        report[b] = {"AP": round(ap, 4), "gt_boxes": s["gt"], "images": s["imgs"],
                     "images_with_hit": s["hit_imgs"], "image_recall": round(recall_imgs, 3)}
        print(f"[{b:5s}] AP={ap:.4f}  gt={s['gt']}  imgs={s['imgs']}  img-recall={recall_imgs:.2f}")
    report["global_AP"] = round(float(np.mean([report[b]["AP"] for b in BUCKETS])), 4)
    print(f"[global] mAP(buckets avg)={report['global_AP']:.4f}")

    # ── sim-to-real: ta sama klatka czysta vs. zdegradowana (RGB565) ──
    rng = random.Random(7)
    src_frames = sorted((ROOT / "dataset2.voc").rglob("*.jpg"))
    rng.shuffle(src_frames)
    s2r = {"clean_dets": 0, "degraded_dets": 0, "frames": 0}
    for src in src_frames[:6]:
        im = cv2.imread(str(src))
        if im is None:
            continue
        cam = cv2.resize(im, (prep2.CAM_W, prep2.CAM_H), interpolation=cv2.INTER_AREA)
        net_clean = cv2.resize(cam, (prep2.NET, prep2.NET), interpolation=cv2.INTER_AREA)
        from PIL import Image
        pil = Image.fromarray(cv2.cvtColor(net_clean, cv2.COLOR_BGR2RGB))
        net_deg = cv2.cvtColor(np.asarray(prep2.degrade_ov2640(pil, rng)), cv2.COLOR_RGB2BGR)

        for tag, frame in (("clean", net_clean), ("rgb565", net_deg)):
            boxes, probs = predict_img(yolo, frame, SCORE_T)
            n = len(boxes)
            s2r["clean_dets" if tag == "clean" else "degraded_dets"] += n
            draw(frame, boxes, probs, [], OUT / f"s2r_{tag}_{src.stem[:40]}.jpg")
        s2r["frames"] += 1
    report["sim_to_real"] = s2r
    print(f"[s2r] frames={s2r['frames']} dets clean={s2r['clean_dets']} rgb565={s2r['degraded_dets']}")

    (ROOT / "wyniki_dataset2" / "eval_buckets.json").write_text(json.dumps(report, indent=2))
    print(f"OK -> {OUT} + eval_buckets.json")

    # gate z planu
    gate = report["near"]["AP"] >= 0.35 and report["global_AP"] >= 0.2
    print(f"GATE (near>=0.35 i global>=0.2): {'PASS' if gate else 'FAIL'}")
    return 0 if gate else 2


if __name__ == "__main__":
    sys.exit(main())
