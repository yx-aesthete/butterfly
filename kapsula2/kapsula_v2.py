#!/usr/bin/env python3
"""Kapsula v2 — architektura serwisowa (STEP + STL, edytowalne w Onshape).

rura      — gladka rura, gwinty zewnetrzne z przodu i z tylu + kolnierze-ograniczniki
szkielet  — wewnetrzny szkielet wsuwany od przodu (taca elektroniki + loze ladunku)
nos       — odkrecana kopulka: kieszen na plaska szybke 24x24, okno kamery
ogon      — odkrecany pierscien: 4 kieszenie serw, waly orczykow, tuleja anteny
lotka     — trapez z piasta na orczyk (drukowac x4)

Gwint: trapezowy drukowalny, skok 6 mm (2 obroty na zlacze), twistExtrude.
Wymiary systemowe: wariant MAX udzwigu (Air 3S, ~540 g calkowite).
"""
import math
import os

import cadquery as cq

# ---------- parametry ----------
OD = 85.0
WALL = 1.6
L_RURA = 150.0
GWINT_L = 12.0
SKOK = 6.0             # skok gwintu — 2 obroty na 12 mm
ZAB_H = 1.8            # glebokosc zeba
LUZ_R = 0.25           # luz promieniowy gwintu
NOS_L = 48.0
OGON_L = 62.0
SZYBKA, SZYBKA_T, OKNO = 24.0, 2.2, 19.0

PLYTKA = (54.3, 26.4, 14.0)
BATERIA = (53.5, 13.0, 14.8)
# serwo wg datasheetu (klasa ES9051): korpus 19.74 x 8.34 x 23.25,
# os walu 4.9 mm od krawedzi dlugosci, otwory montazowe co 23.5, waga 4.1 g
SRV_DL = 20.3      # dlugosc korpusu + luz (19.74)
SRV_SZER = 8.9     # grubosc korpusu + luz (8.34)
SRV_GLEB = 20.5    # glebokosc promieniowa (korpus pod walem ~19.5 + luz)
SRV_WAL_OFF = 5.0  # przesuniecie osi walu od srodka dlugosci korpusu
SRV_OTW_ROZSTAW = 23.5
SRV_DRUM_D = 8.6     # ZMIERZ: srednica duzego bebna glowicy
SRV_DRUM2_D = 5.4    # ZMIERZ: srednica malego bebna obok
SRV_DRUM_ROZSTAW = 6.5  # ZMIERZ: rozstaw osi bebnow

LOTKA_NASADA, LOTKA_KONIEC = 39.0, 33.0
LOTKA_ROZP, LOTKA_SKOS, LOTKA_GRUB = 75.0, 9.0, 2.4
# orczyk PROSTY dwuramienny — POMIARY UZYTKOWNIKA (suwmiarka):
ORCZ_DL = 27.3      # dlugosc koncowka-koncowka (zmierz. 27.24)
ORCZ_SRODEK = 5.42  # szerokosc ramienia tuz przy piascie (zmierz.)
ORCZ_KONC = 3.37    # szerokosc na samej koncowce (zmierz.)
ORCZ_GR = 0.9       # grubosc ramion (zmierz.)
ORCZ_HUB_D = 5.9    # zewnetrzna srednica kolka piasty (zmierz. 5.89)
ORCZ_HUB_WYST = 1.0 # wystawanie kolka ponad ramiona (zmierz. 0.5-1.0)

ID_RURY = OD - 2 * WALL
R_ROOT = (OD - 5.0) / 2          # rdzen gwintu zewnetrznego
R_CREST = R_ROOT + ZAB_H


def helis(r_root, r_crest, length, tooth_deg=150, clr=0.0):
    """Rdzen + zab helikalny (twistExtrude) — zawsze poprawna bryla."""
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


def czop_zewn(z, kierunek):
    """Gwintowany czop na koncu rury (kierunek: -1 przed rura, +1 za rura)."""
    solid = helis(R_ROOT, R_CREST, GWINT_L)
    solid = solid.cut(cq.Workplane("XY").workplane(offset=-1)
                      .circle(ID_RURY / 2).extrude(GWINT_L + 2))
    dz = z - GWINT_L if kierunek < 0 else z
    return solid.translate((0, 0, dz))


def nakretka(od_zewn, dlugosc):
    """Tuleja z gwintem wewnetrznym pasujacym na czop."""
    blank = (cq.Workplane("XY")
             .circle(od_zewn / 2).circle(R_ROOT - 0.05)
             .extrude(dlugosc))
    tool = helis(R_ROOT, R_CREST, min(GWINT_L + 3, dlugosc + 1), clr=LUZ_R)
    return blank.cut(tool)


def rura():
    t = (cq.Workplane("XY")
         .circle(OD / 2).circle(ID_RURY / 2).extrude(L_RURA))
    for z in (0, L_RURA - 3):
        t = t.union(cq.Workplane("XY").workplane(offset=z)
                    .circle(OD / 2 + 1.2).circle(ID_RURY / 2).extrude(3))
    t = t.union(czop_zewn(0, -1)).union(czop_zewn(L_RURA, +1))
    return t


