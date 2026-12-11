#!/usr/bin/env python3
"""Symulator lotu kapsuly ratunkowej — 3-DOF (plaszczyzna pionowa) + Monte Carlo.

Model: cialo sztywne (x, z, vx, vz, theta, omega), aerodynamika Barrowmana
(sila normalna na kadlubie i lotkach, opor, tlumienie pochylania), naprowadzanie
wizyjne kwantowane 15 kl./s z opoznieniem 100 ms i szumem pomiaru, PID na kat
linii celowania, fazy: balistyczna -> plama -> czlowiek -> slepa.

Uzycie:
  python3 symulator_lotu.py            # parametry domyslne (zgodne z symulatorem WWW)
  python3 symulator_lotu.py kapsula.json   # JSON wyeksportowany przyciskiem na stronie
"""
import json
import math
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

G = 9.81
RHO = 1.225
FPS = 15.0
LATENCY = 0.10
BLIND_H = 3.0
DT = 0.002

DEFAULT = {
    "D": 0.070, "L": 0.260, "Lnose": 0.050, "nose": "ogive", "Cd": 0.8,
    "cr": 0.060, "ct": 0.030, "s": 0.055, "sweep": 0.015, "xf": 0.190,
    "defl_max": math.radians(15), "m": 0.243, "xcg": 0.117,
    "H0": 80.0, "R_blob": 60.0, "R_person": 33.0,
    "err_drop": 4.0, "Kp": 1.0, "Kd": 0.3,
}


def load_params(path):
    p = dict(DEFAULT)
    with open(path) as f:
        j = json.load(f)
    k, lo = j["kadlub"], j["lotki"]
    p.update(D=k["srednica"] / 1000, L=k["dlugosc_calkowita"] / 1000,
             Lnose=k["dlugosc_dziobu"] / 1000, nose=k["ksztalt_dziobu"], Cd=k["Cd"],
             cr=lo["cieciwa_nasada"] / 1000, ct=lo["cieciwa_koniec"] / 1000,
             s=lo["rozpietosc"] / 1000, sweep=lo["skos_krawedzi_natarcia"] / 1000,
             xf=lo["pozycja_od_dziobu"] / 1000,
             defl_max=math.radians(lo["max_wychylenie_st"]),
             m=j["masa_calkowita_g"] / 1000,
             xcg=j["wyniki"]["CG_od_dziobu_mm"] / 1000,
             H0=j["profil_lotu"]["wysokosc_zrzutu_m"],
             R_blob=j["profil_lotu"]["prog_plamy_m"],
             R_person=j["profil_lotu"]["prog_czlowieka_m"],
             err_drop=j["profil_lotu"]["blad_zrzutu_m"])
    return p


def aero(p):
    """Wspolczynniki Barrowmana: CNa czesci, polozenia CP, bezwladnosc, tlumienie."""
    D, s, cr, ct = p["D"], p["s"], p["cr"], p["ct"]
    R = D / 2
    nose_k = {"ogive": 0.466, "cone": 0.666, "flat": 0.45}[p["nose"]]
    xcp_nose = nose_k * p["Lnose"]
    xm = p["sweep"] + ct / 2 - cr / 2
    lmid = math.hypot(s, xm)
    interf = 1 + R / (s + R)
    cna_f = interf * (16 * (s / D) ** 2) / (1 + math.sqrt(1 + (2 * lmid / (cr + ct)) ** 2))
    xcp_f = (p["xf"] + p["sweep"] * (cr + 2 * ct) / (3 * (cr + ct))
             + (cr + ct - cr * ct / (cr + ct)) / 6)
    cna_n = 2.0
    A = math.pi * R * R
    xcg = p["xcg"]
    # bezwladnosc: przyblizenie precikiem (rozklad masy wzdluz osi)
    I = p["m"] * (p["L"] ** 2) / 10
    # tlumienie pochylania: suma CNa_i * (x_i - xcg)^2
    dampC = cna_n * (xcp_nose - xcg) ** 2 + cna_f * (xcp_f - xcg) ** 2
    return dict(A=A, cna_n=cna_n, xcp_nose=xcp_nose, cna_f=cna_f, xcp_f=xcp_f,
                cna=cna_n + cna_f, I=I, dampC=dampC,
                xcp=(cna_n * xcp_nose + cna_f * xcp_f) / (cna_n + cna_f))


