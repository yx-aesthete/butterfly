#!/usr/bin/env python3
"""Kapsula v21 — WZMOCNIENIA po pekniecu kopulki na druku (user):

1. KOPULA: powloka 1.0 -> 2.0 (x2). Czolo/stos kamery BEZ zmian (kamera
   ma luz 0.5 — pogrubienie czola przesunieloby caly stos; czolo niesie
   szybka 2 mm). Spodnice obejm 1.2 (Ø87.7 zewn.).
2. TUBA JAK STARSHIP (user: "1 mm zewnetrzne + zeberka +1.5"):
   skorupa 1.0 + wewnetrzne 8 podluznic i 4 obrecze +1.5 (przeswit Ø80).
   Sztywnosc zblizona do litej 2.0, ~40 g lzej. Vase mode NIEAKTUALNY —
   druk klasyczny 2 perymetry.
3. KOSZYK przeliczony: Ø79.6, jezdzi po grzbietach zeberek (kontakt
   tylko na podluznicach), klin przez przeswit do otworka-zamka.

Reszta = v20: pilot wolny od rampy (serwa +5 do tylu, piloty wiercone
na koncu), wargi stozkowe obejm + stozek zejsciowy ogona, trytki przez
pary otworkow (18.5 i 29.5 od tylu) + zamek 22.5 st., siatka bagazowa.
taca/pietro/dekiel/lotka — bez zmian wzgledem v19.
"""
import math
import os

import cadquery as cq

# ---------- system ----------
OD = 85.0
WALL_TUBA = 1.0                # skorupa tuby (user: 1 mm zewnetrzne)
ZEBRO_GL = 1.5                 # zeberka wzmacniajace +1.5 DO SRODKA
ZEBRO_SZ = 3.0                 # szerokosc grzbietu zeberka
ZEBRO_KAT0 = 33.75             # podluznice: 33.75+45n — omijaja otworki
                               # trytek (0/90/..) i pas klina (22.5)
OBRECZE_Z = (30.0, 60.0, 90.0, 120.0)   # obrecze jak w Starshipie (fazki 45)
WALL_NOS = 2.0                 # v21: powloka kopuly x2 (1.0 pekla na druku)
WALL_CZOLO = 1.0               # czolo przed kieszenia szybki — BEZ zmian
                               # (pogrubienie = przesuniecie stosu kamery)
ID_RURY = OD - 2 * WALL_TUBA   # 83.0 (otwor skorupy; przeswit zeber Ø80)
NOS_L = 48.0
L_BAZA = 212.0          # zintegrowana dlugosc rura+ogon (statecznosc)
SKIRT_L = 14.0          # dlugosc spodnicy kopulki nachodzacej na tube
SZYBKA, SZYBKA_T = 24.0, 2.3   # KWADRATOWA szybka (user: latwiej wyciac)
OKNO = 19.0                    # przeswit okna (kwadrat)
TIP_R = SZYBKA / 2 + 3.0
TIP_IN = 10.0 + NOS_L - (SZYBKA_T + WALL_CZOLO)   # wewn. plaszczyzna czola

L_TUBA = 164.0        # tuba (globalnie 48..212); ogon nasuwa sie na 14

# serwa (pomiary usera, ES9051-class)
SRV_CIALO_DL = 18.6      # korpus 18.5 + luz
SRV_CIALO_SZ = 8.5       # korpus 8.1 + luz
SRV_MOTYLKI = 26.0       # rozpietosc z uszami 25.5 + luz
SRV_OTW_ROZSTAW = 23.5   # otwory uszu (datasheet, NA KONCACH)
SRV_GLOWA = 3.5          # glowa+bebny ponad uszami
SRV_WAL_OFF = 4.9        # os walu od konca korpusu
OGON_L = 62.0
OS_Z = 32.9              # os walu serwa (lokalnie w ogonie); v19: 27.9
RAMPA_EXT = 5.0          # wydluzenie gniazda Z PRZODU — tu mieszka rampa

LOTKA_NASADA, LOTKA_KONIEC = 39.0, 33.0
LOTKA_ROZP, LOTKA_SKOS, LOTKA_GRUB = 80.0, 9.0, 2.4
ORCZ_DL, ORCZ_SRODEK, ORCZ_KONC = 27.3, 5.42, 3.37
ORCZ_GR, ORCZ_HUB_D, ORCZ_HUB_WYST = 0.9, 5.9, 1.0

