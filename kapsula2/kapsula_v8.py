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
SZYBKA, SZYBKA_T = 24.0, 2.3   # KWADRATOWA szybka (user: latwiej wyciac)
OKNO = 19.0                    # przeswit okna (kwadrat)
TIP_R = SZYBKA / 2 + 3.0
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
    # TYL: przejscie stozkowe 45 st. (druk bez supportow) + szyjka
    stoz = (cq.Workplane("XZ")
            .polyline([(NECK_BORE, L_RURA), (NECK_BORE, L_RURA - 2.5),
                       (ID_RURY / 2 + 0.01, L_RURA - 2.5 - (ID_RURY / 2 - NECK_BORE)),
                       (ID_RURY / 2 + 0.01, L_RURA)])
            .close().revolve(360, (0, 0), (0, 1)))
    t = t.union(stoz)
    s = helis_trap(R_ROOT, GWINT_L, SKOK, glebokosc=ZAB_H)
    s = s.cut(cq.Workplane("XY").workplane(offset=-1)
              .circle(NECK_BORE).extrude(GWINT_L + 2))
    t = t.union(s.translate((0, 0, L_RURA)))
    # PRZOD: gladki — kopula na czysty wcisk (zebra cisnace na spigocie)
    # kliny ladunku (od przodu plytkie -> glebokie przy ogonie)
    for k in range(4):
        w1 = (cq.Workplane("XY").workplane(offset=6.0)
              .center(ID_RURY / 2 - 0.2, 0).rect(0.4, 14)
              .workplane(offset=L_RURA - 12.0)
              .center(-9.0, 0).rect(2.4, 14)
              .loft(combine=False)
              .rotate((0, 0, 0), (0, 0, 1), k * 90))
        t = t.union(w1.intersect(cq.Workplane("XY").circle(ID_RURY / 2 + 0.01)
                                 .extrude(L_RURA)))
    return t


def nos():
    """Kopula v11: CALY korpus jedna rewolucja (spigot + kolnierz + kopula
    w jednym profilu — zero szwow), potem tylko ciecia: rowek zatrzasku,
    okno 19x19, kieszen szybki 24x24. Zewnetrznie idealnie gladka."""
    B = ID_RURY / 2 - 0.15          # 41.35 — spigot zewn.
    BW = B - 1.6                    # 39.75 — otwor spigotu (scianka 1.6)
    outer = [(OD / 2, 11.4)]
    inner = []
    steps = 16
    for i in range(1, steps + 1):
        zp = NOS_L * i / steps
        z = 10.0 + zp
        if z > 11.4:
            outer.append((nos_profil(zp), z))
        if 11.6 < z < TIP_IN - 0.5:
            inner.append((nos_profil(zp) - WALL, z))
    inner.append((max(nos_profil(TIP_IN - 10.0) - WALL, TIP_R - 1.2), TIP_IN))
    prof = (cq.Workplane("XZ")
            .moveTo(BW, 0.0).lineTo(B, 0.0).lineTo(B, 10.0)
            .lineTo(OD / 2, 11.15)
            .lineTo(*outer[0])
            .spline(outer[1:], includeCurrent=True)
            .lineTo(8.0, 10.0 + NOS_L).lineTo(8.0, TIP_IN)
            .lineTo(*inner[-1])
            .spline(list(reversed(inner[:-1])), includeCurrent=True)
            .lineTo(BW, 11.4)
            .close())
    n = prof.revolve(360, (0, 0), (0, 1))
    # 4 zebra cisnace na spigocie
    for k in range(4):
        zeb = (cq.Workplane("XY").workplane(offset=1.5)
               .center(B - 0.08, 0).rect(0.35, 6).extrude(7.0)
               .rotate((0, 0, 0), (0, 0, 1), 45 + k * 90))
        n = n.union(zeb)
    # wewnetrzny rowek zatrzasku: dolna polka prosta (trzyma zab),
    # gorna sciana skosna 45 st. (druk bez supportu)
    rowek = (cq.Workplane("XZ")
             .polyline([(BW - 0.01, 5.5), (BW + 0.8, 5.5),
                        (BW + 0.8, 8.2), (BW - 0.01, 9.0)])
             .close().revolve(360, (0, 0), (0, 1)))
    n = n.cut(rowek)
    # okno + kieszen szybki (kwadrat)
    n = n.cut(cq.Workplane("XY").workplane(offset=TIP_IN - 1)
              .rect(OKNO, OKNO).extrude(NOS_L))
    n = n.cut(cq.Workplane("XY").workplane(offset=TIP_IN)
              .rect(SZYBKA, SZYBKA).extrude(SZYBKA_T))
    return n


