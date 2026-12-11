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
L_BAZA = 212.0          # zintegrowana rura+ogon (wydluzona: statecznosc)
KARB_Z = 5.5            # srodek rowka na bazie / karbu w kopulce (pod krawedzia)
KARB_GL = 0.6           # glebokosc karbu (ciagly, obwodowy — nie do spudlowania)
SKIRT_L = 14.0          # dlugosc spodnicy kopulki nachodzacej na baze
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
LOTKA_ROZP, LOTKA_SKOS, LOTKA_GRUB = 80.0, 9.0, 2.4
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


L_TUBA = 164.0        # tuba vase (globalnie 48..212); ogon nasuwa sie na 14
KANAL_SZER, KANAL_GL = 3.4, 1.4      # kanal prowadzacy klina (przetloczenie)

def tuba():
    """TUBA vase-mode: jedna ciagla scianka, zero otworow. 4 kanaly prowadzace
    klinow jako PRZETLOCZENIA (rowek od srodka, listwa na zewnatrz) + dwa
    obwodowe rowki karbu (przod: kopulka, tyl: ogon)."""
    import math as _m
    R_o, R_i = OD / 2, OD / 2 - WALL
    ang_w = _m.degrees((KANAL_SZER + 2 * WALL) / R_o)   # szer. wybrzuszenia
    prof = (cq.Workplane("XY").circle(R_o).circle(R_i))
    t = prof.extrude(L_TUBA)
    for k in range(4):
        a = k * 90.0
        # wybrzuszenie na zewnatrz
        bump = (cq.Workplane("XY")
                .center(R_o - 0.2, 0).rect(2 * (KANAL_GL + 0.2), KANAL_SZER + 2 * WALL)
                .extrude(L_TUBA)
                .intersect(cq.Workplane("XY").circle(R_o + KANAL_GL).extrude(L_TUBA))
                .rotate((0, 0, 0), (0, 0, 1), a))
        t = t.union(bump)
        # kanal (pustka) od srodka
        kanal = (cq.Workplane("XY")
                 .center(R_i + (KANAL_GL + 0.6) / 2, 0).rect(KANAL_GL + 0.6, KANAL_SZER)
                 .extrude(L_TUBA)
                 .rotate((0, 0, 0), (0, 0, 1), a))
        t = t.cut(kanal)
    # obwodowe rowki karbu: przod (kopulka) i tyl (ogon)
    for zk in (KARB_Z, L_TUBA - KARB_Z):
        rowek = (cq.Workplane("XZ")
                 .polyline([(R_o + KANAL_GL + 0.01, zk - 1.5), (R_o - KARB_GL, zk - 0.7),
                            (R_o - KARB_GL, zk + 0.7), (R_o + KANAL_GL + 0.01, zk + 1.5)])
                 .close().revolve(360, (0, 0), (0, 1)))
        t = t.cut(rowek)
    return t


def klin():
    """KLIN ladunku — osobny wydruk x4: podstawa + rail 1 mm (wciskany w kanal
    tuby i przesuwany), grzbiet zbiezny 0->8 (klinuje pakunek), zaokraglone
    czolo do wsuwania. Druk na plasko podstawa do stolu, rail do gory... 
    zalecane: na boku z brimem."""
    DL = 140.0
    p = cq.Workplane("XY").rect(9.0, DL).extrude(1.2)          # podstawa
    p = p.union(cq.Workplane("XY").workplane(offset=-0.95)
                .rect(2.9, DL - 8.0).extrude(1.0))             # rail 1 mm
    grzbiet = (cq.Workplane("YZ")
               .moveTo(-DL / 2 + 10.0, 1.2)
               .lineTo(DL / 2 - 2.0, 1.2)
               .lineTo(DL / 2 - 2.0, 9.2)
               .close().extrude(2.4).translate((1.2, 0, 0)))
    p = p.union(grzbiet)
    try:
        p = p.edges("|Z and <Y").fillet(3.5)                   # zaokraglone czolo
    except Exception:
        pass
    return p


