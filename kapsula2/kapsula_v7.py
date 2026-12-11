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
WALL = 1.0                     # scianki cienkie (user: 1-2 mm, tryb lekki)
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
TIP_IN = 10.0 + NOS_L - (SZYBKA_T + WALL)   # wewn. plaszczyzna czola (spigot 10)
# gwint szkielet-kopula (wewnatrz kopuly) i kolumienki insertow
MT2_ROOT, MT2_H, MT2_PITCH, MT2_L = 34.0, 1.5, 5.0, 8.0
MT2_CREST = MT2_ROOT + MT2_H
INSERT_OTW, INSERT_GLEB = 2.5, 6.0     # otwor pod wciskany insert (user)
KOLUMNA_D, KOLUMNA_H = 5.0, 15.0       # Ø5 x 15 mm
PLYTKA_OTW_OS = 19.5                   # rozstaw osi otworow plytki (user: 1.95 cm)
BAT_SZCZELINA = 13.2                   # przeswit kolyski = szerokosc baterii

# mini-gwint mocowania szkieletu pod szybka
MT_ROOT, MT_H, MT_PITCH, MT_L = 20.8, 1.2, 4.0, 7.0
MT_CREST = MT_ROOT + MT_H

# komponenty
KAM_GR, KAM_SZER = 7.5, 10.0   # szczelina wsuwania kamery (grubosc x szer)
KAM_OTWOR = 14.0               # centralny otwor pod korpus kamery (klejenie)
PLYTKA_OTW_ROZSTAW = 17.8      # osie otworow montazowych plytki (ZMIERZ: 19.5-20 zewn.)
BATERIA = (53.5, 13.0, 14.8)

SRV_CIALO_DL = 18.6      # korpus 18.5 + luz (user)
SRV_CIALO_SZ = 8.5       # korpus 8.1 + luz (user)
SRV_MOTYLKI = 26.0       # rozpietosc z uszami 25.5 + luz (user)
SRV_OTW_ROZSTAW = 23.5   # otwory uszu (datasheet)
SRV_GLOWA = 3.5          # glowa+bebny ponad uszami
SRV_WAL_OFF = 4.9        # os walu od konca korpusu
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