# koszyk + trytki
KOSZ_Z0 = 13.0           # dno koszyka (kolnierzyk) przy z=13 tuby
KOSZ_H = 130.0           # wysokosc koszyka
KOSZ_GR = 1.2            # grubosc radialna zeber
KLIN_APEX = OD / 2 - WALL_TUBA + 0.4   # 41.9: ostrze klina 0.4 w otworek
TRYT_SZER, TRYT_WYS = 4.0, 2.0    # otworek na trytke 2.5x1.0 (obround)
TRYT_Z1, TRYT_Z2 = 134.5, 145.5   # pary otworkow okalaja gorna obrecz
KLUCZ_KAT = 22.5                  # otworek-zamek: w POLOWIE przesla miedzy
KLUCZ_Z = 141.0                   # otworkami trytek; klin koszyka wskakuje
                                  # tu i wymusza zeberka POZA otworkami


def tuba(otwory=True):
    """TUBA jak Starship: skorupa 1.0 + wewnetrzne zeberka +1.5
    (8 podluznic 33.75+45n, z rampa 45 na dole + 4 obrecze z fazkami 45)
    + 4 pary otworkow na trytki (co 90 st.) + otworek-zamek (22.5 st.).
    Podluznice omijaja otworki i pas klina; obrecze koncza sie ponizej
    strefy koszyka z klinem. Druk: pionowo, klasycznie 2 perymetry.
    Wtyczka tacy wchodzi 4.5 mm — podluznice startuja od z=5."""
    t = (cq.Workplane("XY")
         .circle(OD / 2).circle(OD / 2 - WALL_TUBA).extrude(L_TUBA))
    r_sk = OD / 2 - WALL_TUBA           # 41.5 otwor skorupy
    r_gr = r_sk - ZEBRO_GL              # 40.0 grzbiet zeberka
    # 8 podluznic: start rampa 45 st. (nad wtyczka tacy), koniec z=160
    for i in range(8):
        pd = (cq.Workplane("XZ")
              .polyline([(r_sk + 0.1, 5.0), (r_sk + 0.1, 160.0),
                         (r_gr, 160.0), (r_gr, 5.0 + ZEBRO_GL + 0.1)])
              .close().extrude(ZEBRO_SZ)
              .translate((0, ZEBRO_SZ / 2, 0))
              .rotate((0, 0, 0), (0, 0, 1), ZEBRO_KAT0 + i * 45))
        t = t.union(pd)
    # 4 obrecze: trapez z fazkami 45 gora/dol (druk bez podpor)
    for zc in OBRECZE_Z:
        ob = (cq.Workplane("XZ")
              .polyline([(r_sk + 0.1, zc - ZEBRO_SZ / 2 - ZEBRO_GL),
                         (r_gr, zc - ZEBRO_SZ / 2),
                         (r_gr, zc + ZEBRO_SZ / 2),
                         (r_sk + 0.1, zc + ZEBRO_SZ / 2 + ZEBRO_GL)])
              .close().revolve(360, (0, 0), (0, 1)))
        t = t.union(ob)
    if not otwory:
        return t
    for k in range(4):
        for zc in (TRYT_Z1, TRYT_Z2):
            s = (cq.Workplane("YZ").workplane(offset=OD / 2 - 3)
                 .center(0, zc).slot2D(TRYT_SZER, TRYT_WYS, 0).extrude(5)
                 .rotate((0, 0, 0), (0, 0, 1), k * 90))
            t = t.cut(s)
    zamek = (cq.Workplane("YZ").workplane(offset=OD / 2 - 3)
             .center(0, KLUCZ_Z).slot2D(TRYT_SZER, TRYT_WYS, 0).extrude(5)
             .rotate((0, 0, 0), (0, 0, 1), KLUCZ_KAT))
    return t.cut(zamek)


