#!/usr/bin/env python3
"""
KROK 3 (Lokalny): Konwersja wygenerowanego modelu .tflite do .kmodel dla K210 (Maix Bit).

Używa kontenera Docker (linux/amd64) i oficjalnego kompilatora ncc v0.2.0.
"""
import glob
import os
import shutil
import subprocess
import sys
from pathlib import Path
import cv2
import numpy as np

ROZMIAR = 224
NCC_URL = "https://github.com/kendryte/nncase/releases/download/v0.2.0-beta4/ncc_linux_x86_64.tar.xz"
NCC_DIR = Path("tools/ncc")
CALIB_DIR = Path("tools/calib_raw")

def pobierz_ncc():
    ncc_bin = NCC_DIR / "ncc"
    if ncc_bin.exists():
        return ncc_bin
    
    print("[ncc] Pobieranie oficjalnego kompilatora K210 (nncase v0.2.0)...")
    NCC_DIR.mkdir(parents=True, exist_ok=True)
    tar_path = Path("tools/ncc.tar.xz")
    
    subprocess.run(["curl", "-sL", NCC_URL, "-o", str(tar_path)], check=True)
    subprocess.run(["tar", "-xJf", str(tar_path), "-C", str(NCC_DIR)], check=True)
    if tar_path.exists(): tar_path.unlink()
    
    if ncc_bin.exists():
        os.chmod(ncc_bin, 0o775)
    return ncc_bin

def przygotuj_dane_kalibracji(num_samples=100):
    if CALIB_DIR.exists():
        shutil.rmtree(CALIB_DIR)
    CALIB_DIR.mkdir(parents=True, exist_ok=True)
    
    imgs = sorted(list(Path("dataset_processed/imgs_validation").glob("*.jpg")))
    if not imgs:
        imgs = sorted(list(Path("dataset_processed/imgs").glob("*.jpg")))
        
    print(f"[kalibracja] Przygotowanie {min(len(imgs), num_samples)} sampelkow kalibracyjnych...")
    for idx, img_path in enumerate(imgs[:num_samples]):
        im = cv2.imread(str(img_path))
        im = cv2.cvtColor(im, cv2.COLOR_BGR2RGB)
        im = cv2.resize(im, (ROZMIAR, ROZMIAR))
        
        # Normalizacja MobileNet: (x/255.0 - 0.5) * 2.0
        data = (im.astype(np.float32) / 255.0 - 0.5) * 2.0
        data = np.expand_dims(data, 0)
        data = np.transpose(data, [0, 3, 1, 2]) # NHWC -> NCHW dla ncc
        
        bin_name = f"sample_{idx:03d}.bin"
        with open(CALIB_DIR / bin_name, "wb") as f:
            data.tofile(f)

def konwertuj_docker(tflite_path, kmodel_path):
    abs_model = Path(tflite_path).resolve()
    abs_kmodel = Path(kmodel_path).resolve()
    abs_ncc = NCC_DIR.resolve()
    abs_calib = CALIB_DIR.resolve()
    work_dir = Path(".").resolve()
    
    print("[docker] Uruchamianie kompilatora ncc w kontenerze Docker (linux/amd64)...")
    cmd = [
        "docker", "run", "--rm", "--platform", "linux/amd64",
        "-v", f"{work_dir}:/work",
        "ubuntu:20.04",
        "/work/tools/ncc/ncc", "compile",
        f"/work/{abs_model.relative_to(work_dir)}",
        f"/work/{abs_kmodel.relative_to(work_dir)}",
        "-i", "tflite",
        "--weights-quantize-threshold", "1000",
        "--dataset-format", "raw",
        "--dataset", f"/work/{abs_calib.relative_to(work_dir)}"
    ]
    
    print(f"[exec] {' '.join(cmd)}")
    res = subprocess.run(cmd)
    if res.returncode != 0:
        sys.exit("BŁĄD: Konwersja ncc nie powiodła się!")

def main():
    # Szukaj najnowszego .tflite w wynikach
    szukaj = sorted(glob.glob("wyniki/**/*.tflite", recursive=True), key=os.path.getmtime)
    if not szukaj:
        sys.exit("BŁĄD: Nie znaleziono pliku .tflite w katalogu wyniki/. Uruchom najpierw trening!")
        
    tflite_model = szukaj[-1]
    kmodel_out = "model.kmodel"
    print(f"[model] Znaleziono model tflite: {tflite_model}")
    
    pobierz_ncc()
    przygotuj_dane_kalibracji()
    konwertuj_docker(tflite_model, kmodel_out)
    
    if Path(kmodel_out).exists():
        size_mb = Path(kmodel_out).stat().st_size / 1e6
        print(f"\n[SUKCES] Utworzono {kmodel_out} ({size_mb:.2f} MB)")
        print("[skrypt] Generowanie skryptu model_lot.py dla MaixPy...")
        subprocess.run(["python3", "2_wgraj_model.py", kmodel_out])
    else:
        sys.exit("BŁĄD: Nie utworzono pliku model.kmodel")

if __name__ == "__main__":
    main()
