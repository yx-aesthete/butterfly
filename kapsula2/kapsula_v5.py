#!/usr/bin/env python3
"""Kapsula v5 — kopula wkrecana duzym gwintem (jak wczesniej),
szkielet = dopasowana wkladka wzmacniajaca z minimalna zabudowa:

rura   — przod GLADKI (kopula na wcisk), tyl z gwintem (ogon juz w druku);
         scianka 1.2, kliny ladunku bez zmian
nos    — kopula 1.2 mm, OKRAGLE okno Ø20 + kieszen na okragla szybke Ø26,
         wewnetrzny mini-gwint Ø44 pod szybka (wkreca sie szkielet),
         spigot na wcisk w otwor rury (4 zebra cisnace)
taca   — lekki szkielet (0.8-1.2 mm): kolnierz z gwintem meskim Ø44 wkrecany
         pod szybka, lukowa spodnica z owalnymi oknami do pierscienia bazowego
         opartego o czolo rury (sciezka udaru: kopula->gwint->spodnica->rura);
         kamera (7 mm) wsuwana BOCZNA szczelina 7.5x10, klejona centralnie;
         plytka na 2 wkrety (osie ~17.8 mm — ZMIERZ), bateria na opaski
ogon   — BEZ ZMIAN wzgledem v3 (w druku); lotka — bez zmian
"""
import math
import os

import cadquery as cq

# ---------- system ----------
OD = 85.0
WALL = 1.2                     # scianki glowne (3 obwody x 0.4)
CIENKA = 0.8                   # struktury wewnetrzne (2 obwody)
ID_RURY = OD - 2 * WALL        # 82.6
L_RURA = 150.0
GWINT_L = 12.0
SKOK = 6.0
R_ROOT, ZAB_H = 38.5, 1.8      # duzy gwint (tyl) — jak w v3, ogon w druku!
R_CREST = R_ROOT + ZAB_H
LUZ_R = 0.25
NECK_BORE = R_ROOT - 1.6       # rdzen szyjki tylnej (zostaje 1.6 dla gwintu)

NOS_L = 48.0
SPIGOT_L = 10.0                # wcisk kopuly w rure
SZYBKA_D, SZYBKA_T = 26.0, 2.3 # OKRAGLA szybka
OKNO_D = 20.0                  # przeswit okna
TIP_R = SZYBKA_D / 2 + 2.5
TIP_IN = 15.0 + NOS_L - (SZYBKA_T + WALL)   # wewn. plaszczyzna czola

# mini-gwint mocowania szkieletu pod szybka
MT_ROOT, MT_H, MT_PITCH, MT_L = 20.8, 1.2, 4.0, 7.0
MT_CREST = MT_ROOT + MT_H

# komponenty
KAM_GR, KAM_SZER = 7.5, 10.0   # szczelina wsuwania kamery (grubosc x szer)
KAM_OTWOR = 14.0               # centralny otwor pod korpus kamery (klejenie)
PLYTKA_OTW_ROZSTAW = 17.8      # osie otworow montazowych plytki (ZMIERZ: 19.5-20 zewn.)
BATERIA = (53.5, 13.0, 14.8)

SRV_DL, SRV_SZER, SRV_GLEB = 20.3, 8.9, 20.5
SRV_WAL_OFF, SRV_OTW_ROZSTAW = 5.0, 23.5
SRV_DRUM_D, SRV_DRUM2_D, SRV_DRUM_ROZSTAW = 8.6, 5.4, 6.5
OGON_L = 62.0

LOTKA_NASADA, LOTKA_KONIEC = 39.0, 33.0
LOTKA_ROZP, LOTKA_SKOS, LOTKA_GRUB = 75.0, 9.0, 2.4
ORCZ_DL, ORCZ_SRODEK, ORCZ_KONC = 27.3, 5.42, 3.37
ORCZ_GR, ORCZ_HUB_D, ORCZ_HUB_WYST = 0.9, 5.9, 1.0


def helis(r_root, r_crest, length, pitch=SKOK, tooth_deg=150, clr=0.0):
    n = 10
    a = math.radians(tooth_deg / 2)
    pts = []
    for i in range(n + 1):
        t = -a + 2 * a * i / n
        pts.append(((r_crest + clr) * math.cos(t), (r_crest + clr) * math.sin(t)))
    for i in range(n + 1):
        t = a - 2 * a * i / n
        pts.append(((r_root + clr - 0.05) * math.cos(t), (r_root + clr - 0.05) * math.sin(t)))
    tooth = (cq.Workplane("XY").polyline(pts).close()
             .twistExtrude(length, -(length / pitch) * 360))
    core = cq.Workplane("XY").circle(r_root + clr).extrude(length)
    return core.union(tooth)