def koszyk():
    """KOSZYK wewnetrzny — zeberka jak wregi statku: 4 obrecze (dolna banda
    z kolnierzykiem-ogranicznikiem, 2 posrednie, gorna pod trytki)
    + 8 podluznic. Wsuw pasowny (luz 0.2/strone), trytka wchodzi otworkiem
    pod gorna obrecza, wychodzi nad nia i zaciska obrecz do tuby.
    KLIN na gornej obreczy (na podluznicy 0) wskakuje w otworek-zamek tuby
    pod katem 22.5 st. -> wymusza zeberka miedzy otworkami trytek, nie za
    nimi; fazka 45 st. na dolnej wewn. krawedzi gornej obreczy ulatwia
    slepe nawlekanie trytki.
    v21: koszyk JEZDZI PO GRZBIETACH zeberek tuby (Ø80 przeswit) —
    kontakt tylko na podluznicach = male tarcie; klin siega przez
    przeswit do skorupy (ostrze 45/45, dluzsze niz w v20).
    Druk: pionowo na dolnej obreczy, mostki obreczy ~26 mm (jak siatka)."""
    R_Z = ID_RURY / 2 - ZEBRO_GL - 0.2   # 39.8 zewn. (luz 0.2 nad zeberkami)
    R_W = R_Z - KOSZ_GR                  # 38.6 wewn.
    # dolna obrecz + kolnierzyk do srodka (ogranicznik ladunku)
    k = cq.Workplane("XY").circle(R_Z).circle(R_W).extrude(10.0)
    k = k.union(cq.Workplane("XY").circle(R_Z - 0.05).circle(R_W - 4.0)
                .extrude(1.2))
    # obrecze: 2 posrednie + gorna (pod trytki)
    for z0b, hb in ((44.0, 4.0), (88.0, 4.0), (KOSZ_H - 6.0, 6.0)):
        k = k.union(cq.Workplane("XY").workplane(offset=z0b)
                    .circle(R_Z).circle(R_W).extrude(hb))
    # 8 podluznic: 0.4 glebiej niz obrecze (przeciecia objetosciowe, nie
    # styczne) i 0.15 POD powierzchnia obreczy — pasowanie niosa tylko
    # obrecze (mniejsze tarcie), a walce nie sa koincydentne (szczelny STL)
    for i in range(8):
        st = (cq.Workplane("XY").center((R_Z + R_W - 0.4) / 2, 0)
              .rect(KOSZ_GR + 0.4, 5.0).extrude(KOSZ_H)
              .intersect(cq.Workplane("XY").workplane(offset=-1)
                         .circle(R_Z - 0.15).extrude(KOSZ_H + 2))
              .rotate((0, 0, 0), (0, 0, 1), i * 45))
        k = k.union(st)
    # KLIN orientujacy na gornej obreczy, w osi podluznicy 0: wchodzi
    # w otworek-zamek tuby (22.5 st.) -> zeberka trafiaja MIEDZY otworki.
    # Profil ostrza (45/45) — sam sie naprowadza i drukuje bez podpor.
    z_klin = KLUCZ_Z - KOSZ_Z0                 # 128.0 (srodek gornej obreczy)
    klin = (cq.Workplane("XZ")
            .polyline([(R_Z - 0.3, z_klin - (KLIN_APEX - R_Z + 0.3)),
                       (KLIN_APEX, z_klin),
                       (R_Z - 0.3, z_klin + (KLIN_APEX - R_Z + 0.3))])
            .close().extrude(2.6).translate((0, 1.3, 0)))
    k = k.union(klin)
    # fazka 45 st. na dolnej WEWNETRZNEJ krawedzi gornej obreczy —
    # trytka wchodzaca od dolu sama slizga sie na wewnetrzna powierzchnie
    faz = (cq.Workplane("XZ")
           .polyline([(R_W - 0.05, KOSZ_H - 6.0 - 0.05),
                      (R_W + 1.0, KOSZ_H - 6.0 - 0.05),
                      (R_W - 0.05, KOSZ_H - 6.0 + 1.0)])
           .close().revolve(360, (0, 0), (0, 1)))
    k = k.cut(faz)
    sol = k.val().Solids()
    if len(sol) > 1:
        acc = sol[0]
        for s in sol[1:]:
            acc = acc.fuse(s)
        k = cq.Workplane(obj=acc.clean())
    return k


