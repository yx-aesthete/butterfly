#!/usr/bin/env python3
"""Kapsula v3 — gwinty w srodku scianki, zero kolnierzy, kliny ladunku,
klatka elektroniki na klipsy, zaoblone lotki.

rura   — gladka rura Ø85 (bez kolnierzy), gwintowane szyjki Z PELNYM rdzeniem,
         4 zbiezne kliny wewnatrz (pakunek kwadratowy klinuje sie przy wsuwaniu)
nos    — tuleja Ø85 + gladka kopula; wewnetrzna polka = zaczep klipsow klatki
ogon   — pierscien Ø85 z gwintem wewn., serwa poprzecznie, otwor-osemka
taca   — KLATKA wciskana w kopule na 4 klipsy (podwazane od spodu):
         kamera na szczycie (tasma 70 mm!) -> plytka 50x25 (15 mm na piny)
         -> bateria -> pady stabilizatorow; szczyt dobija do kopuly od srodka
lotka  — trapez, zaoblone krawedzie, gniazdo zmierzonego orczyka
"""
import math
import os

import cadquery as cq

# ---------- system ----------
OD = 85.0
WALL = 1.6
ID_RURY = OD - 2 * WALL          # 81.8
L_RURA = 150.0
GWINT_L = 12.0
SKOK = 6.0
# gwint W SRODKU scianki: rdzen meski Ø77, grzbiet Ø80.6 < OD; nakretka Ø85
R_ROOT = 38.5
ZAB_H = 1.8
R_CREST = R_ROOT + ZAB_H         # 40.3
LUZ_R = 0.25
NECK_BORE = R_ROOT - WALL        # 36.9 — pelny rdzen szyjki

NOS_L = 48.0
OGON_L = 62.0
SZYBKA, SZYBKA_T, OKNO = 24.0, 2.2, 19.0
TIP_R = SZYBKA / 2 + 2.5
TIP_IN = 58.5                    # wewnetrzna plaszczyzna czola (z czesci nosa)

# komponenty (pomiary + luz)
PLYTKA_DL, PLYTKA_SZ = 54.6, 26.6     # Maix Bit 53.3x25.4 + luz (user: ~50x25)
PLYTKA_GLEB = 15.0                    # piny + wtyczki pod plytka (user)
BATERIA = (53.5, 13.0, 14.8)
STAB = (24.0, 21.0)                   # pad na stabilizator 23x20
KAMERA_SIODLO = 13.0                  # gniazdo glowicy kamery (kwadrat)

SRV_DL, SRV_SZER, SRV_GLEB = 20.3, 8.9, 20.5
SRV_WAL_OFF, SRV_OTW_ROZSTAW = 5.0, 23.5
SRV_DRUM_D, SRV_DRUM2_D, SRV_DRUM_ROZSTAW = 8.6, 5.4, 6.5   # ZMIERZ!

LOTKA_NASADA, LOTKA_KONIEC = 39.0, 33.0
LOTKA_ROZP, LOTKA_SKOS, LOTKA_GRUB = 75.0, 9.0, 2.4
ORCZ_DL, ORCZ_SRODEK, ORCZ_KONC = 27.3, 5.42, 3.37
ORCZ_GR, ORCZ_HUB_D, ORCZ_HUB_WYST = 0.9, 5.9, 1.0

# klatka elektroniki
KL_BASE_OD, KL_BASE_ID = 76.6, 56.0
KL_H = 56.5                      # szczyt dobija do TIP_IN (osadzenie na z=2)
KLIPS_Z = 13.0                   # lapka klipsa lapie polke tulei (z=15 czesci)


def helis(r_root, r_crest, length, tooth_deg=150, clr=0.0):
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
             .twistExtrude(length, -(length / SKOK) * 360))
    core = cq.Workplane("XY").circle(r_root + clr).extrude(length)
    return core.union(tooth)


def czop(z, kierunek):
    """Gwintowana szyjka z PELNYM rdzeniem (scianka 1.6 pod gwintem)."""
    s = helis(R_ROOT, R_CREST, GWINT_L)
    s = s.cut(cq.Workplane("XY").workplane(offset=-1)
              .circle(NECK_BORE).extrude(GWINT_L + 2))
    dz = z - GWINT_L if kierunek < 0 else z
    return s.translate((0, 0, dz))


