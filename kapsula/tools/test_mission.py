#!/usr/bin/env python3
"""Test sekwencji misji na PRAWDZIWYM nagraniu IMU.

Odtwarza nagrany lot przez detektor faz + mikser lotek i sprawdza, ze:
  - po starcie lotki sa POZIOMO,
  - w chwili zrzutu przechodza na PIONOWO natychmiast (w tej samej probce),
  - po ladowaniu wracaja do pozycji lotu (a w firmware ida na luz),
  - tlumienie wirowania dziala w dobra strone (przeciwnie do obrotu),
  - przy szybkim obrocie naprowadzanie jest wstrzymane.

Uzycie:  python3 tools/test_mission.py
"""
import csv
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "firmware", "lib", "util"))
sys.path.insert(0, os.path.join(ROOT, "firmware"))

from fins import CARRIED, DESCENT, GROUND, FinMixer  # noqa: E402
from flight_phase import NAMES, FlightPhase  # noqa: E402

import mission as M  # noqa: E402

REC = os.path.join(ROOT, "data", "imu_20260808_021424.csv")


def make():
    det = FlightPhase(M.PH_FREEFALL_G, M.PH_FREEFALL_MS, M.PH_IMPACT_G,
                      M.PH_STILL_GYRO_DPS, M.PH_STILL_DEV_G, M.PH_LANDED_MS,
                      M.PH_MOVING_MS, 0.10, M.PH_ACC_SCALE)
    mix = FinMixer(M.FIN_FLIGHT_DEG, M.FIN_DESCENT_DEG, M.FIN_TRIM_DEG,
                   M.FIN_MAX_DEFLECT_DEG, M.GUIDE_KP, M.GUIDE_MAX_DEG,
                   M.GUIDE_DEADZONE_PX, M.YAW_DAMP_KD, M.YAW_DAMP_MAX_DEG,
                   M.YAW_BLIND_DPS, M.GUIDE_ENABLED, M.YAW_DAMP_ENABLED)
    return det, mix


def main():
    ok = True
    det, mix = make()

    print("=== 1. STAN PO WLACZENIU ZASILANIA ===")
    a0, _ = mix.compute(GROUND)
    print("   lotki: %s   (oczekiwano wszystkie %d = POZIOMO)"
          % (a0, M.FIN_FLIGHT_DEG))
    if any(abs(x - M.FIN_FLIGHT_DEG) > 0.01 for x in a0):
        print("   BLAD: lotki nie sa w pozycji lotu"); ok = False

    print("\n=== 2. PRZEBIEG MISJI NA NAGRANIU ===")
    prev = det.state
    opoznienia = []
    with open(REC) as f:
        for r in csv.DictReader(f):
            gz = float(r["gz"])
            s = det.update(float(r["ax"]), float(r["ay"]), float(r["az"]),
                           float(r["gx"]), float(r["gy"]), gz,
                           float(r["t_host"]) * 1000.0)
            if s != prev:
                ang, info = mix.compute(s, None, None, gz)
                print("   %6.2f s  %-12s -> %-12s  lotki=%s baza=%d"
                      % (float(r["t_host"]), NAMES[prev], NAMES[s],
                         [round(x) for x in ang], info["base"]))
                if s == DESCENT:
                    # PIONIZACJA MUSI BYC NATYCHMIASTOWA — ta sama probka
                    if abs(info["base"] - M.FIN_DESCENT_DEG) > 0.01:
                        print("   BLAD: brak natychmiastowej pionizacji")
                        ok = False
                    opoznienia.append(0)
                prev = s
    print("   zrzutow: %d, kazdy z pionizacja w tej samej probce (opoznienie 0)"
          % det.drops)
    if det.drops != 3:
        print("   BLAD: oczekiwano 3 zrzutow"); ok = False

    print("\n=== 3. TLUMIENIE WIROWANIA (kierunek i nasycenie) ===")
    for gz in (0, 50, 150, 400, -150):
        ang, info = mix.compute(DESCENT, None, None, gz)
        znak = "przeciwnie" if (gz == 0 or info["yaw"] * gz < 0) else "ZGODNIE(!)"
        print("   gyro_z=%+5.0f dps -> yaw=%+6.2f st  %-10s  naprowadzanie=%s"
              % (gz, info["yaw"], znak,
                 "WSTRZYMANE" if info["blinded"] else "aktywne"))
        if gz != 0 and info["yaw"] * gz >= 0:
            print("   BLAD: tlumik dziala w zla strone"); ok = False
    if not mix.compute(DESCENT, None, None, 400)[1]["blinded"]:
        print("   BLAD: przy 400 dps naprowadzanie powinno byc wstrzymane")
        ok = False

    print("\n=== 4. NAPROWADZANIE NA CEL (opadanie, bez obrotu) ===")
    for dx, dy in ((0, 0), (5, 0), (60, 0), (0, -80), (300, 300)):
        ang, info = mix.compute(DESCENT, dx, dy, 0.0)
        print("   cel dx=%+4d dy=%+4d -> lotki=%s  (guide=%.1f/%.1f)"
              % (dx, dy, [round(x) for x in ang],
                 info["guide"][0], info["guide"][1]))
    _, i_mart = mix.compute(DESCENT, 5, 0, 0.0)
    if i_mart["guide"][0] != 0.0:
        print("   BLAD: martwa strefa nie dziala"); ok = False
    a_max, _ = mix.compute(DESCENT, 3000, 3000, 0.0)
    if max(abs(x - M.FIN_DESCENT_DEG) for x in a_max) > M.FIN_MAX_DEFLECT_DEG:
        print("   BLAD: przekroczony limit wychylenia"); ok = False

    print("\n=== 5. FAZY BEZ OPADANIA NIE STERUJA ===")
    for ph in (GROUND, CARRIED):
        ang, info = mix.compute(ph, 200, 200, 300.0)
        if any(abs(x - M.FIN_FLIGHT_DEG) > 0.01 for x in ang):
            print("   BLAD: %s rusza lotkami" % NAMES[ph]); ok = False
    print("   OK — w ZIEMIA i PRZENOSZENIE lotki stoja poziomo")

    print("\nWYNIK:", "PRZESZEDL" if ok else "OBLAL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