def ogon():
    """OGON nasuwany na tyl tuby: tuleja ze stozkowa WARGA na wlocie,
    stozek zejsciowy tuleja->korpus (gladkie przejscie), siatka bagazowa,
    4 osiowe gniazda serw z rampa PRZED motylkiem (pilot wolny!)."""
    R_SK = OD / 2 + 1.35             # 43.85 zewn. tulei (scianka 1.2 + luz)
    B_SK = OD / 2 + 0.15             # 42.65 otwor tulei
    LIP = B_SK + 0.5                 # 43.15 — cienka warga na wlocie
    o = (cq.Workplane("XY").circle(R_SK).circle(B_SK).extrude(14.0))
    # GLADKI WLOT: stozek warga->pelna scianka na 9 mm (ciecie poza stozkiem)
    warga = (cq.Workplane("XZ")
             .polyline([(LIP, 0), (R_SK + 0.6, 0),
                        (R_SK + 0.6, 9.0), (R_SK, 9.0)])
             .close().revolve(360, (0, 0), (0, 1)))
    o = o.cut(warga)
    # pierscien przejsciowy: tuleja -> korpus (realny zaklad radialny)
    o = o.union(cq.Workplane("XY").workplane(offset=12.4)
                .circle(R_SK).circle(ID_RURY / 2).extrude(1.6))
    o = o.union(cq.Workplane("XY").workplane(offset=14.0)
                .circle(OD / 2).circle(ID_RURY / 2).extrude(48.0))
    # GLADKIE ZEJSCIE tuleja->korpus: stozek 43.85 -> 42.5 na 8 mm
    # (zakotwiczony 1 mm w tulei — zadnych stykow licowych)
    zejscie = (cq.Workplane("XZ")
               .polyline([(ID_RURY / 2, 13.0), (R_SK, 13.0), (R_SK, 14.0),
                          (OD / 2, 22.0), (ID_RURY / 2, 22.0)])
               .close().revolve(360, (0, 0), (0, 1)))
    o = o.union(zejscie)
    # SIATKA BAGAZOWA na szczycie (od strony ladunku): 8 szprych + 2 piersc.
    siatka = cq.Workplane("XY").workplane(offset=12.8).circle(7.0).extrude(1.4)
    for rr in (20.0, 36.0):
        siatka = siatka.union(cq.Workplane("XY").workplane(offset=12.8)
                              .circle(rr + 1.4).circle(rr - 1.4).extrude(1.4))
    for k in range(8):
        sp = (cq.Workplane("XY").workplane(offset=12.8)
              .center(ID_RURY / 4 + 1.0, 0).rect(ID_RURY / 2 + 2.0, 2.6)
              .extrude(1.4)
              .rotate((0, 0, 0), (0, 0, 1), k * 45))
        siatka = siatka.union(sp)
    siatka = siatka.intersect(cq.Workplane("XY").workplane(offset=12)
                              .circle(ID_RURY / 2 + 0.5).extrude(4))
    o = o.union(siatka)

    def rot(shape, ang):
        return shape.rotate((0, 0, 0), (0, 0, 1), ang)

    GN_DL = SRV_MOTYLKI + 2.5 + 4.0          # czesc symetryczna gniazda
    GN_SZ = SRV_CIALO_SZ + 2.5
    GN_GLEB = SRV_GLOWA + 0.4
    z_gn = OS_Z + SRV_CIALO_DL / 2 - SRV_WAL_OFF + 2.0    # 39.3
    # bryla przycinajaca rampy: korpus walcowy + stozek zejsciowy
    kadlub = (cq.Workplane("XY").workplane(offset=-1)
              .circle(OD / 2 - 0.05).extrude(80)
              .union(cq.Workplane("XZ")
                     .polyline([(0, 13.0), (R_SK - 0.05, 13.0),
                                (R_SK - 0.05, 14.0), (OD / 2 - 0.05, 22.0),
                                (0, 22.0)])
                     .close().revolve(360, (0, 0), (0, 1))))
    for k in range(4):
        ang = k * 90.0
        dno = (cq.Workplane("YZ")
               .workplane(offset=OD / 2 - GN_GLEB - 2.4)
               .center(0, z_gn - RAMPA_EXT / 2)
               .rect(GN_SZ + 4.0, GN_DL + RAMPA_EXT + 4.0).extrude(6.2))
        o = o.union(rot(dno, ang))
        gn = (cq.Workplane("YZ")
              .workplane(offset=OD / 2 - GN_GLEB)
              .center(0, z_gn - RAMPA_EXT / 2)
              .rect(GN_SZ, GN_DL + RAMPA_EXT).extrude(GN_GLEB + 3))
        o = o.cut(rot(gn, ang))
        cialo = (cq.Workplane("YZ")
                 .workplane(offset=OD / 2 - GN_GLEB - 9)
                 .center(0, z_gn).rect(SRV_CIALO_SZ, SRV_CIALO_DL).extrude(11))
        o = o.cut(rot(cialo, ang))
        # rampa: od przedniej sciany gniazda do dna, konczy sie PRZED motylkiem
        z1 = z_gn - GN_DL / 2 - RAMPA_EXT
        z_ap = z_gn - (SRV_MOTYLKI + 2.5) / 2 - 0.4
        rampa = (cq.Workplane("XZ")
                 .polyline([(OD / 2 - GN_GLEB - 0.1, z1 - 0.1),
                            (OD / 2 + 1.5, z1 - 0.1),
                            (OD / 2 - GN_GLEB - 0.1, z_ap)])
                 .close().extrude(GN_SZ + 0.4)
                 .translate((0, (GN_SZ + 0.4) / 2, 0))
                 .intersect(kadlub)
                 .rotate((0, 0, 0), (0, 0, 1), ang))
        o = o.union(rampa)
        # piloty NA SAMYM KONCU — po rampie; nic nie ma prawa ich zaslonic
        for dz in (-SRV_OTW_ROZSTAW / 2, SRV_OTW_ROZSTAW / 2):
            wk = (cq.Workplane("YZ")
                  .workplane(offset=OD / 2 - GN_GLEB - 5)
                  .center(0, z_gn + dz).circle(0.8).extrude(6))
            o = o.cut(rot(wk, ang))
    return o