def nos():
    """Odkrecana kopulka: tuleja gwintu OD 90 (scianka nad gwintem ~3 mm),
    kopula = gladka rewolucja splajnu (superelipsoid), scianka 2 mm,
    czolo 4.5 mm z kieszenia szybki 24x24 i oknem kamery 19x19."""
    n = nakretka(90.0, 15.0)
    R0, ZB, ZT = 42.5, 15.0, 63.0        # baza kopuly i czubek (z globalne czesci)
    TIP_R, TIP_IN = SZYBKA / 2 + 2.5, 58.5
    outer = []
    inner = []
    steps = 16
    for i in range(steps + 1):
        zp = 48.0 * i / steps
        u = zp / 48.0
        r = R0 * (1 - u ** 3.2) ** (1 / 3.2)
        outer.append((max(r, TIP_R), ZB + zp))
        inner.append((max(r - 2.0, TIP_R - 1.5), min(ZB + zp, TIP_IN)))
    prof = (cq.Workplane("XZ")
            .moveTo(*outer[0])
            .spline(outer[1:], includeCurrent=True)
            .lineTo(0, ZT).lineTo(0, TIP_IN).lineTo(inner[-1][0], TIP_IN)
            .spline(list(reversed(inner[:-1])), includeCurrent=True)
            .lineTo(outer[0][0], ZB)
            .close())
    kopula = prof.revolve(360, (0, 0), (0, 1))
    n = n.union(kopula)
    n = n.cut(cq.Workplane("XY").workplane(offset=TIP_IN - 1)
              .rect(OKNO, OKNO).extrude(ZT - TIP_IN + 3))
    n = n.cut(cq.Workplane("XY").workplane(offset=TIP_IN)
              .rect(SZYBKA, SZYBKA).extrude(2.3))
    return n