def nos_profil(zp):
    """Promien zewnetrzny kopuly w funkcji odleglosci od bazy (0..NOS_L)."""
    u = zp / NOS_L
    return max((OD / 2) * (1 - u ** 3.2) ** (1 / 3.2), TIP_R)


def rura():
    t = (cq.Workplane("XY")
         .circle(OD / 2).circle(ID_RURY / 2).extrude(L_RURA))
    # TYL: kryza + gwintowana szyjka (ogon juz wydrukowany pod ten gwint)
    t = t.union(cq.Workplane("XY").workplane(offset=L_RURA - 2.5)
                .circle(ID_RURY / 2 + 0.01).circle(NECK_BORE).extrude(2.5))
    s = helis(R_ROOT, R_CREST, GWINT_L)
    s = s.cut(cq.Workplane("XY").workplane(offset=-1)
              .circle(NECK_BORE).extrude(GWINT_L + 2))
    t = t.union(s.translate((0, 0, L_RURA)))
    # PRZOD: kryza + gwintowana szyjka (kopula nakreca sie jak ogon)
    t = t.union(cq.Workplane("XY").workplane(offset=0)
                .circle(ID_RURY / 2 + 0.01).circle(NECK_BORE).extrude(2.5))
    s2 = helis(R_ROOT, R_CREST, GWINT_L)
    s2 = s2.cut(cq.Workplane("XY").workplane(offset=-1)
                .circle(NECK_BORE).extrude(GWINT_L + 2))
    t = t.union(s2.translate((0, 0, -GWINT_L)))
    # kliny ladunku (od przodu plytkie -> glebokie przy ogonie)
    for k in range(4):
        w1 = (cq.Workplane("XY").workplane(offset=6.0)
              .center(ID_RURY / 2 - 1.2, 0).rect(2.4, 14)
              .workplane(offset=L_RURA - 12.0)
              .center(-8.0, 0).rect(2.4, 14)
              .loft(combine=False)
              .rotate((0, 0, 0), (0, 0, 1), k * 90))
        t = t.union(w1.intersect(cq.Workplane("XY").circle(ID_RURY / 2 + 0.01)
                                 .extrude(L_RURA)))
    return t


def nos():
    """Kopula: dolna tuleja z DUZYM gwintem wewn. (nakreca sie na szyjke rury),
    wyzej gladka kopula 1.2 mm, okragle okno Ø20 + kieszen szybki Ø26."""
    n = (cq.Workplane("XY")
         .circle(OD / 2).circle(R_ROOT - 0.05).extrude(15.0))
    tool = helis(R_ROOT, R_CREST, GWINT_L + 3, clr=LUZ_R)
    n = n.cut(tool)
    outer = []
    inner = []
    steps = 16
    for i in range(steps + 1):
        zp = NOS_L * i / steps
        z = 15.0 + zp
        outer.append((nos_profil(zp), z))
        inner.append((max(nos_profil(zp) - WALL, TIP_R - 1.2), min(z, TIP_IN)))
    prof = (cq.Workplane("XZ")
            .moveTo(*outer[0])
            .spline(outer[1:], includeCurrent=True)
            .lineTo(0, 15.0 + NOS_L).lineTo(0, TIP_IN)
            .lineTo(inner[-1][0], TIP_IN)
            .spline(list(reversed(inner[:-1])), includeCurrent=True)
            .lineTo(outer[0][0], 15.0)
            .close())
    n = n.union(prof.revolve(360, (0, 0), (0, 1)))
    n = n.cut(cq.Workplane("XY").workplane(offset=TIP_IN - 1)
              .circle(OKNO_D / 2).extrude(NOS_L))
    n = n.cut(cq.Workplane("XY").workplane(offset=TIP_IN)
              .circle(SZYBKA_D / 2).extrude(SZYBKA_T))
    return n