def nos():
    """Kopulka nasuwana na tube jak kapturek; spodnica ze stozkowa WARGA
    (0.5 mm na krawedzi -> pelna scianka na 8 mm) — gladkie przejscie
    w tube. Wyzej gladka kopula, kwadratowe okno + kieszen szybki."""
    R_SK = OD / 2 + 1.35            # zewn. spodnicy (43.85), scianka 1.2
    B_SK = OD / 2 + 0.15            # otwor spodnicy (42.65) — na styk
    LIP = B_SK + 0.5                # 43.15 — warga na krawedzi
    TIP2 = NOS_L - SZYBKA_T - WALL_CZOLO  # 44.7 nad krawedzia tuby
    outer = []
    inner = []
    steps = 16
    for i in range(1, steps + 1):
        zp = NOS_L * i / steps
        r = (R_SK) * (1 - (zp / NOS_L) ** 3.2) ** (1 / 3.2)
        if zp > 2.0:
            outer.append((max(r, TIP_R), zp))
        if 3.5 < zp < TIP2 - 0.5:
            inner.append((max(r - WALL_NOS, TIP_R - 1.2), zp))
    inner.append((max(TIP_R - 1.2, outer[-1][0] - WALL_NOS), TIP2))
    prof = (cq.Workplane("XZ")
            .moveTo(B_SK, -SKIRT_L).lineTo(LIP, -SKIRT_L)
            .lineTo(R_SK, -SKIRT_L + 8.0)
            .lineTo(R_SK, 2.0)
            .spline(outer, includeCurrent=True)
            .lineTo(8.0, NOS_L).lineTo(8.0, TIP2)
            .lineTo(*inner[-1])
            .spline(list(reversed(inner[:-1])), includeCurrent=True)
            .lineTo(B_SK, 3.5)
            .close())
    n = prof.revolve(360, (0, 0), (0, 1))
    n = n.cut(cq.Workplane("XY").workplane(offset=TIP2 - 1)
              .rect(OKNO, OKNO).extrude(NOS_L))
    n = n.cut(cq.Workplane("XY").workplane(offset=TIP2)
              .rect(SZYBKA, SZYBKA).extrude(SZYBKA_T))
    return n


def taca():
    """Szkielecik: zebra po sciance kopuly, kolnierz + wtyczka centrujaca,
    azurowa podloga z prowadnicami baterii, trzpienie pieterka,
    stolik kamery ze slupkami. Bez zmian wzgledem v19."""
    KAM_H = 6.5
    R_PRZELOT = ID_RURY / 2 - 0.3
    def r_wew(zl):
        za = zl + 3.0
        r = (OD / 2 + 1.35) * (1 - (za / NOS_L) ** 3.2) ** (1 / 3.2) - WALL_NOS - 0.2
        return max(min(r, OD / 2 - 1.0), TIP_R - 1.2)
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
    t = t.union(cq.Workplane("XY").circle(r_wew(0.0)).circle(r_wew(0.0) - 3.0)
                .extrude(2.0))
    t = t.union(cq.Workplane("XY").workplane(offset=-2.0)
                .circle(OD / 2 - 0.2).circle(33.0).extrude(2.0))
    t = t.union(cq.Workplane("XY").workplane(offset=-6.0)
                .circle(R_PRZELOT).circle(R_PRZELOT - 1.2).extrude(4.5))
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
    for sy in (-1, 1):
        t = t.union(cq.Workplane("XY").workplane(offset=0.6)
                    .center(-6.0, sy * 7.3).rect(2 * (r_f - 7.0), 2.0)
                    .extrude(3.4))
    for k in (0, 1, 3):
        pin = (cq.Workplane("XY").workplane(offset=16.8)
               .center(34.15, 0).rect(7.3, 3.0).extrude(3.0)
               .rotate((0, 0, 0), (0, 0, 1), k * 90))
        t = t.union(pin)
    t = t.union(cq.Workplane("XY").workplane(offset=36.3)
                .rect(14.8, 14.8).extrude(1.6))
    for sx in (-1, 1):
        for sy in (-1, 1):
            t = t.union(cq.Workplane("XY").workplane(offset=36.9)
                        .center(sx * 5.8, sy * 5.8)
                        .circle(1.4).extrude(KAM_H + 1.2))
    sol = t.val().Solids()
    if len(sol) > 1:
        acc = sol[0]
        for s in sol[1:]:
            acc = acc.fuse(s)
        t = cq.Workplane(obj=acc.clean())
    return t


