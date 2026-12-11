#!/usr/bin/env python3
"""Konwersja najlepszego .tflite (dataset2) do model_dataset2.kmodel dla K210.

Uzywa Dockera (linux/amd64) + oficjalnego ncc v0.2.0-beta4.
Kalibracja na zdegradowanych (RGB565) cropach walidacyjnych — ten sam rozklad co inference.
"""
import glob
import os
import shutil
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).parent.resolve()
ROZMIAR = 224
NCC_URL = "https://github.com/kendryte/nncase/releases/download/v0.2.0-beta4/ncc_linux_x86_64.tar.xz"
NCC_DIR = ROOT / "tools" / "ncc"
CALIB_DIR = ROOT / "tools" / "calib_raw_dataset2"
KMODEL_OUT = ROOT / "model_dataset2.kmodel"


def pobierz_ncc():
    ncc_bin = NCC_DIR / "ncc"
    if ncc_bin.exists():
        return ncc_bin
    print("[ncc] Pobieranie kompilatora K210 (nncase v0.2.0)...")
    NCC_DIR.mkdir(parents=True, exist_ok=True)
    tar_path = ROOT / "tools" / "ncc.tar.xz"
    subprocess.run(["curl", "-sL", NCC_URL, "-o", str(tar_path)], check=True)
    subprocess.run(["tar", "-xJf", str(tar_path), "-C", str(NCC_DIR)], check=True)
    tar_path.unlink(missing_ok=True)
    os.chmod(ncc_bin, 0o775)
    return ncc_bin


def przygotuj_dane_kalibracji(num_samples=120):
    if CALIB_DIR.exists():
        shutil.rmtree(CALIB_DIR)
    CALIB_DIR.mkdir(parents=True, exist_ok=True)
    imgs = sorted((ROOT / "dataset2_processed" / "imgs_validation").glob("*.jpg"))
    if not imgs:
        imgs = sorted((ROOT / "dataset2_processed" / "imgs").glob("*.jpg"))
    assert imgs, "Brak obrazow kalibracyjnych — najpierw 1_przygotuj_dataset2.py"
    step = max(1, len(imgs) // num_samples)
    picked = imgs[::step][:num_samples]
    print(f"[kalibracja] {len(picked)} probek -> {CALIB_DIR}")
    for idx, img_path in enumerate(picked):
        im = cv2.imread(str(img_path))
        im = cv2.cvtColor(im, cv2.COLOR_BGR2RGB)
        im = cv2.resize(im, (ROZMIAR, ROZMIAR))
        # normalizacja MobileNet aXeleRate: (x/255 - 0.5) * 2
        data = (im.astype(np.float32) / 255.0 - 0.5) * 2.0
        data = np.expand_dims(data, 0)
        data = np.transpose(data, [0, 3, 1, 2])  # NHWC -> NCHW dla ncc
        data.tofile(CALIB_DIR / f"sample_{idx:03d}.bin")


def konwertuj_docker(tflite_path: Path):
    print("[docker] ncc compile w kontenerze linux/amd64...")
    cmd = [
        "docker", "run", "--rm", "--platform", "linux/amd64",
        "-v", f"{ROOT}:/work",
        "ubuntu:20.04",
        "/work/tools/ncc/ncc", "compile",
        f"/work/{tflite_path.relative_to(ROOT)}",
        f"/work/{KMODEL_OUT.relative_to(ROOT)}",
        "-i", "tflite",
        "--weights-quantize-threshold", "1000",
        "--dataset-format", "raw",
        "--dataset", f"/work/{CALIB_DIR.relative_to(ROOT)}",
    ]
    print("[exec]", " ".join(cmd))
    res = subprocess.run(cmd)
    if res.returncode != 0:
        sys.exit("BLAD: ncc nie powiodl sie")


def main():
    if len(sys.argv) > 1:
        tflite = Path(sys.argv[1]).resolve()
    else:
        found = sorted(glob.glob(str(ROOT / "wyniki_dataset2" / "**" / "*.tflite"),
                                 recursive=True), key=os.path.getmtime)
        if not found:
            sys.exit("BLAD: brak .tflite w wyniki_dataset2/ — najpierw trening")
        tflite = Path(found[-1]).resolve()
    print(f"[model] tflite: {tflite}")

    pobierz_ncc()
    przygotuj_dane_kalibracji()
    konwertuj_docker(tflite)

    if KMODEL_OUT.exists():
        size_mb = KMODEL_OUT.stat().st_size / 1e6
        print(f"\n[SUKCES] {KMODEL_OUT.name} ({size_mb:.2f} MB)")
        print("Wgraj na SD razem z model_dataset2_preview.py")
        print("Pamietaj o ANCHOR/wyjsciach z kotwice_dataset2.txt w skrypcie!")
    else:
        sys.exit("BLAD: nie powstal model_dataset2.kmodel")


if __name__ == "__main__":
    main()