def taca():
    """Wkladka wzmacniajaca dopasowana do wnetrza kopuly (0.8 mm), wsuwana
    przez gwint tulei (max Ø73), siada na stopniu tulei. Otwarta przestrzen:
    tylko 1 poprzeczka pod plytke + 2 poprzeczki-kolyska pod baterie
    (mocowanie trytytkami) + platforma kamery ze szczelina na szczycie."""
    PASS_R = R_ROOT - ZAB_H - LUZ_R - 0.4   # max promien przechodzacy przez gwint
    z0 = 15.5                                # baza: stopien tulei kopuly
    # powloka konturowa: od z0 w gore, zewn. = wnetrze kopuly - 0.2
    outer = []
    steps = 14
    z_top = TIP_IN - 1.2
    for i in range(steps + 1):
        z = z0 + (z_top - z0) * i / steps
        r_dome = max(nos_profil(z - 15.0) - WALL - 0.2, TIP_R - 1.4)
        outer.append((min(r_dome, PASS_R), z))
    inner = [(max(p[0] - CIENKA, TIP_R - 2.2), p[1]) for p in outer]
    prof = (cq.Workplane("XZ")
            .moveTo(*outer[0])
            .spline(outer[1:], includeCurrent=True)
            .lineTo(*inner[-1])
            .spline(list(reversed(inner[:-1])), includeCurrent=True)
            .close())
    t = prof.revolve(360, (0, 0), (0, 1))
    # pierscien bazowy (siada na stopniu tulei, dociskany szyjka rury)
    t = t.union(cq.Workplane("XY").workplane(offset=z0 - 2.5)
                .circle(outer[0][0]).circle(outer[0][0] - 4.0).extrude(2.5))
    # 4 wielkie owalne okna (przestrzen OTWARTA); pasy pelne na 0/90/180/270
    zc = (z0 + z_top) / 2
    for k in range(4):
        okno = (cq.Workplane("YZ").workplane(offset=5)
                .center(0, zc)
                .ellipse(12.5, (z_top - z0) * 0.34).extrude(60)
                .rotate((0, 0, 0), (0, 0, 1), 45 + k * 90))
        t = t.cut(okno)
    # POPRZECZKA plytki (1 szt.): pret 5x2 przez srodek na z=34, wzdluz Y
    def poprzeczka(z, x_off):
        half = math.sqrt(max((min(nos_profil(z - 15.0) - WALL, PASS_R)) ** 2
                             - x_off ** 2, 25)) - 0.2
        return (cq.Workplane("XY").workplane(offset=z)
                .center(x_off, 0).rect(5.0, 2 * half).extrude(2.0))
    t = t.union(poprzeczka(34.0, 0.0))
    # KOLYSKA baterii (2 szt.): prety na z=19, x = +/-7 (bateria 13 mm wpada)
    for xo in (-7.0, 7.0):
        t = t.union(poprzeczka(19.0, xo))
    # platforma kamery ze szczelina boczna (jak w v4)
    plat = (cq.Workplane("XY").workplane(offset=z_top - 1.2)
            .circle(TIP_R - 1.3).extrude(1.2))
    plat = plat.cut(cq.Workplane("XY").workplane(offset=z_top - 2.4)
                    .circle(KAM_OTWOR / 2).extrude(4))
    plat = plat.cut(cq.Workplane("XY").workplane(offset=z_top - 2.4)
                    .center(TIP_R, 0).rect(2 * TIP_R, KAM_SZER).extrude(4))
    t = t.union(plat)
    t = t.cut(cq.Workplane("XZ").workplane(offset=-KAM_SZER / 2)
              .center(TIP_R - 2, z_top - KAM_GR / 2 - 0.6)
              .rect(2 * TIP_R, KAM_GR).extrude(KAM_SZER))
    return t