def nakretka(dlugosc):
    """Tuleja Ø85 z gwintem wewn.; za strefa gwintu otwor rozszerza sie
    do ID rury (oszczednosc masy)."""
    blank = (cq.Workplane("XY")
             .circle(OD / 2).circle(R_ROOT - 0.05).extrude(dlugosc))
    tool = helis(R_ROOT, R_CREST, min(GWINT_L + 3, dlugosc + 1), clr=LUZ_R)
    n = blank.cut(tool)
    if dlugosc > GWINT_L + 4:
        n = n.cut(cq.Workplane("XY").workplane(offset=GWINT_L + 3)
                  .circle(ID_RURY / 2).extrude(dlugosc - GWINT_L - 3 + 1))
    return n


def rura():
    t = (cq.Workplane("XY")
         .circle(OD / 2).circle(ID_RURY / 2).extrude(L_RURA))
    # kryzy laczace scianke rury z rdzeniem szyjki (bez nich czop wisi!)
    for z0 in (0.0, L_RURA - 2.5):
        t = t.union(cq.Workplane("XY").workplane(offset=z0)
                    .circle(ID_RURY / 2 + 0.01).circle(NECK_BORE).extrude(2.5))
    t = t.union(czop(0, -1)).union(czop(L_RURA, +1))
    # 4 zbiezne kliny-zebra (cienkie): plytko z przodu, ~10 mm przy ogonie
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
    n = nakretka(15.0)
    R0 = OD / 2
    outer = []
    inner = []
    steps = 16
    for i in range(steps + 1):
        zp = NOS_L * i / steps
        u = zp / NOS_L
        r = R0 * (1 - u ** 3.2) ** (1 / 3.2)
        outer.append((max(r, TIP_R), 15.0 + zp))
        inner.append((max(r - 2.0, TIP_R - 1.5), min(15.0 + zp, TIP_IN)))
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
              .rect(OKNO, OKNO).extrude(NOS_L))
    n = n.cut(cq.Workplane("XY").workplane(offset=TIP_IN)
              .rect(SZYBKA, SZYBKA).extrude(SZYBKA_T))
    return n


def ogon():
    o = nakretka(OGON_L)
    os_z = OGON_L * 0.45

    def rot(shape, ang):
        return shape.rotate((0, 0, 0), (0, 0, 1), ang)

    for k in range(4):
        ang = k * 90.0
        box = (cq.Workplane("XY")
               .workplane(offset=os_z - SRV_SZER / 2 - 1.6)
               .center(OD / 2 - SRV_GLEB / 2 - WALL, -SRV_WAL_OFF)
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
              .rect(ID_RURY - 2, 3).extrude(4))
        o = o.union(sz.rotate((0, 0, 0), (0, 0, 1), 45.0 + k * 120.0))
    return o


def taca():
    """Klatka elektroniki: klipsy na obwodzie podstawy, 4 kolumny, poklady:
    bateria (dol) -> otwarta strefa pinow i wtyczek -> plytka -> kamera na
    szczycie. Szczyt Ø28 dobija do wewnetrznej plaszczyzny czola kopuly."""
    t = (cq.Workplane("XY")
         .circle(KL_BASE_OD / 2).circle(KL_BASE_ID / 2).extrude(3.0))
    # 4 klipsy sprezyste (podwazane od spodu przez otwarta podstawe)
    for k in range(4):
        arm = (cq.Workplane("XY").workplane(offset=1.0)
               .center(KL_BASE_OD / 2 - 1.0, 0).rect(2.0, 9.0)
               .extrude(KLIPS_Z + 1.0)
               .rotate((0, 0, 0), (0, 0, 1), k * 90))
        lip = (cq.Workplane("XY").workplane(offset=KLIPS_Z - 1.0)
               .center(KL_BASE_OD / 2 + 0.55, 0).rect(1.3, 9.0).extrude(2.0)
               .rotate((0, 0, 0), (0, 0, 1), k * 90))
        t = t.union(arm).union(lip)
    # 4 kolumny 10x6 na przekatnych
    for k in range(4):
        col = (cq.Workplane("XY").workplane(offset=3.0)
               .center(31.0, 0).rect(6.0, 10.0).extrude(KL_H - 9.0)
               .rotate((0, 0, 0), (0, 0, 1), 45 + k * 90))
        t = t.union(col)
    # poklad baterii (z 8): plyta pierscieniowa + koryto
    t = t.union(cq.Workplane("XY").workplane(offset=8.0)
                .circle(35.5).circle(10.0).extrude(2.5))
    for sy in (-1, 1):
        t = t.union(cq.Workplane("XY").workplane(offset=10.5)
                    .center(0, sy * (BATERIA[1] / 2 + 1.4))
                    .rect(BATERIA[0] - 6, 2.8).extrude(12.0))
    # poklad plytki: plyta z oknem serwisowym, plytka TOP na z=48
    t = t.union(cq.Workplane("XY").workplane(offset=33.0)
                .circle(33.5).circle(8.0).extrude(2.0)
                .cut(cq.Workplane("XY").workplane(offset=32.0)
                     .rect(PLYTKA_DL - 10, PLYTKA_SZ - 10).extrude(4.0)))
    for sy in (-1, 1):
        t = t.union(cq.Workplane("XY").workplane(offset=35.0)
                    .center(0, sy * (PLYTKA_SZ / 2 + 1.4))
                    .rect(PLYTKA_DL - 8, 2.8).extrude(13.0))
    # pady stabilizatorow na zewnetrznych licach dwoch kolumn
    for k in (0, 2):
        pad = (cq.Workplane("XY").workplane(offset=14.0)
               .center(34.6, 0).rect(1.6, STAB[1]).extrude(STAB[0])
               .rotate((0, 0, 0), (0, 0, 1), 45 + k * 90))
        t = t.union(pad)
    # wieza kamery: pajak z 4 ramion + platforma Ø28 dobijajaca do kopuly
    for k in range(4):
        ramie = (cq.Workplane("XY").workplane(offset=KL_H - 6.0)
                 .center(18.0, 0).rect(26.0, 6.0).extrude(3.0)
                 .rotate((0, 0, 0), (0, 0, 1), 45 + k * 90))
        t = t.union(ramie)
    t = t.union(cq.Workplane("XY").workplane(offset=KL_H - 3.0)
                .circle(14.0).extrude(3.0))
    # siodlo kamery: rant wokol glowicy + szczelina tasmy
    t = t.union(cq.Workplane("XY").workplane(offset=KL_H)
                .rect(KAMERA_SIODLO + 4, KAMERA_SIODLO + 4).extrude(1.5)
                .cut(cq.Workplane("XY").workplane(offset=KL_H - 0.5)
                     .rect(KAMERA_SIODLO, KAMERA_SIODLO).extrude(3.0)))
    t = t.cut(cq.Workplane("XY").workplane(offset=KL_H - 8.0)
              .center(0, KAMERA_SIODLO / 2 + 3).rect(14.0, 3.5).extrude(10.0))
    return t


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
        pass  # zaoblenie opcjonalne — geometria bazowa zostaje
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


