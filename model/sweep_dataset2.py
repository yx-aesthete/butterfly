#!/usr/bin/env python3
"""Sweep object_scale/no_object_scale x LR (krotkie biegi), potem pelny trening zwyciezcy.

Uruchamiaj przez venv_dataset2/bin/python. Wyniki: wyniki_dataset2/sweep_results.json
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).parent.resolve()
BASE_CONFIG = ROOT / "config_dataset2.json"
WYNIKI = ROOT / "wyniki_dataset2"
PY = sys.executable

SWEEP_EPOCHS = 10
FINAL_EPOCHS = 60
COMBOS = [
    {"object_scale": 5.0, "no_object_scale": 1.0, "learning_rate": 1e-3},
    {"object_scale": 10.0, "no_object_scale": 0.5, "learning_rate": 1e-3},
    {"object_scale": 5.0, "no_object_scale": 1.0, "learning_rate": 5e-4},
    {"object_scale": 10.0, "no_object_scale": 0.5, "learning_rate": 5e-4},
]

MAP_RE = re.compile(r"^mAP: ([0-9.]+)")


def run_training(cfg: dict, tag: str, log_path: Path) -> float:
    cfg_path = ROOT / f"config_sweep_{tag}.json"
    cfg_path.write_text(json.dumps(cfg, indent=2))
    best = 0.0
    with open(log_path, "w") as log:
        proc = subprocess.Popen(
            [PY, "-m", "axelerate.train", "-c", str(cfg_path)],
            cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        )
        for line in proc.stdout:
            log.write(line)
            log.flush()
            m = MAP_RE.match(line.strip())
            if m:
                best = max(best, float(m.group(1)))
        proc.wait()
    if proc.returncode != 0:
        print(f"[{tag}] FAILED rc={proc.returncode}, patrz {log_path}")
    return best


def main():
    base = json.loads(BASE_CONFIG.read_text())
    WYNIKI.mkdir(exist_ok=True)
    results = []

    for i, combo in enumerate(COMBOS):
        tag = f"s{i}_os{combo['object_scale']:g}_lr{combo['learning_rate']:g}"
        cfg = json.loads(json.dumps(base))
        cfg["model"]["object_scale"] = combo["object_scale"]
        cfg["model"]["no_object_scale"] = combo["no_object_scale"]
        cfg["train"]["learning_rate"] = combo["learning_rate"]
        cfg["train"]["actual_epoch"] = SWEEP_EPOCHS
        # sweep nie konwertuje do k210 (oszczedzamy czas) - konwersja po finale
        cfg["converter"]["type"] = []
        t0 = time.time()
        print(f"=== SWEEP {tag} ===", flush=True)
        best = run_training(cfg, tag, WYNIKI / f"sweep_{tag}.log")
        dt = time.time() - t0
        print(f"[{tag}] best mAP={best:.4f} ({dt/60:.1f} min)", flush=True)
        results.append({"tag": tag, **combo, "best_map": best, "minutes": round(dt / 60, 1)})
        (WYNIKI / "sweep_results.json").write_text(json.dumps(results, indent=2))

    winner = max(results, key=lambda r: r["best_map"])
    print(f"=== WINNER: {winner['tag']} mAP={winner['best_map']:.4f} ===", flush=True)

    final = json.loads(json.dumps(base))
    final["model"]["object_scale"] = winner["object_scale"]
    final["model"]["no_object_scale"] = winner["no_object_scale"]
    final["train"]["learning_rate"] = winner["learning_rate"]
    final["train"]["actual_epoch"] = FINAL_EPOCHS
    BASE_CONFIG.write_text(json.dumps(final, indent=2))
    print("=== FINAL TRAINING (60 epok, early-stop mAP) ===", flush=True)
    best = run_training(final, "final", WYNIKI / "train_final.log")
    results.append({"tag": "final", "best_map": best})
    (WYNIKI / "sweep_results.json").write_text(json.dumps(results, indent=2))
    print(f"=== FINAL best mAP={best:.4f} ===", flush=True)


if __name__ == "__main__":
    main()
