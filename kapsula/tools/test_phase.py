#!/usr/bin/env python3
"""Test detektora faz na PRAWDZIWYM nagraniu (nie na syntetyku).

Odtwarza CSV probka po probce przez FlightPhase i sprawdza, czy:
  - wykryl dokladnie tyle zrzutow, ile bylo naprawde,
  - NIE zlapal sie na odbicia po ladowaniu,
  - koncowy stan to ZIEMIA,
  - w nagraniu samego bezruchu nie wykryl niczego.

Uzycie:  python3 tools/test_phase.py
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "firmware", "lib", "util"))

from flight_phase import NAMES, FlightPhase  # noqa: E402

DATA = os.path.join(ROOT, "data")
ACC_SCALE = 1.0 / 0.9579          # zmierzony blad skali -4,2%


def replay(path, **kw):
    fp = FlightPhase(acc_scale=ACC_SCALE, **kw)
    zmiany = []
    prev = fp.state
    with open(path) as f:
        for r in csv.DictReader(f):
            s = fp.update(float(r["ax"]), float(r["ay"]), float(r["az"]),
                          float(r["gx"]), float(r["gy"]), float(r["gz"]),
                          float(r["t_host"]) * 1000.0)
            if s != prev:
                zmiany.append((float(r["t_host"]), NAMES[prev], NAMES[s]))
                prev = s
    return fp, zmiany


def main():
    ok = True

    rec = os.path.join(DATA, "imu_20260808_021424.csv")   # 3 zrzuty
    still = os.path.join(DATA, "imu_20260808_021908.csv")  # 300 s bezruchu

    print("=== NAGRANIE Z 3 ZRZUTAMI ===")
    fp, zmiany = replay(rec)
    for t, a, b in zmiany:
        print("  %6.2f s   %-12s -> %s" % (t, a, b))
    print("  wykrytych zrzutow: %d (oczekiwano 3)" % fp.drops)
    if fp.drops != 3:
        print("  BLAD: zla liczba zrzutow"); ok = False
    if fp.name != "ZIEMIA":
        print("  BLAD: stan koncowy = %s, oczekiwano ZIEMIA" % fp.name); ok = False

    print("\n=== NAGRANIE SAMEGO BEZRUCHU (300 s) ===")
    fp2, zm2 = replay(still)
    print("  wykrytych zrzutow: %d (oczekiwano 0)" % fp2.drops)
    print("  zmian stanu: %d (oczekiwano 0)" % len(zm2))
    for t, a, b in zm2[:5]:
        print("    %6.2f s   %-12s -> %s" % (t, a, b))
    if fp2.drops != 0:
        print("  BLAD: falszywy zrzut na bezruchu"); ok = False

    print("\n=== ODPORNOSC PROGU freefall_ms (odbicia trwaly ~100 ms) ===")
    for ms in (120, 150, 200, 250, 280):
        f, _ = replay(rec, freefall_ms=ms)
        flaga = "OK" if f.drops == 3 else "ZLE"
        print("  freefall_ms=%3d -> %d zrzutow   %s" % (ms, f.drops, flaga))

    print("\nWYNIK:", "PRZESZEDL" if ok else "OBLAL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