def simulate(p, ae, x0, v_target, wind, rng, record=False):
    """Jeden zrzut. Zwraca uchyb w chwili wodowania (i opcjonalnie trajektorie)."""
    x, z = x0, p["H0"]
    vx, vz = 0.0, 0.0
    th, om = 0.0, 0.0          # pochylenie osi od pionu, predkosc katowa
    delta, delta_cmd = 0.0, 0.0
    x_t = 0.0                   # cel; dryfuje
    e_prev, t_prev_meas = 0.0, -1.0
    meas_buf = []               # (t_pomiaru, kat_bledu) — symulacja opoznienia
    traj = []
    t = 0.0
    while z > 0:
        x_t += v_target * DT
        vrx = vx - wind
        V = math.hypot(vrx, vz) + 1e-9
        gamma = math.atan2(vrx, -vz)
        alpha_raw = th - gamma
        # przeciagniecie: sily aero licza sie z kata natarcia ograniczonego do ~15 st.
        A_STALL = math.radians(15)
        alpha = max(-A_STALL, min(A_STALL, alpha_raw))
        q = 0.5 * RHO * V * V
        # sily
        cn = ae["cna"] * alpha + (ae["cna_f"] / 2) * delta
        Fn = q * ae["A"] * cn
        Fd = 0.5 * RHO * V * p["Cd"] * ae["A"]
        ax = (Fn * math.cos(th) - Fd * vrx) / p["m"]
        az = -G + (Fn * math.sin(th) - Fd * vz) / p["m"]
        # momenty (dodatni zwieksza theta): dziob destabilizuje, lotki stabilizuja
        M = -q * ae["A"] * (ae["cna_n"] * (ae["xcp_nose"] - p["xcg"]) * alpha
                            + ae["cna_f"] * (ae["xcp_f"] - p["xcg"]) * (alpha + delta))
        M -= 0.5 * RHO * V * ae["A"] * ae["dampC"] * om
        # naprowadzanie: kamera 15 Hz + opoznienie
        if z < p["R_blob"] and t - t_prev_meas >= 1.0 / FPS:
            t_prev_meas = t
            lam = math.atan2(x_t - x, z)          # kat linii celowania
            sigma = math.radians(1.0 if z < p["R_person"] else 2.0)
            meas_buf.append((t + LATENCY, lam + rng.normal(0, sigma)))
        while meas_buf and meas_buf[0][0] <= t:
            _, lam_m = meas_buf.pop(0)
            if z > BLIND_H:
                e = lam_m - gamma
                de = (e - e_prev) * FPS
                e_prev = e
                # sterowanie ogonowe: cialo trymuje sie PRZECIW wychyleniu lotek,
                # wiec sila wypadkowa ma znak przeciwny do delty -> minus
                delta_cmd = max(-p["defl_max"], min(p["defl_max"],
                                -(p["Kp"] * e + p["Kd"] * de)))
        # serwo: ograniczenie predkosci katowej (0.09 s / 60 stopni)
        rate = math.radians(60) / 0.09
        step = max(-rate * DT, min(rate * DT, delta_cmd - delta))
        delta += step
        # integracja
        vx += ax * DT
        vz += az * DT
        x += vx * DT
        z += vz * DT
        om += M / ae["I"] * DT
        th += om * DT
        t += DT
        if record and int(t / DT) % 25 == 0:
            traj.append((x, z, x_t, math.degrees(delta)))
        if t > 60:
            break
    return abs(x - x_t), traj


def main():
    p = load_params(sys.argv[1]) if len(sys.argv) > 1 else dict(DEFAULT)
    ae = aero(p)
    rng = np.random.default_rng(42)
    N = 300
    misses = []
    sample_traj = None
    for i in range(N):
        x0 = rng.normal(0, p["err_drop"] / 1.4)
        v_t = rng.normal(0, 0.5)
        wind = rng.normal(0, 1.0)
        miss, traj = simulate(p, ae, x0, v_t, wind, rng, record=(i == 0))
        if i == 0:
            sample_traj = traj
        misses.append(miss)
    misses = np.array(misses)
    cep50 = float(np.percentile(misses, 50))
    cep90 = float(np.percentile(misses, 90))
    within2 = float((misses < 2).mean() * 100)
    within5 = float((misses < 5).mean() * 100)

    print(f"Konfiguracja: D={p['D']*1000:.0f} mm, L={p['L']*1000:.0f} mm, "
          f"m={p['m']*1000:.0f} g, CG={p['xcg']*1000:.0f} mm, CP={ae['xcp']*1000:.0f} mm "
          f"(zapas {(ae['xcp']-p['xcg'])/p['D']:.2f} cal)")
    print(f"Monte Carlo N={N}: blad zrzutu sigma={p['err_drop']/1.4:.1f} m, "
          f"dryf celu sigma=0.5 m/s, wiatr sigma=1 m/s")
    print(f"  CEP50 = {cep50:.2f} m   (polowa zrzutow blizej niz to)")
    print(f"  CEP90 = {cep90:.2f} m")
    print(f"  w promieniu 2 m: {within2:.0f}%   |   w promieniu 5 m: {within5:.0f}%")

    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11, 4.6))
    if sample_traj:
        arr = np.array(sample_traj)
        a1.plot(arr[:, 0], arr[:, 1], color="#E8590C", lw=2, label="kapsuła")
        a1.plot(arr[:, 2], arr[:, 1], color="#5E6E76", ls="--", lw=1.2, label="cel (dryf)")
        a1.axhline(p["R_blob"], color="#B07B18", ls=":", lw=1)
        a1.axhline(p["R_person"], color="#E8590C", ls=":", lw=1)
        a1.text(a1.get_xlim()[1], p["R_blob"], " plama", va="bottom", fontsize=8)
        a1.text(a1.get_xlim()[1], p["R_person"], " człowiek", va="bottom", fontsize=8)
        a1.set_xlabel("pozycja boczna [m]")
        a1.set_ylabel("wysokość [m]")
        a1.set_title("Przykładowa trajektoria")
        a1.legend(fontsize=8)
        a1.grid(alpha=0.25)
    a2.hist(misses, bins=30, color="#E8590C", alpha=0.85)
    a2.axvline(cep50, color="k", ls="--", lw=1, label=f"CEP50 = {cep50:.1f} m")
    a2.axvline(cep90, color="k", ls=":", lw=1, label=f"CEP90 = {cep90:.1f} m")
    a2.set_xlabel("uchyb od celu [m]")
    a2.set_ylabel("liczba zrzutów")
    a2.set_title(f"Rozkład trafień (N={N})")
    a2.legend(fontsize=8)
    a2.grid(alpha=0.25)
    fig.tight_layout()
    out = __file__.replace("symulator_lotu.py", "wyniki.png")
    fig.savefig(out, dpi=140)
    print(f"Wykres: {out}")


if __name__ == "__main__":
    main()