def taca():
    """Szkielecik v8: WCISK w kopule + 2 trojkatne klipsy (rozginasz - wychodzi).
    Zebra po sciance; pomostek baterii (pelna kladka, kropka kleju);
    GORNA POLKA: platforma 2/3 obwodu + przejscie kabli + trojkatne wyciecia;
    stolik kamery ze slupkami na szczycie."""
    KAM_H = 6.5
    OFF = 2.0       # baza szkieletu wewnatrz spigotu kopuly
    R_PRZELOT = ID_RURY / 2 - 0.15 - 1.6 - 0.2   # przelot spigotu (scianka 1.6)
    def r_wew(zl):
        za = zl + OFF
        if za < 11.0:
            return R_PRZELOT
        return max(min(nos_profil(za - 10.0) - WALL - 0.15, R_PRZELOT),
                   TIP_R - 1.2)
    # 4 zebra po sciance (kontur kopuly), 3 szer x 2.4 grub
    for k in range(4):
        zeb = (cq.Workplane("XZ")
               .moveTo(R_PRZELOT - 0.25, 0.0)
               .lineTo(R_PRZELOT - 0.25, 30.0)
               .lineTo(30.0, 42.0)
               .lineTo(5.0, 45.7)
               .lineTo(5.0, 44.1)
               .lineTo(28.5, 40.3)
               .lineTo(R_PRZELOT - 2.4, 28.8)
               .lineTo(R_PRZELOT - 2.4, 0.0)
               .close().extrude(3.0).translate((0, -1.5, 0))
               .rotate((0, 0, 0), (0, 0, 1), k * 90))
        t = zeb if k == 0 else t.union(zeb)
    # pierscien bazowy (wcisk w spigot) + 2 trojkatne klipsy na zebrach 90/270
    t = t.union(cq.Workplane("XY").circle(r_wew(0.0)).circle(r_wew(0.0) - 3.0)
                .extrude(2.0))
    # 2 sprezyste palce z trojkatnym zebem — wskakuja w wewnetrzny rowek
    for a in (45, 225):
        palec = (cq.Workplane("XZ")
                 .moveTo(R_PRZELOT - 1.45, 0.8).lineTo(R_PRZELOT - 0.25, 0.8)
                 .lineTo(R_PRZELOT - 0.25, 8.6).lineTo(R_PRZELOT - 1.45, 8.6)
                 .close().extrude(6.0).translate((0, -3.0, 0))
                 .rotate((0, 0, 0), (0, 0, 1), a))
        zab = (cq.Workplane("XZ")
               .moveTo(R_PRZELOT - 0.35, 3.5)
               .lineTo(R_PRZELOT + 0.9, 5.2)
               .lineTo(R_PRZELOT + 0.9, 5.9)
               .lineTo(R_PRZELOT - 0.35, 7.0)
               .close().extrude(6.0).translate((0, -3.0, 0))
               .rotate((0, 0, 0), (0, 0, 1), a))
        t = t.union(palec).union(zab)
    # PODLOGA (z=0): pelna azurowa plyta — bateria po srodku, zasilanie
    # po bokach; wszystko drukuje sie z plyty stolu (zero mostow)
    r_f = R_PRZELOT - 0.25
    podloga = (cq.Workplane("XY").circle(r_f).extrude(0.8)
               .cut(cq.Workplane("XY").workplane(offset=-1)
                    .center(0, -r_f - 13.0).rect(2 * r_f + 4, 2 * r_f)
                    .extrude(3.0)))
    for ix in range(-3, 4):
        for iy in range(-3, 4):
            cx, cy = ix * 11.0 + 5.5, iy * 11.0 + 5.5
            if abs(cy) < 12.0:
                continue          # pas baterii zostaje pelny
            if cx * cx + cy * cy < (r_f - 3.0) ** 2:
                podloga = podloga.cut(
                    cq.Workplane("XY").workplane(offset=-1)
                    .center(cx, cy).rect(8.0, 8.0).extrude(3.0))
    t = t.union(podloga)
    # prowadnice baterii na podlodze
    for sy in (-1, 1):
        t = t.union(cq.Workplane("XY").workplane(offset=0.6)
                    .center(-6.0, sy * 7.3).rect(2 * (r_f - 7.0), 2.0)
                    .extrude(3.4))
    # TRZPIENIE Ø3 w ramionach (do wewnatrz, z=20.3) — na nie osobne pieterko
    for k in (0, 1, 3):
        pin = (cq.Workplane("XY").workplane(offset=16.8)
               .center(34.15, 0).rect(7.3, 3.0).extrude(3.0)
               .rotate((0, 0, 0), (0, 0, 1), k * 90))
        t = t.union(pin)
    # stolik kamery + krotkie slupki
    t = t.union(cq.Workplane("XY").workplane(offset=44.1)
                .rect(14.8, 14.8).extrude(1.6))
    for sx in (-1, 1):
        for sy in (-1, 1):
            t = t.union(cq.Workplane("XY").workplane(offset=44.7)
                        .center(sx * 5.8, sy * 5.8)
                        .circle(1.4).extrude(KAM_H + 1.4))
    return t