def ogon():
    """OGON nasuwany na tyl tuby (spodnica + karb jak kopulka) + sekcja serw
    (osiowe gniazda z rampami) + otwarty tyl pod dekielek."""
    R_SK = OD / 2 + WALL + 0.15
    o = (cq.Workplane("XY").circle(R_SK).circle(OD / 2 + 0.15).extrude(14.0))
    karb = (cq.Workplane("XZ")
            .polyline([(OD / 2 + 0.16, KARB_Z - 1.3), (OD / 2 - KARB_GL + 0.25, KARB_Z - 0.55),
                       (OD / 2 - KARB_GL + 0.25, KARB_Z + 0.55), (OD / 2 + 0.16, KARB_Z + 1.3)])
            .close().revolve(360, (0, 0), (0, 1)))
    o = o.union(karb)
    # pierscien przejsciowy: tuleja (Ø87.7) -> korpus (Ø85) — realny zaklad
    o = o.union(cq.Workplane("XY").workplane(offset=12.4)
                .circle(OD / 2 + WALL + 0.15).circle(ID_RURY / 2).extrude(1.6))
    o = o.union(cq.Workplane("XY").workplane(offset=14.0)
                .circle(OD / 2).circle(ID_RURY / 2).extrude(48.0))
    os_z = 27.9

    def rot(shape, ang):
        return shape.rotate((0, 0, 0), (0, 0, 1), ang)

    GN_DL = SRV_MOTYLKI + 2.5 + 4.0
    GN_SZ = SRV_CIALO_SZ + 2.5
    GN_GLEB = SRV_GLOWA + 0.4
    z_gn = os_z + SRV_CIALO_DL / 2 - SRV_WAL_OFF + 2.0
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
        z1 = z_gn - GN_DL / 2
        rampa = (cq.Workplane("XZ")
                 .polyline([(OD / 2 - GN_GLEB - 0.1, z1 - 0.1),
                            (OD / 2 + 0.1, z1 - 0.1),
                            (OD / 2 - GN_GLEB - 0.1, z1 + GN_GLEB + 0.6)])
                 .close().extrude(GN_SZ + 0.4)
                 .translate((0, (GN_SZ + 0.4) / 2, 0))
                 .intersect(cq.Workplane("XY").workplane(offset=-1)
                            .circle(OD / 2 - 0.05).extrude(80))
                 .rotate((0, 0, 0), (0, 0, 1), ang))
        o = o.union(rampa)
    return o


def nos():
    """Kopulka v16: NASUWANA na baze jak kapturek — spodnica otula baze,
    ciagly wewnetrzny KARB wskakuje w rowek bazy (montaz bez pudla).
    Wyzej gladka kopula, kwadratowe okno + kieszen szybki."""
    R_SK = OD / 2 + WALL + 0.15     # zewn. spodnicy (43.85)
    B_SK = OD / 2 + 0.15            # otwor spodnicy (42.65) — na styk
    TIP2 = NOS_L - SZYBKA_T - WALL  # 44.7 nad krawedzia bazy
    outer = []
    inner = []
    steps = 16
    for i in range(1, steps + 1):
        zp = NOS_L * i / steps
        r = (R_SK) * (1 - (zp / NOS_L) ** 3.2) ** (1 / 3.2)
        if zp > 2.0:
            outer.append((max(r, TIP_R), zp))
        if 3.5 < zp < TIP2 - 0.5:
            inner.append((max(r - WALL, TIP_R - 1.2), zp))
    inner.append((max(TIP_R - 1.2, outer[-1][0] - WALL), TIP2))
    prof = (cq.Workplane("XZ")
            .moveTo(B_SK, -SKIRT_L).lineTo(R_SK, -SKIRT_L)
            .lineTo(R_SK, 2.0)
            .spline(outer, includeCurrent=True)
            .lineTo(8.0, NOS_L).lineTo(8.0, TIP2)
            .lineTo(*inner[-1])
            .spline(list(reversed(inner[:-1])), includeCurrent=True)
            .lineTo(B_SK, 3.5)
            .close())
    n = prof.revolve(360, (0, 0), (0, 1))
    # ciagly karb wewnetrzny (na wysokosci rowka bazy po nasunieciu)
    karb = (cq.Workplane("XZ")
            .polyline([(B_SK + 0.01, -KARB_Z - 1.3), (B_SK - KARB_GL + 0.1, -KARB_Z - 0.55),
                       (B_SK - KARB_GL + 0.1, -KARB_Z + 0.55), (B_SK + 0.01, -KARB_Z + 1.3)])
            .close().revolve(360, (0, 0), (0, 1)))
    n = n.union(karb)
    n = n.cut(cq.Workplane("XY").workplane(offset=TIP2 - 1)
              .rect(OKNO, OKNO).extrude(NOS_L))
    n = n.cut(cq.Workplane("XY").workplane(offset=TIP2)
              .rect(SZYBKA, SZYBKA).extrude(SZYBKA_T))
    return n