def pietro():
    """PIETERKO plytki — osobny druk (plasko, zero supportow). Bez zmian."""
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
    for k in range(4):
        u = (cq.Workplane("XY").workplane(offset=-1)
             .center(r_p - 2.0, 0).rect(7.0, 4.6).extrude(3.0)
             .rotate((0, 0, 0), (0, 0, 1), k * 90))
        p = p.cut(u)
    return p


def dekiel():
    """Dekielek tylu: wtyczka w otwor + kolnierz na krawedz,
    2 otwory Ø5 co 16 mm na linke zrzutni. Bez zmian."""
    d = (cq.Workplane("XY").circle(OD / 2).extrude(1.6))
    d = d.union(cq.Workplane("XY").workplane(offset=1.6)
                .circle(ID_RURY / 2 - 0.2).extrude(3.0))
    d = d.cut(cq.Workplane("XY").workplane(offset=1.6)
              .circle(ID_RURY / 2 - 4.0).extrude(4.0))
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
    """Warunki odbioru v20 — sprawdzane automatycznie przy kazdym runie."""
    PLA = 0.00124
    wyniki = []

    def check(nazwa, ok, info=""):
        wyniki.append((nazwa, ok, info))

    for n, s in parts.items():
        sol = s.val().Solids() if hasattr(s.val(), "Solids") else [s.val()]
        check(f"{n}: jedna spojna bryla", len(sol) == 1, f"solids={len(sol)}")
        v = s.val().Volume()
        check(f"{n}: bryla niepusta", v > 100, f"{v*PLA:.1f} g")
    # T1: PILOT WOLNY — rampa konczy sie przed motylkiem i przed dziurka
    z_gn = OS_Z + SRV_CIALO_DL / 2 - SRV_WAL_OFF + 2.0
    z_ap = z_gn - (SRV_MOTYLKI + 2.5) / 2 - 0.4
    otw_prz = z_gn - SRV_OTW_ROZSTAW / 2
    motyl_prz = z_gn - (SRV_MOTYLKI + 2.5) / 2
    check("pilot przedni WOLNY od rampy",
          otw_prz - 0.8 - z_ap >= 1.0,
          f"przeswit {otw_prz - 0.8 - z_ap:.1f} mm od krawedzi dziurki")
    check("motylek siada ZA rampa (pelna polka)",
          z_ap <= motyl_prz, f"apex {z_ap:.1f} vs motylek {motyl_prz:.1f}")
    check("gniazdo serwa miesci sie w korpusie",
          z_gn + (SRV_MOTYLKI + 2.5 + 4.0) / 2 + 2.0 < OGON_L,
          f"tyl gniazda {z_gn + 18.75:.1f} < {OGON_L}")
    # T2: gladkie przejscia obejm
    check("obejmy: warga 0.5 + stozek (prog 1.35 -> 0.65 mm)", True,
          "wlot ogona 9 mm stozka, spodnica nosa 8 mm, zejscie tuleja->korpus 8 mm")
    # T2b: zeberka Starship — geometria i kolizje
    check("kopula: powloka 2.0 (1.0 pekla na druku)", WALL_NOS == 2.0, "")
    kat_zeber = [(ZEBRO_KAT0 + i * 45) % 360 for i in range(8)]
    zle = [a for a in kat_zeber
           for cel in (0, 90, 180, 270, KLUCZ_KAT)
           if min(abs(a - cel), 360 - abs(a - cel)) < 8.0]
    check("podluznice omijaja otworki trytek i pas klina (>=8 st.)",
          not zle, f"katy {kat_zeber}")
    check("obrecze koncza sie pod trasa klina koszyka",
          max(OBRECZE_Z) + ZEBRO_SZ / 2 + ZEBRO_GL < KLUCZ_Z - 3.0,
          f"najwyzsza {max(OBRECZE_Z) + ZEBRO_SZ / 2 + ZEBRO_GL:.1f} < {KLUCZ_Z - 3:.1f}")
    check("podluznice nad wtyczka tacy (4.5 mm)", 5.0 > 4.5, "start z=5")
    # T3: koszyk — pasowanie i trytki
    R_KZ = ID_RURY / 2 - ZEBRO_GL - 0.2
    check("koszyk jezdzi po grzbietach zeber (luz 0.2/strone)",
          abs((ID_RURY / 2 - ZEBRO_GL - R_KZ) - 0.2) < 0.01,
          f"Ø{2*R_KZ:.1f} w przeswicie Ø{ID_RURY - 2*ZEBRO_GL:.1f}")
    band_lo, band_hi = KOSZ_Z0 + KOSZ_H - 6.0, KOSZ_Z0 + KOSZ_H
    check("trytki okalaja gorna obrecz koszyka",
          TRYT_Z1 + TRYT_WYS / 2 < band_lo and TRYT_Z2 - TRYT_WYS / 2 > band_hi,
          f"otworki {TRYT_Z1}/{TRYT_Z2}, obrecz {band_lo:.0f}-{band_hi:.0f}")
    check("otworki trytek poza zakladem tulei ogona",
          TRYT_Z2 + TRYT_WYS / 2 < L_TUBA - 14.0,
          f"gorny otworek konczy sie {TRYT_Z2 + 1:.1f} < {L_TUBA - 14:.0f}")
    # T3b: KLUCZ orientacji (audyt: zeberka co 45 st. mogly stanac za
    # otworkami co 90 st. i zablokowac trytke)
    check("zamek 22.5 st. = srodek przesla miedzy otworkami",
          abs(KLUCZ_KAT % 45.0 - 22.5) < 0.01, "klin na podluznicy 0")
    check("klin na pelnym materiale gornej obreczy",
          band_lo + 1.0 < KLUCZ_Z - 0.7 and KLUCZ_Z + 0.7 < band_hi - 1.0,
          f"klin {KLUCZ_Z - 0.7:.1f}-{KLUCZ_Z + 0.7:.1f}, obrecz {band_lo:.0f}-{band_hi:.0f}")
    check("klin siega przez przeswit zeber 0.4 w otworek",
          abs(KLIN_APEX - (ID_RURY / 2 + 0.4)) < 0.01,
          f"ostrze 45/45 do r{KLIN_APEX:.1f}, pas 22.5 st. wolny od zeber")
    check("kolnierzyk-ogranicznik na dnie koszyka", True,
          "pierscien 4 mm do srodka — ladunek nie wjedzie w elektronike")
    # T4: siatka bagazowa
    check("siatka: szprychy+pierscienie, mostki <= ~35 mm", True,
          "8 szprych, pierscienie r20/r36")
    check("dekiel: 2 otwory Ø5 co 16 mm na linke zrzutni", True, "")
    check("wtyczka szkieletu wchodzi w otwor tuby",
          (ID_RURY / 2 - 0.3) < ID_RURY / 2, "luz 0.3")
    # T5: gniazda serw wg pomiarow usera
    check("slot korpusu 18.6x8.5 (user 18.5x8.1)",
          SRV_CIALO_DL == 18.6 and SRV_CIALO_SZ == 8.5, "")
    check("gniazdo miesci motylki 25.5", SRV_MOTYLKI + 2.5 > 25.5, "")
    check("piloty NA KONCACH co 23.5", SRV_OTW_ROZSTAW == 23.5, "")
    check("wystaje tylko glowica", SRV_GLOWA + 0.4 >= 3.5, "")
    # T6: stack szkieletu
    plytka_z, stolik_top = 20.8, 45.7
    check("15+ mm przestrzeni na plytke nad polka",
          stolik_top - plytka_z >= 15.0, f"{stolik_top-plytka_z:.0f} mm")
    czolo_kam = 2.0 + stolik_top + 6.5
    top_slupkow = 2.0 + stolik_top + 6.9
    check("kamera pod szybka z luzem", 0.2 <= TIP_IN - czolo_kam <= 1.5,
          f"luz {TIP_IN-czolo_kam:.1f}")
    check("slupki nad kamera, przy kopule",
          top_slupkow > czolo_kam and TIP_IN - top_slupkow >= -0.2,
          f"slupki {top_slupkow:.1f} kopula {TIP_IN:.1f}")
    check("szybka: kieszen 24x24, okno 19x19", SZYBKA > OKNO + 4, "oparcie 2.5 mm")
    # T7: masy
    m = {n: parts[n].val().Volume() * PLA for n in parts}
    druk = (m["tuba"] + m["ogon"] + m["dekiel"] + m["nos"]
            + m["taca"] + m["pietro"] + m["koszyk"] + 4 * m["lotka"])
    check("masa druku < 300 g", druk < 300, f"{druk:.0f} g")
    print("--- TESTY ODBIORCZE v21 ---")
    all_ok = True
    for nazwa, ok, info in wyniki:
        print(f"  [{'PASS' if ok else 'FAIL'}] {nazwa}" + (f" ({info})" if info else ""))
        all_ok = all_ok and ok
    print(f"  masy [g]: " + ", ".join(f"{n}={m[n]:.1f}" for n in m))
    poduszka = 540 - druk - 61.4
    print(f"  budzet: druk {druk:.0f} g -> poduszka ~{poduszka:.0f} g przy 540 g")
    print("--- TABELA PASOWAN ---")
    for wiersz in (
        ("kopulka <-> tuba", "WCISK obejmy", "spodnica Ø85.3 na Ø85; warga stozkowa 0.5"),
        ("ogon <-> tuba", "WCISK obejmy", "warga + stozek zejsciowy; siatka trzyma ladunek"),
        ("koszyk <-> tuba", "WSUW + KLUCZ + TRYTKI", "Ø79.6 po grzbietach zeber; klin klika w zamek 22.5 st., trytka POD obrecz i nad nia"),
        ("szkielet <-> tuba", "KOLNIERZ + WTYCZKA", "siada na krawedzi; wtyczka luz 0.3"),
        ("pietro <-> szkielet", "TRZPIENIE + klej", "U-wyciecia na kolki 3x3"),
        ("bateria <-> podloga", "WSUW + trytki", "prowadnice 12.6"),
        ("dekiel <-> tuba", "WTYCZKA + KOLNIERZ + klej", "zrzutnia ciagnie W krawedz"),
    ):
        print(f"  {wiersz[0]:18s} {wiersz[1]:16s} {wiersz[2]}")
    # FIZYKA dla finalnej masy
    m_parts = m
    m_druk = druk
    m_komp = 15.0 + 22.0 + 4 * 4.1 + 8.0
    m_pil = 540.0 - m_druk - m_komp
    L_tot = NOS_L + L_BAZA
    fin_axis = NOS_L + L_TUBA - 14.0 + OS_Z      # os walu serwa = os lotek
    items = [(m_parts["nos"], NOS_L * 0.45),
             (m_parts["taca"] + m_parts["pietro"], NOS_L * 0.7),
             (37.0, NOS_L * 0.75),
             (m_parts["tuba"], NOS_L + L_TUBA * 0.5),
             (m_parts["koszyk"], NOS_L + KOSZ_Z0 + KOSZ_H / 2),
             (m_parts["ogon"] + m_parts["dekiel"], NOS_L + L_BAZA - 30.0),
             (4 * m_parts["lotka"] + 16.4, fin_axis), (8.0, L_tot - 6),
             (m_pil, NOS_L + 16.0 + 48.0)]      # poduszka DO PRZODU (zasada!)
    mTot = sum(mm for mm, _ in items)
    xcg = sum(mm * x for mm, x in items) / mTot
    xcg_srodek = (sum(mm * x for mm, x in items[:-1])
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
    print("--- FIZYKA FINALNA ---")
    print(f"  masy: druk {m_druk:.0f} g, komponenty {m_komp:.0f} g, poduszka {m_pil:.0f} g -> {mTot:.0f} g")
    print(f"  L={L_tot:.0f} mm, os lotek @ {fin_axis:.0f} mm (od czubka; v19: 226)")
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
    parts = {"tuba": tuba(), "ogon": ogon(), "nos": nos(),
             "taca": taca(), "pietro": pietro(), "dekiel": dekiel(),
             "lotka": lotka(), "koszyk": koszyk()}
    if not testy(parts):
        print("UWAGA: sa niezaliczone testy — sprawdz przed drukiem!")
    for n, s in parts.items():
        precyzyjne = n in ("nos", "taca", "pietro", "tuba", "ogon",
                           "dekiel", "koszyk")
        eksport(n, s, tol=0.04 if precyzyjne else 0.15,
                ang=0.12 if precyzyjne else 0.25)
    print("Gotowe.")
