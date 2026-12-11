#!/usr/bin/env python3
"""Weryfikacja zlozenia v2.2: masy z objetosci CAD, CG, stabilnosc, serwo, MC."""
import importlib.util
import math

spec = importlib.util.spec_from_file_location("kv", "kapsula_v2.py")
kv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(kv)

PLA = 0.00124  # g/mm3
G, RHO = 9.81, 1.225
MASS_LIMIT = 540.0
SERVO_NM = 0.0785        # 0.8 kgf.cm
M_BAT, M_ELEC, M_ANT, M_SRV = 15.0, 22.0, 8.0, 4 * 4.1

# globalna os: 0 = czubek dziobu
# dziob: kopula 0..48, tuleja gwintu 48..63; rura (kolnierz przedni) od 63;
# korpus rury 63..213; czop tylny 213..225 w tulei ogona; ogon 213..275
OFF = {"nos": (0, 63, -1), "rura": (63, 0, 1), "ogon": (213, 0, 1)}

parts = {}
for name, fn in [("rura", kv.rura), ("nos", kv.nos), ("ogon", kv.ogon),
                 ("lotka", kv.lotka)]:
    s = fn()
    v = s.val().Volume()
    cz = s.val().Center().z
    parts[name] = (v * PLA, cz)
    print(f"{name}: {v*PLA:.1f} g, centroid z_lok={cz:.1f}")

m_rura, cz_rura = parts["rura"]
m_nos, cz_nos = parts["nos"]
m_ogon, cz_ogon = parts["ogon"]
m_lotka, _ = parts["lotka"]

# pozycje globalne (nos budowany od tulei: lokalne z=0..15 tuleja, dalej kopula
# -> globalnie nos_gl = 63 - z_lok)
items = [
    ("rura", m_rura, 63 + cz_rura),
    ("nos", m_nos, 63 - cz_nos),
    ("ogon", m_ogon, 213 + cz_ogon),
    ("lotki x4", 4 * m_lotka, 213 + 27.9),
    ("taca druk", 25.0, 40.0),
    ("bateria", M_BAT, 30.0),
    ("elektronika", M_ELEC, 40.0),
    ("serwa x4", M_SRV, 213 + 27.9),
    ("antena", M_ANT, 265.0),
]
m_struct = sum(m for _, m, _ in items)
m_pil = MASS_LIMIT - m_struct
items.append(("poduszka", m_pil, 120.0))   # pakowana KU PRZODOWI komory (63..213)
mTot = sum(m for _, m, _ in items)
xcg = sum(m * x for _, m, x in items) / mTot

L, D = 275.0, kv.OD
cr, ct, s_f, sw = kv.LOTKA_NASADA, kv.LOTKA_KONIEC, kv.LOTKA_ROZP, kv.LOTKA_SKOS
fin_axis = 213 + 27.9
mac = (2 / 3) * (cr + ct - cr * ct / (cr + ct))
fin_le = fin_axis - 0.25 * mac
R = D / 2
xm = sw + ct / 2 - cr / 2
lmid = math.hypot(s_f, xm)
cna_f = (1 + R / (s_f + R)) * (16 * (s_f / D) ** 2) / (
    1 + math.sqrt(1 + (2 * lmid / (cr + ct)) ** 2))
xcp_f = fin_le + sw * (cr + 2 * ct) / (3 * (cr + ct)) + (cr + ct - cr * ct / (cr + ct)) / 6
xcp_nose = 0.466 * 48
xcp = (2 * xcp_nose + cna_f * xcp_f) / (2 + cna_f)
margin = (xcp - xcg) / D

A = math.pi * (D / 1000) ** 2 / 4
for cd in (0.9, 1.15, 1.3):
    v = math.sqrt(2 * mTot / 1000 * G / (RHO * cd * A))
    print(f"Cd={cd}: v_term = {v:.1f} m/s, energia {0.5*mTot/1000*v*v:.0f} J")
cd = 1.15
v = math.sqrt(2 * mTot / 1000 * G / (RHO * cd * A))
q = 0.5 * RHO * v * v
dRad = math.radians(16)
F1 = q * A * cna_f * dRad / 4
arm = 0.10 * (mac / 1000)
Mh = F1 * arm

print("\n=== ZLOZENIE v2.2 (wariant MAX 540 g) ===")
for n, m, x in items:
    print(f"  {n:12s} {m:6.1f} g @ {x:5.1f} mm")
print(f"masa calkowita: {mTot:.0f} g (poduszka {m_pil:.0f} g)")
print(f"CG = {xcg:.1f} mm | CP = {xcp:.1f} mm | zapas = {margin:.2f} kalibru "
      f"(cel >=0.5 dla L/D {L/D:.1f})")
print(f"lotki: os @ {fin_axis:.0f} mm, LE @ {fin_le:.0f} mm, CNa_f={cna_f:.2f}")
print(f"serwo: {Mh*1000:.1f} mN.m z {SERVO_NM*1000:.0f} dostepnych "
      f"({Mh/SERVO_NM*100:.0f}%) przy v={v:.0f} m/s")

# szybkie MC na rzeczywistych parametrach
import numpy as np
spec2 = importlib.util.spec_from_file_location(
    "sl", __file__.replace("kapsula2/weryfikacja.py", "symulacja/symulator_lotu.py"))
sl = importlib.util.module_from_spec(spec2)
spec2.loader.exec_module(sl)
sl.DT = 0.004
p = dict(D=D / 1000, L=L / 1000, Lnose=0.048, nose="flat", Cd=cd,
         cr=cr / 1000, ct=ct / 1000, s=s_f / 1000, sweep=sw / 1000,
         xf=fin_le / 1000, defl_max=math.radians(16), m=mTot / 1000,
         xcg=xcg / 1000, H0=80.0, R_blob=60.0, R_person=33.0,
         err_drop=4.0, Kp=1.0, Kd=0.3)
ae = sl.aero(p)
rng = np.random.default_rng(3)
miss = [sl.simulate(p, ae, rng.normal(0, 2.9), rng.normal(0, 0.5),
                    rng.normal(0, 1.0), rng)[0] for _ in range(150)]
miss = np.array(miss)
print(f"MC N=150: CEP50 = {np.percentile(miss,50):.2f} m, "
      f"CEP90 = {np.percentile(miss,90):.2f} m, <2 m: {(miss<2).mean()*100:.0f}%")
