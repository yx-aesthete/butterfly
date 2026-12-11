#!/usr/bin/env python3
"""
KROK 2 (Lokalny): Trening modelu K210 bezpośrednio na GPU/CPU Twojego MacBooka (M2 Max).

Co robi:
  1. Tworzy dedykowane środowisko venv (Python 3.11) przez `uv`
  2. Instaluje TensorFlow i wymagane biblioteki
  3. Klonuje i aplikuje poprawki do aXeleRate (legacy-yolov2 branch, łatka dla rotacji +-180° i optymalizatora legacy)
  4. Uruchamia lokalny trening na procesorze/GPU Twojego MacBooka
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

VENV_DIR = Path("venv_m2")
AXELERATE_DIR = Path("aXeleRate")

def run(cmd, check=True):
    print(f"[exec] {' '.join(cmd) if isinstance(cmd, list) else cmd}")
    res = subprocess.run(cmd, shell=isinstance(cmd, str), check=check)
    return res.returncode

def setup_venv():
    uv_bin = shutil.which("uv") or str(Path.home() / ".local/bin/uv")
    if not os.path.exists(uv_bin):
        sys.exit("BŁĄD: Brak narzędzia `uv`. Zainstaluj komendą: curl -LsSf https://astral.sh/uv/install.sh | sh")
    
    if not VENV_DIR.exists():
        print(f"[venv] Tworzenie środowiska {VENV_DIR} (Python 3.11)...")
        run([uv_bin, "venv", "--python", "3.11", str(VENV_DIR)])
    
    python_bin = str(VENV_DIR / "bin/python")
    
    print("[venv] Instalacja pakietów TensorFlow i zależności...")
    run([
        uv_bin, "pip", "install", "--python", python_bin,
        "tensorflow==2.15.1", "numpy<2", "imgaug==0.4.0",
        "opencv-python-headless~=4.9", "matplotlib", "scikit-learn",
        "tqdm", "pascal_voc_writer", "defusedxml", "Pillow", "requests"
    ])
    return python_bin, uv_bin

def setup_axelerate(python_bin, uv_bin):
    if not AXELERATE_DIR.exists():
        print("[aXeleRate] Klonowanie repozytorium aXeleRate (legacy-yolov2)...")
        run(["git", "clone", "-q", "-b", "legacy-yolov2", "https://github.com/AIWintermuteAI/aXeleRate.git", str(AXELERATE_DIR)])
    
    # Łatka 1: optymalizator legacy w Keras dla TF >= 2.13
    fit_py = AXELERATE_DIR / "axelerate/networks/common_utils/fit.py"
    if fit_py.exists():
        content = fit_py.read_text()
        if "optimizers.legacy" not in content:
            print("[patch] Aplikowanie łatki optymalizatora legacy w Keras...")
            content = content.replace("from tensorflow.keras.optimizers import Adam, SGD",
                                      "from tensorflow.keras.optimizers.legacy import Adam, SGD")
            fit_py.write_text(content)
            
    # Łatka 2: rotacja +-180 stopni dla ujęć z drona/rakiety
    aug_py = AXELERATE_DIR / "axelerate/networks/common_utils/augment.py"
    if aug_py.exists():
        content = aug_py.read_text()
        if "rotate=(-180, 180)" not in content:
            print("[patch] Aplikowanie łatki rotacji +-180 st. dla zdjęć z góry...")
            content = content.replace("iaa.Affine(rotate=(-10, 10))", "iaa.Affine(rotate=(-180, 180))")
            content = content.replace("iaa.Flipud(0.2)", "iaa.Flipud(0.5)")
            aug_py.write_text(content)
            
    print("[aXeleRate] Instalacja pakietu aXeleRate w środowisku...")
    run([uv_bin, "pip", "install", "--python", python_bin, "--no-deps", "-e", str(AXELERATE_DIR)])

def main():
    os.chdir(Path(__file__).parent.resolve())
    if not Path("config.json").exists():
        sys.exit("BŁĄD: Brak pliku config.json! Uruchom najpierw: python3 1_przygotuj_dataset.py")
        
    python_bin, uv_bin = setup_venv()
    setup_axelerate(python_bin, uv_bin)
    
    print("\n" + "="*60)
    print(" START LOKALNEGO TRENINGU NA MACBOOKU (M2 MAX)")
    print("="*60 + "\n")
    
    cmd = [python_bin, "-m", "axelerate.train", "-c", "config.json"]
    run(cmd)

if __name__ == "__main__":
    main()