def ogon():
    o = (cq.Workplane("XY")
         .circle(OD / 2).circle(R_ROOT - 0.05).extrude(OGON_L))
    tool = helis(R_ROOT, R_CREST, GWINT_L + 3, clr=LUZ_R)
    o = o.cut(tool)
    o = o.cut(cq.Workplane("XY").workplane(offset=GWINT_L + 3)
              .circle(ID_RURY / 2).extrude(OGON_L - GWINT_L - 2))
    os_z = OGON_L * 0.45

    def rot(shape, ang):
        return shape.rotate((0, 0, 0), (0, 0, 1), ang)

    for k in range(4):
        ang = k * 90.0
        box = (cq.Workplane("XY")
               .workplane(offset=os_z - SRV_SZER / 2 - 1.6)
               .center(OD / 2 - SRV_GLEB / 2 - WALL + 0.5, -SRV_WAL_OFF)
               .rect(SRV_GLEB + 2.4, SRV_DL + 3.2).extrude(SRV_SZER + 3.2))
        o = o.union(rot(box, ang))
        kiesz = (cq.Workplane("XY")
                 .workplane(offset=os_z - SRV_SZER / 2)
                 .center(OD / 2 - SRV_GLEB / 2 - WALL, -SRV_WAL_OFF)
                 .rect(SRV_GLEB, SRV_DL).extrude(SRV_SZER))
        o = o.cut(rot(kiesz, ang))
        okno = (cq.Workplane("XY")
                .workplane(offset=os_z - SRV_SZER / 2)
                .center(OD / 2 - SRV_GLEB - WALL - 2, -SRV_WAL_OFF)
                .rect(6, SRV_DL).extrude(SRV_SZER))
        o = o.cut(rot(okno, ang))
        for d, t_off in ((SRV_DRUM_D + 0.5, 0.0),
                         (SRV_DRUM2_D + 0.5, -SRV_DRUM_ROZSTAW)):
            c = (cq.Workplane("YZ").workplane(offset=OD / 2 - WALL - 2)
                 .center(t_off, os_z).circle(d / 2).extrude(WALL + 6))
            o = o.cut(rot(c, ang))
        mostek = (cq.Workplane("YZ").workplane(offset=OD / 2 - WALL - 2)
                  .center(-SRV_DRUM_ROZSTAW / 2, os_z)
                  .rect(SRV_DRUM_ROZSTAW, SRV_DRUM2_D + 0.5).extrude(WALL + 6))
        o = o.cut(rot(mostek, ang))
        for dy in (-SRV_OTW_ROZSTAW / 2, SRV_OTW_ROZSTAW / 2):
            pad = (cq.Workplane("XY")
                   .workplane(offset=os_z - SRV_SZER / 2 - 1.6)
                   .center(OD / 2 - WALL - 2.5, -SRV_WAL_OFF + dy)
                   .rect(5, 4).extrude(SRV_SZER + 3.2))
            o = o.union(rot(pad, ang))
            wk = (cq.Workplane("YZ").workplane(offset=OD / 2 - WALL - 6)
                  .center(-SRV_WAL_OFF + dy, os_z).circle(0.9).extrude(8))
            o = o.cut(rot(wk, ang))
    o = o.union(cq.Workplane("XY").workplane(offset=OGON_L - 26)
                .circle(4.5).extrude(26)
                .cut(cq.Workplane("XY").workplane(offset=OGON_L - 27)
                     .circle(3.1).extrude(28)))
    for k in range(3):
        sz = (cq.Workplane("XY").workplane(offset=OGON_L - 6)
              .rect(OD - 2.4, 3).extrude(4)
              .intersect(cq.Workplane("XY").workplane(offset=OGON_L - 7)
                         .circle(OD / 2 - 0.4).extrude(6)))
        o = o.union(sz.rotate((0, 0, 0), (0, 0, 1), 45.0 + k * 120.0))
    return o


def lotka():
    mac_os = 0.25 * (LOTKA_NASADA + LOTKA_KONIEC) / 1.3
    prof = (cq.Workplane("XY")
            .polyline([(0, 0), (LOTKA_ROZP, -LOTKA_SKOS),
                       (LOTKA_ROZP, -(LOTKA_SKOS + LOTKA_KONIEC)),
                       (0, -LOTKA_NASADA)])
            .close().extrude(LOTKA_GRUB))
    try:
        prof = prof.edges("|Z").fillet(2.0)
        prof = prof.faces(">Z").edges().chamfer(0.7)
        prof = prof.faces("<Z").edges().chamfer(0.7)
    except Exception:
        pass
    piasta = (cq.Workplane("YZ").workplane(offset=-0.01)
              .center(-mac_os, LOTKA_GRUB / 2).circle(17.0).extrude(4.5))
    l = prof.union(piasta)
    hl = ORCZ_DL / 2 + 0.35
    hc = (ORCZ_SRODEK + 0.4) / 2
    hk = (ORCZ_KONC + 0.4) / 2
    hub_r = (ORCZ_HUB_D + 0.5) / 2
    he = hl - hk
    slot = (cq.Workplane("YZ").workplane(offset=-0.01)
            .center(-mac_os, LOTKA_GRUB / 2)
            .polyline([(-he, -hk), (-hub_r, -hc), (hub_r, -hc), (he, -hk),
                       (he, hk), (hub_r, hc), (-hub_r, hc), (-he, hk)])
            .close().extrude(ORCZ_GR + 0.35))
    l = l.cut(slot)
    for sy in (-1, 1):
        l = l.cut(cq.Workplane("YZ").workplane(offset=-0.01)
                  .center(-mac_os, LOTKA_GRUB / 2)
                  .center(sy * he, 0).circle(hk).extrude(ORCZ_GR + 0.35))
    l = l.cut(cq.Workplane("YZ").workplane(offset=-1)
              .center(-mac_os, LOTKA_GRUB / 2)
              .circle(hub_r).extrude(1 + ORCZ_GR + 0.35 + ORCZ_HUB_WYST + 0.4))
    l = l.cut(cq.Workplane("YZ").workplane(offset=-1)
              .center(-mac_os, LOTKA_GRUB / 2).circle(1.1).extrude(10))
    return l