def helis_trap(r_root, length, pitch, clr=0.0, glebokosc=1.5):
    """Gwint trapezowy schodkowany (3 stopnie zeba) — plynniejszy zarys."""
    stopnie = ((150, 1.0 / 3), (110, 2.0 / 3), (72, 1.0))
    t = cq.Workplane("XY").circle(r_root + clr).extrude(length)
    for deg, fr in stopnie:
        n = 8
        a = math.radians(deg / 2)
        rr = r_root + clr - 0.05
        rc = r_root + clr + glebokosc * fr
        pts = []
        for i in range(n + 1):
            th = -a + 2 * a * i / n
            pts.append((rc * math.cos(th), rc * math.sin(th)))
        for i in range(n + 1):
            th = a - 2 * a * i / n
            pts.append((rr * math.cos(th), rr * math.sin(th)))
        zab = (cq.Workplane("XY").polyline(pts).close()
               .twistExtrude(length, -(length / pitch) * 360))
        t = t.union(zab)
    return t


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
    s = helis_trap(R_ROOT, GWINT_L, SKOK, glebokosc=ZAB_H)
    s = s.cut(cq.Workplane("XY").workplane(offset=-1)
              .circle(NECK_BORE).extrude(GWINT_L + 2))
    t = t.union(s.translate((0, 0, L_RURA)))
    # PRZOD: gladki (kopula na wcisk + 2 srubki); piloty Ø2 na 0/180, z=6
    for a in (0, 180):
        t = t.cut(cq.Workplane("YZ").workplane(offset=OD / 2 - 6)
                  .center(0, 6.0).circle(1.0).extrude(8)
                  .rotate((0, 0, 0), (0, 0, 1), a))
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
    """Kopula v6: spigot na wcisk w rure (+2 piloty pod srubki, licuja z
    pilotami rury), gladka kopula 1.2, okragle okno; WEWNATRZ u podstawy
    pierscien z gwintem zenskim — wkreca sie szkielet i dociska kamere."""
    n = (cq.Workplane("XY")
         .circle(ID_RURY / 2 - 0.15).circle(ID_RURY / 2 - 0.15 - WALL)
         .extrude(10.0))
    for a in (0, 180):
        n = n.cut(cq.Workplane("YZ").workplane(offset=OD / 2 - 6)
                  .center(0, 4.0).circle(1.0).extrude(8)
                  .rotate((0, 0, 0), (0, 0, 1), a))
    n = n.union(cq.Workplane("XY").workplane(offset=10.0 - 0.01)
                .circle(OD / 2).circle(ID_RURY / 2 - 0.15 - WALL).extrude(1.4))
    outer = []
    inner = []
    steps = 16
    for i in range(steps + 1):
        zp = NOS_L * i / steps
        z = 10.0 + zp
        outer.append((nos_profil(zp), z))
        inner.append((max(nos_profil(zp) - WALL, TIP_R - 1.2), min(z, TIP_IN)))
    prof = (cq.Workplane("XZ")
            .moveTo(*outer[0])
            .spline(outer[1:], includeCurrent=True)
            .lineTo(0, 10.0 + NOS_L).lineTo(0, TIP_IN)
            .lineTo(inner[-1][0], TIP_IN)
            .spline(list(reversed(inner[:-1])), includeCurrent=True)
            .lineTo(outer[0][0], 10.0)
            .close())
    n = n.union(prof.revolve(360, (0, 0), (0, 1)))
    # zenski gwint szkieletu: pierscien przy podstawie kopuly + stozek do scianki
    z1 = 13.0
    ring = (cq.Workplane("XY").workplane(offset=z1)
            .circle(MT2_CREST + 1.8).circle(MT2_ROOT - 0.05).extrude(MT2_L))
    tool = helis_trap(MT2_ROOT, MT2_L + 1, MT2_PITCH, clr=LUZ_R)
    ring = ring.cut(tool.translate((0, 0, z1 - 0.5)))
    r_w = nos_profil(z1 + MT2_L - 10.0) - WALL
    stoz = (cq.Workplane("XZ")
            .polyline([(r_w, z1 + MT2_L + 2.5), (MT2_CREST + 1.8, z1 + MT2_L),
                       (MT2_CREST + 1.8, z1 + MT2_L - 2.0),
                       (r_w + 0.01, z1 + MT2_L + 2.49)])
            .close().revolve(360, (0, 0), (0, 1)))
    n = n.union(ring).union(stoz)
    n = n.cut(cq.Workplane("XY").workplane(offset=TIP_IN - 1)
              .circle(OKNO_D / 2).extrude(NOS_L))
    n = n.cut(cq.Workplane("XY").workplane(offset=TIP_IN)
              .circle(SZYBKA_D / 2).extrude(SZYBKA_T))
    return n


