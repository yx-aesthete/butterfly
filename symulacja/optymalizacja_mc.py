#!/usr/bin/env python3
"""Optymalizacja konfiguracji kapsuly OCENIANA PELNA SYMULACJA DYNAMICZNA.

Cel: MAKSYMALNA MASA PODUSZKI (ladunku) przy ograniczeniach:
  - masa calkowita <= MASS_LIMIT (zrzutnia Air 3S),
  - zapas statecznosci 0.5-2.2 kalibru,
  - moment zawiasowy <= 65% momentu serwa ES9251II,
  - CEP50 z Monte Carlo <= CEP_MAX (mediana trafien).

Etapy: filtr statyczny -> MC zgrubne -> selekcja -> mutacje -> MC dokladne.
Wynik: najlepsza_konfiguracja.json + raport na stdout.
"""
import json
import math
import importlib.util

import numpy as np

spec = importlib.util.spec_from_file_location(
    "sl", __file__.replace("optymalizacja_mc.py", "symulator_lotu.py"))
sl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sl)
sl.DT = 0.004  # zgrubniejszy krok na czas optymalizacji

G, RHO = 9.81, 1.225
SERVO_NM, MSERVO = 0.0245, 14.4
MASS_LIMIT = 540.0   # g — Air 3S realnie uniesie 500-600
CEP_MAX = 4.0        # m — mediana trafien nie gorsza niz to
V_MAX = 30.0         # m/s — max predkosc uderzenia (przezywalnosc elektroniki/poduszki)
M_ELEC, M_BAT, M_ANT, M_EXTRA = 22.0, 15.0, 8.0, 25.0
H0, R_BLOB, R_PERSON, ERR_DROP = 80.0, 60.0, 33.0, 4.0

BOUNDS = {"D": (55, 85), "L": (200, 320), "Lnose": (35, 75), "cr": (35, 95),
          "ct": (12, 60), "s": (25, 75), "sweep": (0, 30), "xf_fr": (0.55, 0.92),
          "defl": (10, 20), "xPil": (30, 72), "walls": (2, 4),
          "Cd": (0.8, 1.3)}   # 1.3 = tepy dziob + pierscien spojlerow

rng = np.random.default_rng(1)


def static_model(c):
    """Port modelu z symulatora WWW: masy, CG, CP, serwo. Poduszka = reszta budzetu."""
    D, L, Ln = c["D"], c["L"], c["Lnose"]
    cr, ct, s, sw = c["cr"], c["ct"], c["s"], c["sweep"]
    xf = c["xf_fr"] * L
    if xf + cr > L - 5 or Ln > 0.35 * L:
        return None
    walls = round(c["walls"])
    wall = walls * 0.4
    aShell = math.pi * D * (L - Ln) + 0.75 * math.pi * D * Ln + math.pi * D * D / 4
    mShell = aShell * wall * 0.00124
    mFins = 4 * (0.5 * (cr + ct) * s) * 2.4 * 0.00124 * 0.9
    mFrame = mShell + mFins + M_EXTRA
    # masa calkowita ograniczona przez: udzwig zrzutni ORAZ predkosc uderzenia
    A_m2 = math.pi * (D / 1000) ** 2 / 4
    m_vcap = V_MAX ** 2 * RHO * c["Cd"] * A_m2 / (2 * G) * 1000   # g
    m_allowed = min(MASS_LIMIT, m_vcap)
    mPil = m_allowed - (M_ELEC + M_BAT + M_ANT + MSERVO + mFrame)
    if mPil < 60:                     # poduszka mniejsza niz 60 g nie ma sensu
        return None
    masses = [(M_BAT, 0.12 * L), (M_ELEC, 0.25 * L), (mPil, c["xPil"] / 100 * L),
              (mFrame, 0.5 * L), (MSERVO, xf + cr / 2), (M_ANT, 0.97 * L)]
    mTot = sum(m for m, _ in masses)
    xcg = sum(m * x for m, x in masses) / mTot
    R = D / 2
    xcp_n = 0.466 * Ln
    xm = sw + ct / 2 - cr / 2
    lmid = math.hypot(s, xm)
    cna_f = (1 + R / (s + R)) * (16 * (s / D) ** 2) / (
        1 + math.sqrt(1 + (2 * lmid / (cr + ct)) ** 2))
    xcp_f = xf + sw * (cr + 2 * ct) / (3 * (cr + ct)) + (cr + ct - cr * ct / (cr + ct)) / 6
    xcp = (2 * xcp_n + cna_f * xcp_f) / (2 + cna_f)
    margin = (xcp - xcg) / D
    if not (0.5 <= margin <= 2.2):
        return None
    m = mTot / 1000
    A = math.pi * (D / 1000) ** 2 / 4
    v = math.sqrt(2 * m * G / (RHO * c["Cd"] * A))
    if v > V_MAX:
        return None
    q = 0.5 * RHO * v * v
    dRad = math.radians(c["defl"])
    MAC = (2 / 3) * ((cr + ct - cr * ct / (cr + ct)) / 1000)
    F1 = q * A * cna_f * dRad / 4
    arm = (abs(0.25 - 0.25) + 0.05) * MAC        # os w 25% cieciwy (direct drive)
    util = F1 * arm / SERVO_NM
    if util > 0.65:
        return None
    return dict(mPil=mPil, mTot=mTot, xcg=xcg, xcp=xcp, margin=margin, v=v,
                util=util, mFrame=mFrame, xf=xf, walls=walls)