def ogon():
    """Serwo poprzecznie (radialnie), zabudowane; przez scianke przechodzi
    cala glowica (duzy + maly beben) przez otwor-dziurke-od-klucza.
    Na zewnatrz tylko bebny (~1.5 mm) i orczyk. Bez popychaczy."""
    o = nakretka(OD, OGON_L)
    # pogrubienie strefy gwintu (scianka nad gwintem ~3 mm zamiast 0.45)
    o = o.union(cq.Workplane("XY").circle(45.0).circle(OD / 2 - 0.01).extrude(15.0))
    os_z = OGON_L * 0.45

    def rot(shape, ang):
        return shape.rotate((0, 0, 0), (0, 0, 1), ang)

    for k in range(4):
        ang = k * 90.0
        box_zew = (cq.Workplane("XY")
                   .workplane(offset=os_z - SRV_SZER / 2 - 1.6)
                   .center(OD / 2 - SRV_GLEB / 2 - WALL, -SRV_WAL_OFF)
                   .rect(SRV_GLEB + 2.4, SRV_DL + 3.2)
                   .extrude(SRV_SZER + 3.2))
        o = o.union(rot(box_zew, ang))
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
        # otwor "dziurka od klucza": duzy beben (os walu) + maly beben obok
        # (przesuniety stycznie ku srodkowi korpusu) + mostek miedzy nimi
        for d, t_off in ((SRV_DRUM_D + 0.5, 0.0),
                         (SRV_DRUM2_D + 0.5, -SRV_DRUM_ROZSTAW)):
            c = (cq.Workplane("YZ")
                 .workplane(offset=OD / 2 - WALL - 2)
                 .center(t_off, os_z).circle(d / 2).extrude(WALL + 6))
            o = o.cut(rot(c, ang))
        mostek = (cq.Workplane("YZ")
                  .workplane(offset=OD / 2 - WALL - 2)
                  .center(-SRV_DRUM_ROZSTAW / 2, os_z)
                  .rect(SRV_DRUM_ROZSTAW, SRV_DRUM2_D + 0.5)
                  .extrude(WALL + 6))
        o = o.cut(rot(mostek, ang))
        # piloty pod wkrety uszu (rozstaw 23.5 wzdluz stycznej)
        for dy in (-SRV_OTW_ROZSTAW / 2, SRV_OTW_ROZSTAW / 2):
            pad = (cq.Workplane("XY")
                   .workplane(offset=os_z - SRV_SZER / 2 - 1.6)
                   .center(OD / 2 - WALL - 2.5, -SRV_WAL_OFF + dy)
                   .rect(5, 4).extrude(SRV_SZER + 3.2))
            o = o.union(rot(pad, ang))
            wk = (cq.Workplane("YZ")
                  .workplane(offset=OD / 2 - WALL - 6)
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
    """Taca elektroniki do KOPULY: kolnierz zaciskany w zlaczu gwintowym
    nos-rura + platforma plytki i kieszen baterii wchodzace w kopule.
    Rura zostaje pusta komora ladunkowa (poduszka)."""
    t = (cq.Workplane("XY").circle(40.5).circle(30.0).extrude(2.0))
    for k in range(4):
        post = (cq.Workplane("XY").center(28.0, 0).rect(6, 6).extrude(34.0)
                .rotate((0, 0, 0), (0, 0, 1), 45 + k * 90))
        t = t.union(post)
    # platforma plytki (Maix Bit lezy plasko, tasma kamery ku czubkowi)
    t = t.union(cq.Workplane("XY").workplane(offset=8.0)
                .rect(PLYTKA[0] + 5, PLYTKA[1] + 5).extrude(2.0)
                .cut(cq.Workplane("XY").workplane(offset=7.0)
                     .rect(PLYTKA[0] - 8, PLYTKA[1] - 8).extrude(4.0)))
    for sx in (-1, 1):
        t = t.union(cq.Workplane("XY").workplane(offset=10.0)
                    .center(0, sx * (PLYTKA[1] / 2 + 1.2))
                    .rect(PLYTKA[0] - 10, 2.4).extrude(PLYTKA[2] + 2))
    # kieszen baterii nad plytka (blizej czubka)
    t = t.union(cq.Workplane("XY").workplane(offset=24.0)
                .rect(BATERIA[0] + 5, BATERIA[1] + 5).extrude(2.0)
                .cut(cq.Workplane("XY").workplane(offset=23.0)
                     .rect(BATERIA[0] - 8, BATERIA[1] - 8).extrude(4.0)))
    for sx in (-1, 1):
        t = t.union(cq.Workplane("XY").workplane(offset=26.0)
                    .center(0, sx * (BATERIA[1] / 2 + 1.2))
                    .rect(BATERIA[0] - 10, 2.4).extrude(BATERIA[2]))
    # otwory na opaski w kolnierzu
    for k in range(4):
        t = t.cut(cq.Workplane("XY").workplane(offset=-1)
                  .center(35.5, 0).rect(3, 6).extrude(4)
                  .rotate((0, 0, 0), (0, 0, 1), k * 90))
    return t


def lotka():
    """Lotka z gniazdem zwezanego dwuramiennego orczyka (pomiary suwmiarka).
    Ramiona w rowku trapezowym, kolko piasty w glebszej kieszeni, wkret M2."""
    mac_os = 0.25 * (LOTKA_NASADA + LOTKA_KONIEC) / 1.3
    prof = (cq.Workplane("XY")
            .polyline([(0, 0), (LOTKA_ROZP, -LOTKA_SKOS),
                       (LOTKA_ROZP, -(LOTKA_SKOS + LOTKA_KONIEC)),
                       (0, -LOTKA_NASADA)])
            .close().extrude(LOTKA_GRUB))
    piasta = (cq.Workplane("YZ").workplane(offset=-0.01)
              .center(-mac_os, LOTKA_GRUB / 2).circle(17.0).extrude(6.0))
    l = prof.union(piasta)
    # rowek ramion: podwojny trapez (bowtie) — srodek szeroki, koncowki waskie
    hl = ORCZ_DL / 2 + 0.35
    hc = (ORCZ_SRODEK + 0.4) / 2
    hk = (ORCZ_KONC + 0.4) / 2
    hub_r = (ORCZ_HUB_D + 0.5) / 2
    he = hl - hk          # srodek zaoblenia koncowki
    slot = (cq.Workplane("YZ").workplane(offset=-0.01)
            .center(-mac_os, LOTKA_GRUB / 2)
            .polyline([(-he, -hk), (-hub_r, -hc), (hub_r, -hc), (he, -hk),
                       (he, hk), (hub_r, hc), (-hub_r, hc), (-he, hk)])
            .close().extrude(ORCZ_GR + 0.35))
    l = l.cut(slot)
    # zaoblone konce rowka (jak na orczyku)
    for sy in (-1, 1):
        l = l.cut(cq.Workplane("YZ").workplane(offset=-0.01)
                  .center(-mac_os + 0, LOTKA_GRUB / 2)
                  .center(sy * he, 0).circle(hk).extrude(ORCZ_GR + 0.35))
    # kieszen kolka piasty (wystaje ~1 mm ponad ramiona)
    l = l.cut(cq.Workplane("YZ").workplane(offset=-1)
              .center(-mac_os, LOTKA_GRUB / 2)
              .circle(hub_r).extrude(1 + ORCZ_GR + 0.35 + ORCZ_HUB_WYST + 0.4))
    # przelot wkreta osi
    l = l.cut(cq.Workplane("YZ").workplane(offset=-1)
              .center(-mac_os, LOTKA_GRUB / 2).circle(1.1).extrude(10))
    return l


def eksport(nazwa, solid):
    cq.exporters.export(solid, f"{nazwa}.step")
    cq.exporters.export(solid, f"{nazwa}.stl", tolerance=0.2, angularTolerance=0.5)
    print(f"OK {nazwa}: .step + .stl")


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    eksport("rura", rura())
    eksport("nos", nos())
    eksport("ogon", ogon())
    eksport("taca", taca())
    eksport("lotka", lotka())
    print("Gotowe. STEP importuj do Onshape (Import), STL do slicera.")