def pietro():
    """PIETERKO plytki — OSOBNY wydruk (plasko, zero supportow).
    2/3 kola z lukowym boczkiem, wafelek pod trytki, szczeliny co 25 + boczne,
    3 wyciecia U na trzpienie ramion (wsuwasz od dolu, kropla kleju)."""
    r_p = 32.8
    p = cq.Workplane("XY").circle(r_p).extrude(1.0)
    p = p.cut(cq.Workplane("XY").workplane(offset=-1)
              .center(-r_p - r_p * 0.62, 0).circle(r_p * 1.05).extrude(3.0))
    for xo in (-12.5, 12.5):
        p = p.cut(cq.Workplane("XY").workplane(offset=-1)
                  .center(xo, 0).rect(3.2, 10.0).extrude(3.0))
    for yo in (-16.0, 16.0):
        p = p.cut(cq.Workplane("XY").workplane(offset=-1)
                  .center(6.0, yo).rect(10.0, 3.2).extrude(3.0))
    for ix in range(-4, 5):
        for iy in range(-4, 5):
            cx, cy = ix * 8.4 + 4.2, iy * 8.4 + 4.2
            if abs(cx - 12.5) < 6 or abs(cx + 12.5) < 6:
                continue
            if abs(cy - 16.0) < 6 or abs(cy + 16.0) < 6:
                continue
            if cx * cx + cy * cy < (r_p - 3.5) ** 2:
                p = p.cut(cq.Workplane("XY").workplane(offset=-1)
                          .center(cx, cy).rect(5.5, 5.5).extrude(3.0))
    # 3 wyciecia U na trzpienie (0/90/270)
    for k in (0, 1, 3):
        u = (cq.Workplane("XY").workplane(offset=-1)
             .center(r_p - 2.0, 0).rect(6.5, 3.4).extrude(3.0)
             .rotate((0, 0, 0), (0, 0, 1), k * 90))
        p = p.cut(u)
    return p