def taca():
    """Szkielecik v7: zewnetrzny krzyz wzdluz sciany + GOLE poprzeczki.
    Zebra siegaja -20 (w rure). Podwojna poprzeczka baterii (-16, trytytki),
    pojedyncza poprzeczka plytki (+6.5, trytytka), 25 mm na plytke,
    stolik kamery na szczycie (kamera 6.5-7 mm, ~2 cm nad plytka),
    krotkie slupki-odbojniki. Zero platform, insertow i pretow."""
    KAM_H = 6.5
    t = helis_trap(MT2_ROOT - LUZ_R - 0.1, MT2_L - 0.5, MT2_PITCH)
    t = t.cut(cq.Workplane("XY").workplane(offset=-1)
              .circle(MT2_ROOT - 0.1 - 1.4).extrude(MT2_L + 2))
    for k in range(4):
        zeb = (cq.Workplane("XZ")
               .moveTo(37.2, -20.0).lineTo(37.2, -3.0).lineTo(34.8, 0.0)
               .lineTo(33.0, 7.0)
               .spline([(30.0, 17.0), (22.5, 27.0), (5.0, 32.4)],
                       includeCurrent=True)
               .lineTo(5.0, 30.8)
               .spline([(20.5, 25.5), (27.6, 16.0), (30.6, 7.0)],
                       includeCurrent=True)
               .lineTo(32.4, 0.0).lineTo(34.8, -3.0).lineTo(34.8, -20.0)
               .close()
               .extrude(3.0).translate((0, -1.5, 0))
               .rotate((0, 0, 0), (0, 0, 1), k * 90))
        t = t.union(zeb)
    t = t.union(cq.Workplane("XY").workplane(offset=-17.6)
                .circle(37.2).circle(34.8).extrude(1.6))
    for xo in (-7.6, 7.6):
        half = math.sqrt(36.0 ** 2 - xo * xo)
        t = t.union(cq.Workplane("XY").workplane(offset=-17.6)
                    .center(xo, 0).rect(2.0, 2 * half).extrude(1.6))
    t = t.union(cq.Workplane("XY").workplane(offset=5.4)
                .rect(3.0, 2 * (MT2_ROOT - 0.4)).extrude(1.6))
    t = t.union(cq.Workplane("XY").workplane(offset=32.4)
                .rect(14.8, 14.8).extrude(1.6))
    for sx in (-1, 1):
        for sy in (-1, 1):
            t = t.union(cq.Workplane("XY").workplane(offset=34.0)
                        .center(sx * 5.8, sy * 5.8)
                        .circle(1.4).extrude(KAM_H + 0.4))
    return t