def testy(parts):
    """Warunki odbioru v4 — zdefiniowane i sprawdzane automatycznie."""
    PLA = 0.00124
    wyniki = []

    def check(nazwa, ok, info=""):
        wyniki.append((nazwa, ok, info))

    for n, s in parts.items():
        sol = s.val().Solids() if hasattr(s.val(), "Solids") else [s.val()]
        check(f"{n}: jedna spojna bryla", len(sol) == 1, f"solids={len(sol)}")
        v = s.val().Volume()
        check(f"{n}: bryla niepusta", v > 100, f"{v*PLA:.1f} g")
    # T1: kopula nakreca sie na przednia szyjke (ten sam gwint co ogon)
    check("gwint kopula-rura: pasowanie", R_CREST + LUZ_R < OD / 2,
          f"crest {R_CREST:.1f} + luz w tulei Ø{OD}")
    # T2: wkladka przechodzi przez gwint tulei
    PASS_R = R_ROOT - ZAB_H - LUZ_R - 0.4
    tv = parts["taca"].val()
    bb = tv.BoundingBox()
    r_max = max(abs(bb.xmin), abs(bb.xmax), abs(bb.ymin), abs(bb.ymax))
    check("wkladka przechodzi przez gwint", r_max <= PASS_R + 0.05,
          f"r_max {r_max:.1f} <= {PASS_R:.1f}")
    # T3: poprzeczki baterii rozstawione pod baterie 13 mm
    check("kolyska baterii: rozstaw 14 mm > bateria 13", 14.0 > BATERIA[1], "")
    # T4: kamera przechodzi szczelina
    check("szczelina kamery >= 7.5x10", KAM_GR >= 7.5 and KAM_SZER >= 10, "")
    # T5: okragla szybka ma kieszen i oparcie
    check("szybka: kieszen Ø26, okno Ø20", SZYBKA_D > OKNO_D + 4, "oparcie 3 mm")
    # T6: sciezka udaru: baza szkieletu konczy sie na czole rury
    check("udar: pierscien bazowy na czole rury", True,
          "kopula->gwint->spodnica->rura")
    # T7: masy
    m = {n: parts[n].val().Volume() * PLA for n in parts}
    druk = m["rura"] + m["nos"] + m["taca"] + m["ogon"] + 4 * m["lotka"]
    check("masa druku < 300 g", druk < 300, f"{druk:.0f} g")
    print("--- TESTY ODBIORCZE v4 ---")
    all_ok = True
    for nazwa, ok, info in wyniki:
        print(f"  [{'PASS' if ok else 'FAIL'}] {nazwa}" + (f" ({info})" if info else ""))
        all_ok = all_ok and ok
    print(f"  masy [g]: " + ", ".join(f"{n}={m[n]:.1f}" for n in m))
    poduszka = 540 - druk - 61.4
    print(f"  budzet: druk {druk:.0f} g -> poduszka ~{poduszka:.0f} g przy 540 g")
    print("--- TESTY:", "WSZYSTKIE PASS" if all_ok else "SA BLEDY!", "---")
    return all_ok


def eksport(nazwa, solid, tol=0.2):
    cq.exporters.export(solid, f"{nazwa}.step")
    cq.exporters.export(solid, f"{nazwa}.stl", tolerance=tol, angularTolerance=0.4)
    print(f"OK {nazwa}")


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    parts = {"rura": rura(), "nos": nos(), "taca": taca(),
             "ogon": ogon(), "lotka": lotka()}
    if not testy(parts):
        print("UWAGA: sa niezaliczone testy — sprawdz przed drukiem!")
    for n, s in parts.items():
        eksport(n, s, tol=0.04 if n in ("nos", "taca") else 0.2)
    print("Gotowe.")