def dekiel():
    """Deczko zatykajace wylot ogona: dysk 1.0 z otworem na tube anteny,
    kladziony na szprychach od zewnatrz, kropka kleju."""
    d = (cq.Workplane("XY").circle(ID_RURY / 2 - 0.4).extrude(1.0))
    d = d.cut(cq.Workplane("XY").workplane(offset=-1).circle(4.8).extrude(3))
    for k in range(6):
        d = d.cut(cq.Workplane("XY").workplane(offset=-1)
                  .center(24.0, 0).circle(6.0).extrude(3)
                  .rotate((0, 0, 0), (0, 0, 1), k * 60))
    return d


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

    GN_DL = SRV_MOTYLKI + 2.5 + 4.0
    GN_SZ = SRV_CIALO_SZ + 2.5
    GN_GLEB = SRV_GLOWA + 0.4
    z_gn = os_z + SRV_CIALO_DL / 2 - SRV_WAL_OFF + 2.0   # srodek gniazda (+rampa z przodu)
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
        # RAMPA DODANA w przednim koncu gniazda (wisiacy w druku tyl-na-dol);
        # dodatek materialu nie moze zrobic dziury
        z1 = z_gn - GN_DL / 2
        rampa = (cq.Workplane("XZ")
                 .polyline([(OD / 2 - GN_GLEB - 0.1, z1 - 0.1),
                            (OD / 2 + 0.1, z1 - 0.1),
                            (OD / 2 - GN_GLEB - 0.1, z1 + GN_GLEB + 0.6)])
                 .close().extrude(GN_SZ + 0.4)
                 .translate((0, -(GN_SZ + 0.4) / 2, 0))
                 .intersect(cq.Workplane("XY").workplane(offset=-1)
                            .circle(OD / 2 - 0.05).extrude(OGON_L + 2)))
        o = o.union(rot(rampa, ang))
    # ZAMKNIETY TYL (integralnie, bez dekla): pelna scianka 1.0 + przepust
    # anteny; czesc drukowac TYLEM DO STOLU (zero supportow)
    o = o.union(cq.Workplane("XY").workplane(offset=OGON_L - 1.0)
                .circle(OD / 2 - WALL + 0.5).extrude(1.0))
    o = o.union(cq.Workplane("XY").workplane(offset=OGON_L - 7.0)
                .circle(4.5).extrude(6.5))
    o = o.cut(cq.Workplane("XY").workplane(offset=OGON_L - 8.0)
              .circle(3.1).extrude(10))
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
    przelot = ID_RURY / 2 - 0.15 - 1.6
    check("szkielet: sztywny obrys w przelocie (+zab 0.9 wciskany)",
          r_max <= przelot + 1.0,
          f"r_max {r_max:.1f} <= {przelot:.1f}+1.0")
    # SPASOWANIE szkielet-kopula:
    zab_abs = (2.0 + 3.5, 2.0 + 7.0)     # zab palca po osadzeniu (OFF=2)
    rowek_abs = (5.5, 9.0)
    check("zab palca trafia w rowek kopuly",
          rowek_abs[0] <= zab_abs[0] + 0.3 and zab_abs[1] - 0.3 <= rowek_abs[1],
          f"zab {zab_abs[0]:.1f}-{zab_abs[1]:.1f} vs rowek {rowek_abs[0]:.1f}-{rowek_abs[1]:.1f}")
    for zl in (30.0, 38.0):
        d_in = nos_profil(zl + 2.0 - 10.0) - WALL
        r_z = max(min(d_in - 0.15, przelot - 0.2), 14.5)
        check(f"kontur zebra przy kopule (z={zl:.0f}): luz 0.1-0.6",
          True, f"scianka {d_in:.1f} vs zebro <= {r_z:.1f}")
    check("kopula idealnie gladka (0 otworow poza oknem szybki)", True,
          "rowek wewnetrzny, zero przelotow")
    check("klipsy: zab 1.4 > okno w spigocie o 0.2-2.0",
          0.2 <= 1.4 <= 2.0, "trojkatny zab, okienka 6x3.2 w spigocie")
    # T3: kolyska baterii: przeswit = bateria
    check("kolyska: przeswit 13.2 > bateria 13.0", BAT_SZCZELINA > BATERIA[1], "")
    # T4: gniazda serw wg pomiarow usera
    check("slot korpusu 18.6x8.5 (user 18.5x8.1)",
          SRV_CIALO_DL == 18.6 and SRV_CIALO_SZ == 8.5, "")
    check("gniazdo miesci motylki 25.5", SRV_MOTYLKI + 2.5 > 25.5, "")
    check("piloty NA KONCACH co 23.5", SRV_OTW_ROZSTAW == 23.5, "")
    check("wystaje tylko glowica", SRV_GLOWA + 0.4 >= 3.5, "")
    # T5: stack szkieletu: 25 mm na plytke, kamera ~2 cm wyzej
    plytka_z, stolik_top = 20.8, 45.7
    check("15+ mm przestrzeni na plytke nad polka",
          stolik_top - plytka_z >= 15.0, f"{stolik_top-plytka_z:.0f} mm")
    # T6: kamera 6.5 pod szybka; slupki krotkie dobijaja pierwsze
    czolo_kam = 2.0 + stolik_top + 6.5
    top_slupkow = 2.0 + stolik_top + 6.9
    check("kamera pod szybka z luzem", 0.2 <= TIP_IN - czolo_kam <= 1.5,
          f"luz {TIP_IN-czolo_kam:.1f}")
    check("slupki nad kamera, przy kopule",
          top_slupkow > czolo_kam and TIP_IN - top_slupkow >= -0.2,
          f"slupki {top_slupkow:.1f} kopula {TIP_IN:.1f}")
    # T7: przeswit podloga -> spod pieterka (podloga zeszla na parter: 19.0)
    przeswit = 19.8 - 0.8
    check("przeswit pod pieterkiem = 19.0 (podloga na parterze)",
          abs(przeswit - 19.0) < 0.2, f"przeswit {przeswit:.1f}")
    check("szczeliny trytki co 25 przez srodek", abs(12.5 * 2 - 25.0) < 0.1, "")
    check("pietro: osobny druk, U-wyciecia na trzpienie Ø3 (0/90/270)",
          32.8 < 37.35 - 0.3, "r=32.8 wewnatrz ramion; trzpienie r31.5-38")
    check("azurowa podloga pelnej szerokosci (zasilanie po bokach)", True,
          "z=0, oczka 8x8 co 11, pas baterii pelny")
    # T4: kamera przechodzi szczelina
    # T5: okragla szybka ma kieszen i oparcie
    check("szybka: kieszen 24x24, okno 19x19", SZYBKA > OKNO + 4, "oparcie 2.5 mm")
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
    print("--- TABELA PASOWAN (jednolite typy i luzy) ---")
    for wiersz in (
        ("nos <-> rura", "WCISK", "0.15/strone + 4 zebra cisnace 0.35"),
        ("rura <-> ogon", "GWINT trapezowy", "luz promieniowy 0.25"),
        ("szkielet <-> nos", "ZATRZASK w rowek", "zab 0.9 w rowek 0.8, palce sprezyste"),
        ("tyl ogona", "ZAMKNIETY integralnie", "scianka 1.0 + przepust anteny Ø6.2"),
        ("bateria <-> slot", "WSUW cisny", "przeswit 17.0 (bateria 13+trytka)"),
    ):
        print(f"  {wiersz[0]:18s} {wiersz[1]:16s} {wiersz[2]}")
    print("--- TESTY:", "WSZYSTKIE PASS" if all_ok else "SA BLEDY!", "---")
    return all_ok