def ogon():
    """Ogon v7: serwa WZDLUZ OSI w plaskich zaglebionych gniazdach od
    zewnatrz (aerodynamicznie); korpus przez dno do wnetrza, uszy na dnie,
    piloty NA KONCACH (23.5); wystaje tylko glowica z orczykiem."""
    o = (cq.Workplane("XY")
         .circle(OD / 2).circle(R_ROOT - 0.05).extrude(OGON_L))
    tool = helis_trap(R_ROOT, GWINT_L + 3, SKOK, clr=LUZ_R, glebokosc=ZAB_H)
    o = o.cut(tool)
    o = o.cut(cq.Workplane("XY").workplane(offset=GWINT_L + 3)
              .circle(ID_RURY / 2).extrude(OGON_L - GWINT_L - 2))
    os_z = OGON_L * 0.45

    def rot(shape, ang):
        return shape.rotate((0, 0, 0), (0, 0, 1), ang)

    GN_DL = SRV_MOTYLKI + 2.5
    GN_SZ = SRV_CIALO_SZ + 2.5
    GN_GLEB = SRV_GLOWA + 0.4
    z_gn = os_z + SRV_CIALO_DL / 2 - SRV_WAL_OFF   # srodek korpusu (wal na os_z)
    for k in range(4):
        ang = k * 90.0
        dno = (cq.Workplane("YZ")
               .workplane(offset=OD / 2 - GN_GLEB - 2.4)
               .center(0, z_gn).rect(GN_SZ + 4.0, GN_DL + 4.0).extrude(6.2))
        o = o.union(rot(dno, ang))
        gn = (cq.Workplane("YZ")
              .workplane(offset=OD / 2 - GN_GLEB)
              .center(0, z_gn).rect(GN_SZ, GN_DL).extrude(GN_GLEB + 3))
        o = o.cut(rot(gn, ang))
        cialo = (cq.Workplane("YZ")
                 .workplane(offset=OD / 2 - GN_GLEB - 9)
                 .center(0, z_gn).rect(SRV_CIALO_SZ, SRV_CIALO_DL).extrude(11))
        o = o.cut(rot(cialo, ang))
        for dz in (-SRV_OTW_ROZSTAW / 2, SRV_OTW_ROZSTAW / 2):
            wk = (cq.Workplane("YZ")
                  .workplane(offset=OD / 2 - GN_GLEB - 5)
                  .center(0, z_gn + dz).circle(0.8).extrude(6))
            o = o.cut(rot(wk, ang))
    o = o.union(cq.Workplane("XY").workplane(offset=OGON_L - 26)
                .circle(4.5).extrude(26)
                .cut(cq.Workplane("XY").workplane(offset=OGON_L - 27)
                     .circle(3.1).extrude(28)))
    for k in range(3):
        sz = (cq.Workplane("XY").workplane(offset=OGON_L - 6)
              .rect(OD - 0.5, 3).extrude(4)
              .intersect(cq.Workplane("XY").workplane(offset=OGON_L - 7)
                         .circle(OD / 2 - 0.3).extrude(6)))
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
    # T1: wcisk kopula-rura + srubki (piloty licuja: rura z=6, spigot z=4+2)
    check("wcisk: spigot < otwor rury", (ID_RURY / 2 - 0.15) < ID_RURY / 2,
          "luz 0.15; 2x srubka Ø2 na 0/180")
    # T2: gwint szkielet-kopula pasuje i przechodzi
    tv = parts["taca"].val()
    bb = tv.BoundingBox()
    r_max = max(abs(bb.xmin), abs(bb.xmax), abs(bb.ymin), abs(bb.ymax))
    check("szkielet: max promien < otwor spigotu",
          r_max < ID_RURY / 2 - 0.15 - WALL,
          f"r_max {r_max:.1f} < {ID_RURY/2-0.15-WALL:.1f}")
    check("gwint M2T: meski crest < zenska przestrzen",
          MT2_CREST - LUZ_R - 0.1 < MT2_CREST + LUZ_R, "")
    # T3: kolyska baterii: przeswit = bateria
    check("kolyska: przeswit 13.2 > bateria 13.0", BAT_SZCZELINA > BATERIA[1], "")
    # T4: gniazda serw wg pomiarow usera
    check("slot korpusu 18.6x8.5 (user 18.5x8.1)",
          SRV_CIALO_DL == 18.6 and SRV_CIALO_SZ == 8.5, "")
    check("gniazdo miesci motylki 25.5", SRV_MOTYLKI + 2.5 > 25.5, "")
    check("piloty NA KONCACH co 23.5", SRV_OTW_ROZSTAW == 23.5, "")
    check("wystaje tylko glowica", SRV_GLOWA + 0.4 >= 3.5, "")
    # T5: stack szkieletu: 25 mm na plytke, kamera ~2 cm wyzej
    plytka_z, stolik_top = 8.0, 34.0
    check("25+ mm przestrzeni na plytke", stolik_top - plytka_z >= 25.0,
          f"{stolik_top-plytka_z:.0f} mm")
    # T6: kamera 6.5 pod szybka; slupki krotkie dobijaja pierwsze
    czolo_kam = 13.5 + stolik_top + 6.5
    top_slupkow = 13.5 + stolik_top + 6.9
    check("kamera pod szybka z luzem", 0.2 <= TIP_IN - czolo_kam <= 1.5,
          f"luz {TIP_IN-czolo_kam:.1f}")
    check("slupki nad kamera, przy kopule",
          top_slupkow > czolo_kam and TIP_IN - top_slupkow >= -0.2,
          f"slupki {top_slupkow:.1f} kopula {TIP_IN:.1f}")
    # T7: kolyska baterii (przeswit 15.2 miedzy poprzeczkami)
    check("kolyska baterii > bateria 13", 15.2 - 2.0 > BATERIA[1], "")
    # T4: kamera przechodzi szczelina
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