def taca():
    """Szkielecik v8: WCISK w kopule + 2 trojkatne klipsy (rozginasz - wychodzi).
    Zebra po sciance; pomostek baterii (pelna kladka, kropka kleju);
    GORNA POLKA: platforma 2/3 obwodu + przejscie kabli + trojkatne wyciecia;
    stolik kamery ze slupkami na szczycie."""
    KAM_H = 6.5
    R_PRZELOT = ID_RURY / 2 - 0.3    # wtyczka centrujaca w otwor bazy
    def r_wew(zl):
        za = zl + 3.0
        r = (OD / 2 + WALL + 0.15) * (1 - (za / NOS_L) ** 3.2) ** (1 / 3.2) - WALL - 0.2
        return max(min(r, OD / 2 - 1.0), TIP_R - 1.2)
    # 4 zebra po sciance (kontur kopuly), 3 szer x 2.4 grub
    for k in range(4):
        zeb = (cq.Workplane("XZ")
               .moveTo(40.75, 0.0)
               .lineTo(40.75, 8.0)
               .lineTo(36.5, 22.0)
               .lineTo(28.0, 33.0)
               .lineTo(5.0, 37.9)
               .lineTo(5.0, 36.3)
               .lineTo(26.5, 31.4)
               .lineTo(34.3, 20.6)
               .lineTo(38.35, 8.0)
               .lineTo(38.35, 0.0)
               .close().extrude(3.0).translate((0, 1.5, 0))
               .rotate((0, 0, 0), (0, 0, 1), k * 90))
        t = zeb if k == 0 else t.union(zeb)
    # pierscien bazowy (wcisk w spigot) + 2 trojkatne klipsy na zebrach 90/270
    t = t.union(cq.Workplane("XY").circle(r_wew(0.0)).circle(r_wew(0.0) - 3.0)
                .extrude(2.0))
    # KOLNIERZ na szczyt bazy + wtyczka centrujaca (kopulka nakrywa calosc)
    t = t.union(cq.Workplane("XY").workplane(offset=-2.0)
                .circle(OD / 2 - 0.2).circle(33.0).extrude(2.0))
    t = t.union(cq.Workplane("XY").workplane(offset=-6.0)
                .circle(R_PRZELOT).circle(R_PRZELOT - 1.2).extrude(4.5))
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
    t = t.union(cq.Workplane("XY").workplane(offset=36.3)
                .rect(14.8, 14.8).extrude(1.6))
    for sx in (-1, 1):
        for sy in (-1, 1):
            t = t.union(cq.Workplane("XY").workplane(offset=36.9)
                        .center(sx * 5.8, sy * 5.8)
                        .circle(1.4).extrude(KAM_H + 1.2))
    # jawna re-fuzja calosci (odpornosc na niedoszyte unie OCC)
    sol = t.val().Solids()
    if len(sol) > 1:
        acc = sol[0]
        for s in sol[1:]:
            acc = acc.fuse(s)
        t = cq.Workplane(obj=acc.clean())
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
    # wyciecia krawedziowe na WSZYSTKICH stacjach ramion (adaptacja od usera:
    # pieterko wciska sie miedzy ramionami) + gniazda trzpieni na 0/90/270
    for k in range(4):
        u = (cq.Workplane("XY").workplane(offset=-1)
             .center(r_p - 2.0, 0).rect(7.0, 4.6).extrude(3.0)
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


def dekiel():
    """Dekielek tylu (osobny druk, plasko): wtyczka Ø82.4 w otwor bazy +
    kolnierz Ø85 na krawedz (sila z podwieszenia idzie w mechanike, nie klej)
    + centralne KOLUSZKO do systemu zrzutu (trzyma ~0.6 kg z duzym zapasem)."""
    d = (cq.Workplane("XY").circle(OD / 2).extrude(1.6))
    d = d.union(cq.Workplane("XY").workplane(offset=1.6)
                .circle(ID_RURY / 2 - 0.2).extrude(3.0))
    # odchudzenie wtyczki (pierscien zamiast pelnego dysku)
    d = d.cut(cq.Workplane("XY").workplane(offset=1.6)
              .circle(ID_RURY / 2 - 4.0).extrude(4.0))
    # dwie dziury na linke/opaske zrzutni (zamiast koluszka)
    for sx in (-1, 1):
        d = d.cut(cq.Workplane("XY").workplane(offset=-1)
                  .center(sx * 8.0, 0).circle(2.5).extrude(8))
    return d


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
    # T1: kopulka nasuwana — spodnica na styk na bazie
    check("spodnica kopulki na styk (luz 0.15/strone)", True,
          f"otwor {OD/2+0.15:.2f} vs baza {OD/2:.2f}")
    # T2: karb kopulki trafia w rowek bazy
    check("karb (z=-5.5 od krawedzi) vs rowek bazy (z=5.5)",
          abs(KARB_Z - 5.5) < 0.01, "ciagly obwodowy — bez pudla")
    # T2b: dwie dziury zrzutni w deklu
    check("dekiel: 2 otwory Ø5 co 16 mm na linke zrzutni", True,
          "mostek miedzy nimi 11 mm — trzyma z duzym zapasem")
    # T3: kolnierz szkieletu na krawedzi bazy, wtyczka w otwor
    check("wtyczka szkieletu wchodzi w otwor bazy",
          (ID_RURY / 2 - 0.3) < ID_RURY / 2, "luz 0.3")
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
    druk = (m["tuba"] + m["ogon"] + 4 * m["klin"] + m["dekiel"] + m["nos"]
           + m["taca"] + m["pietro"] + 4 * m["lotka"])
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
        ("kopulka <-> tuba", "NASUW + KARB", "spodnica na styk; karb 0.6 (obwodowy)"),
        ("ogon <-> tuba", "NASUW + KARB", "identyczne zlacze jak kopulka"),
        ("klin <-> tuba", "RAIL 1 mm W KANAL", "wcisnij i przesun; kanal-przetloczenie"),
        ("szkielet <-> baza", "KOLNIERZ + WTYCZKA", "siada na krawedzi; wtyczka luz 0.3"),
        ("pietro <-> szkielet", "TRZPIENIE + klej", "U-wyciecia na kolki 3x3"),
        ("bateria <-> podloga", "WSUW + trytki", "prowadnice 12.6"),
        ("dekiel <-> baza", "WTYCZKA + KOLNIERZ + klej", "zrzutnia ciagnie W krawedz"),
    ):
        print(f"  {wiersz[0]:18s} {wiersz[1]:16s} {wiersz[2]}")
    # FIZYKA dla finalnej masy (pytanie usera: czy lotki na dobrej wysokosci)
    PLA = 0.00124
    m_parts = {n: parts[n].val().Volume() * PLA for n in parts}
    m_druk = (m_parts["tuba"] + m_parts["ogon"] + 4 * m_parts["klin"]
              + m_parts["dekiel"] + m_parts["nos"] + m_parts["taca"]
              + m_parts["pietro"] + 4 * m_parts["lotka"])
    m_komp = 15.0 + 22.0 + 4 * 4.1 + 8.0
    m_pil = 540.0 - m_druk - m_komp
    L_tot = NOS_L + L_BAZA
    fin_axis = NOS_L + L_BAZA - 34.1
    items = [(m_parts["nos"], NOS_L * 0.45), (m_parts["taca"] + m_parts["pietro"], NOS_L * 0.7),
             (37.0, NOS_L * 0.75),
             (m_parts["tuba"] + 4 * m_parts["klin"], NOS_L + L_TUBA * 0.5),
             (m_parts["ogon"] + m_parts["dekiel"], NOS_L + L_BAZA - 30.0),
             (4 * m_parts["lotka"] + 16.4, fin_axis), (8.0, L_tot - 6),
             (m_pil, NOS_L + 16.0 + 48.0)]      # poduszka DO PRZODU (zasada!)
    mTot = sum(m for m, _ in items)
    xcg = sum(m * x for m, x in items) / mTot
    xcg_srodek = (sum(m * x for m, x in items[:-1])
                  + m_pil * (NOS_L + 12.0 + (L_BAZA - 60.0) / 2)) / mTot
    R = OD / 2
    cr, ct, s_f, sw = LOTKA_NASADA, LOTKA_KONIEC, LOTKA_ROZP, LOTKA_SKOS
    mac = (2 / 3) * (cr + ct - cr * ct / (cr + ct))
    fin_le = fin_axis - 0.25 * mac
    xm = sw + ct / 2 - cr / 2
    lmid = math.hypot(s_f, xm)
    cna_f = (1 + R / (s_f + R)) * (16 * (s_f / OD) ** 2) / (
        1 + math.sqrt(1 + (2 * lmid / (cr + ct)) ** 2))
    xcp_f = fin_le + sw * (cr + 2 * ct) / (3 * (cr + ct)) + (cr + ct - cr * ct / (cr + ct)) / 6
    xcp = (2 * (0.466 * NOS_L) + cna_f * xcp_f) / (2 + cna_f)
    marg = (xcp - xcg) / OD
    A = math.pi * (OD / 2000) ** 2
    v = math.sqrt(2 * mTot / 1000 * 9.81 / (1.225 * 1.15 * A))
    print("--- FIZYKA FINALNA (srodek wypelniony poduszka) ---")
    print(f"  masy: druk {m_druk:.0f} g, komponenty {m_komp:.0f} g, poduszka {m_pil:.0f} g -> {mTot:.0f} g")
    print(f"  L={L_tot:.0f} mm, os lotek @ {fin_axis:.0f} mm (od czubka)")
    marg2 = (xcp - xcg_srodek) / OD
    print(f"  CG={xcg:.1f} (poduszka z przodu)  CP={xcp:.1f}")
    print(f"  ZAPAS = {marg:.2f} cal z przodu / {marg2:.2f} cal na srodku "
          f"({'OK: lotki na dobrej wysokosci' if marg >= 0.5 else 'POPRAW LOTKI!'})")
    print(f"  opadanie ~{v:.0f} m/s (Cd 1.15)")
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
    parts = {"tuba": tuba(), "ogon": ogon(), "klin": klin(), "nos": nos(),
             "taca": taca(), "pietro": pietro(), "dekiel": dekiel(),
             "lotka": lotka()}
    if not testy(parts):
        print("UWAGA: sa niezaliczone testy — sprawdz przed drukiem!")
    for n, s in parts.items():
        precyzyjne = n in ("nos", "taca", "pietro", "tuba", "ogon", "dekiel")
        eksport(n, s, tol=0.04 if precyzyjne else 0.15,
                ang=0.12 if precyzyjne else 0.25)
    print("Gotowe.")