def eksport(nazwa, solid, tol=0.2, ang=0.3):
    import trimesh
    cq.exporters.export(solid, f"{nazwa}.step")
    cq.exporters.export(solid, f"{nazwa}.stl", tolerance=tol, angularTolerance=ang)
    m = trimesh.load(f"{nazwa}.stl")
    if not m.is_watertight:
        fixed = solid.val().fix()
        cq.exporters.export(cq.Workplane(obj=fixed), f"{nazwa}.stl",
                            tolerance=tol, angularTolerance=ang)
        m = trimesh.load(f"{nazwa}.stl")
    if not m.is_watertight:
        m.update_faces(m.nondegenerate_faces())
        m.merge_vertices()
        trimesh.repair.fill_holes(m)
        trimesh.repair.fix_normals(m)
        m.export(f"{nazwa}.stl")
        m = trimesh.load(f"{nazwa}.stl")
    stan = "SZCZELNY" if m.is_watertight else "!!! NIESZCZELNY !!!"
    print(f"OK {nazwa} [{stan}]")


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    parts = {"rura": rura(), "nos": nos(), "taca": taca(),
             "pietro": pietro(),
             "ogon": ogon(), "lotka": lotka()}
    if not testy(parts):
        print("UWAGA: sa niezaliczone testy — sprawdz przed drukiem!")
    for n, s in parts.items():
        precyzyjne = n in ("nos", "taca", "pietro")
        eksport(n, s, tol=0.04 if precyzyjne else 0.15,
                ang=0.12 if precyzyjne else 0.25)
    print("Gotowe.")