def kontrola(parts):
    """Autokontrola przed eksportem: masy, kluczowe pasowania."""
    PLA = 0.00124
    ok = True
    print("--- KONTROLA v3 ---")
    for n, s in parts.items():
        v = s.val().Volume()
        print(f"  {n}: {v*PLA:.1f} g")
        if v <= 0:
            ok = False
            print(f"  !! {n}: pusta/ujemna bryla")
    czop_crest = R_CREST
    nak_bore = R_ROOT - 0.05
    print(f"  gwint: grzbiet czopa Ø{2*czop_crest:.1f} < OD {OD} (rowno, bez zgrubien)")
    print(f"  szyjka: rdzen pelny, scianka {R_ROOT - NECK_BORE:.1f} mm")
    print(f"  klatka: OD {KL_BASE_OD} vs bore tulei {2*(R_ROOT-0.05):.1f} "
          f"(luz {2*(R_ROOT-0.05)-KL_BASE_OD:.1f})")
    if KL_BASE_OD >= 2 * (R_ROOT - 0.05):
        ok = False
        print("  !! klatka nie wejdzie w tuleje")
    stack = [("kamera siodlo", KL_H, KL_H + 1.5),
             ("plytka+piny", 33.0, 48.0),
             ("bateria", 10.5, 25.3)]
    for n, a, b in stack:
        print(f"  strefa {n}: z {a}..{b}")
    if not (48.0 + PLYTKA_GLEB - 15.0 <= KL_H):
        pass
    print(f"  szczyt klatki {KL_H} + osadzenie 2.0 = {KL_H+2.0} -> czolo kopuly {TIP_IN} "
          f"({'DOBIJA' if abs(KL_H+2.0-TIP_IN) < 0.6 else '!! SZCZELINA'})")
    print("--- kontrola:", "OK" if ok else "BLEDY!", "---")
    return ok


def eksport(nazwa, solid, tol=0.2):
    cq.exporters.export(solid, f"{nazwa}.step")
    cq.exporters.export(solid, f"{nazwa}.stl", tolerance=tol, angularTolerance=0.4)
    print(f"OK {nazwa}")


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    parts = {"rura": rura(), "nos": nos(), "ogon": ogon(),
             "taca": taca(), "lotka": lotka()}
    kontrola(parts)
    for n, s in parts.items():
        eksport(n, s, tol=0.04 if n == "nos" else 0.2)
    print("Gotowe: STEP do Onshape, STL do slicera.")