def sim_params(c, st):
    return dict(D=c["D"] / 1000, L=c["L"] / 1000, Lnose=c["Lnose"] / 1000,
                nose="flat" if c["Cd"] > 1.0 else "ogive", Cd=c["Cd"], cr=c["cr"] / 1000, ct=c["ct"] / 1000,
                s=c["s"] / 1000, sweep=c["sweep"] / 1000, xf=st["xf"] / 1000,
                defl_max=math.radians(c["defl"]), m=st["mTot"] / 1000,
                xcg=st["xcg"] / 1000, H0=H0, R_blob=R_BLOB, R_person=R_PERSON,
                err_drop=ERR_DROP, Kp=1.0, Kd=0.3)


def cep50(c, st, n, seed):
    p = sim_params(c, st)
    ae = sl.aero(p)
    r = np.random.default_rng(seed)
    miss = []
    for _ in range(n):
        m, _ = sl.simulate(p, ae, r.normal(0, ERR_DROP / 1.4),
                           r.normal(0, 0.5), r.normal(0, 1.0), r)
        miss.append(m)
    return float(np.percentile(miss, 50))


def rand_cfg():
    return {k: rng.uniform(*BOUNDS[k]) for k in BOUNDS}


def mutate(c, scale=0.12):
    d = dict(c)
    for k, (a, b) in BOUNDS.items():
        d[k] = float(np.clip(d[k] + rng.normal(0, (b - a) * scale), a, b))
    return d


def main():
    print("Etap 1: filtr statyczny (szukam 250 kandydatow)...", flush=True)
    cands = []
    tries = 0
    while len(cands) < 250 and tries < 60000:
        tries += 1
        c = rand_cfg()
        st = static_model(c)
        if st:
            cands.append((c, st))
    print(f"  {len(cands)} kandydatow z {tries} prob", flush=True)

    print("Etap 2: MC zgrubne (N=16)...", flush=True)
    scored = []
    for i, (c, st) in enumerate(cands):
        cep = cep50(c, st, 16, 100 + i)
        if cep <= CEP_MAX * 1.6:
            scored.append((st["mPil"] - max(0, cep - CEP_MAX) * 60, cep, c, st))
    scored.sort(key=lambda x: -x[0])
    top = scored[:22]
    print(f"  {len(scored)} przeszlo wstepnie, biore top {len(top)}", flush=True)

    print("Etap 3: mutacje wokol najlepszych...", flush=True)
    pool = list(top)
    for score, cep, c, st in top[:12]:
        for j in range(10):
            cm = mutate(c)
            stm = static_model(cm)
            if not stm:
                continue
            cepm = cep50(cm, stm, 16, 5000 + j)
            if cepm <= CEP_MAX * 1.4:
                pool.append((stm["mPil"] - max(0, cepm - CEP_MAX) * 60, cepm, cm, stm))
    pool.sort(key=lambda x: -x[0])

    print("Etap 4: weryfikacja dokladna (N=100) top 8...", flush=True)
    final = []
    for score, cep, c, st in pool[:8]:
        cepf = cep50(c, st, 100, 999)
        if cepf <= CEP_MAX:
            final.append((st["mPil"], cepf, c, st))
        print(f"  mPil={st['mPil']:.0f} g  CEP50={cepf:.2f} m  "
              f"D={c['D']:.0f} L={c['L']:.0f} lotki {c['cr']:.0f}/{c['ct']:.0f}/{c['s']:.0f} "
              f"marg={st['margin']:.2f}", flush=True)
    final.sort(key=lambda x: -x[0])

    if not final:
        print("BRAK konfiguracji spelniajacej CEP50 <= 4 m — najlepsze blisko progu wyzej.")
        return
    mPil, cep, c, st = final[0]
    best = dict(
        kadlub=dict(srednica=round(c["D"]), dlugosc=round(c["L"]),
                    dziob=round(c["Lnose"]), scianki_obwody=st["walls"]),
        lotki=dict(nasada=round(c["cr"]), koniec=round(c["ct"]), rozpietosc=round(c["s"]),
                   skos=round(c["sweep"]), pozycja=round(st["xf"]),
                   wychylenie=round(c["defl"])),
        masy=dict(poduszka_g=round(mPil), calkowita_g=round(st["mTot"]),
                  szkielet_g=round(st["mFrame"]), pozycja_poduszki_proc=round(c["xPil"])),
        wyniki=dict(CEP50_m=round(cep, 2), zapas_stabilnosci=round(st["margin"], 2),
                    predkosc_m_s=round(st["v"], 1), serwo_proc=round(st["util"] * 100),
                    energia_J=round(0.5 * st["mTot"] / 1000 * st["v"] ** 2), Cd=round(c["Cd"], 2)),
        zalozenia=dict(limit_masy_g=MASS_LIMIT, cel_CEP50_m=CEP_MAX, H0_m=H0,
                       kamera="VGA zoom: plama 60 m, czlowiek 33 m"))
    out = __file__.replace("optymalizacja_mc.py", "najlepsza_konfiguracja.json")
    with open(out, "w") as f:
        json.dump(best, f, indent=2, ensure_ascii=False)
    print("\n=== NAJLEPSZA KONFIGURACJA (max poduszka, CEP50 <= 4 m) ===")
    print(json.dumps(best, indent=2, ensure_ascii=False))
    print(f"Zapisano: {out}")


if __name__ == "__main__":
    main()
