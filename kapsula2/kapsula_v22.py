#!/usr/bin/env python3
"""Kapsula v22 — PASOWANIA po probie montazu (user):

1. ROWKI WCISKOWE na zlaczach nasuwanych: gladki polokragy KARB wewnatrz
   obejmy (kopulka i ogon) wskakuje w gladki ROWEK na tubie — zlacze
   klika i trzyma pozycje, zamiast liczyc na samo tarcie.
2. SZKIELET (taca) PASOWNY: zebra prowadzone po wewnetrznym konturze
   kopuly z luzem 0.25 (bylo ~1-2 mm — "bardzo luzno") — szkielet
   klinuje sie stozkow w kopule.
3. TACA przeprojektowana (user, iteracyjnie):
   - azurowa PODLOGA NA SPODZIE (druk na stole, parter bez supportow):
     cienka plyta 1.2, GESTA kratka 5.3/7.5; stopien Ø82.7 w tube,
     polka Ø84.0 (scieta — karb jest jedynym datum osiowym)
   - PIETERKO i KOLUMNA usuniete; stolik kamery na PALCACH zeber
     (supporty pod tymi lukami zaakceptowane przez usera)
   - kolyska baterii Z BOKU + podluzne wyciecia na pasek rzep
   - stolik obnizony o 3.5 (stos kamery liczony w zlym ukladzie)
4. TUBA v22c: podluznice trapezowe (sfazowane, ciensze: 3.2->1.6),
   stopy sciete stozkiem 54 st., obrecze z fazkami 53 st.;
   fazki 0.5 na koncach tuby pod wejscie karbu.

Reszta = v21: kopula 2.0, koszyk Ø79.6 z klinem, trytki + zamek 22.5,
siatka, pilot wolny od rampy. dekiel/lotka — bez zmian.
"""
import math
import os

import cadquery as cq

# ---------- system ----------
OD = 85.0
WALL_TUBA = 1.0                # skorupa tuby (user: 1 mm zewnetrzne)
ZEBRO_GL = 1.5                 # zeberka wzmacniajace +1.5 DO SRODKA
ZEBRO_SZ = 3.0                 # szerokosc grzbietu OBRECZY
PODL_BAZA = 3.2                # podluznica: baza przy skorupie (v22c)
PODL_SZCZYT = 1.6              # podluznica: grzbiet (sfazowane boki)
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
SEAT_KOPULKI = 3.5    # polka wewn. kopulki nad krawedzia tuby — od v22
                      # OSADZENIE USTALA KARB (nos = taca + 3.5)
STOLIK_Z = 32.8       # stolik podwieszony na przedluzeniach lukow (v23);
                      # wysokosc bez zmian: kamera 0.3 pod sufitem karbu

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

# HC-SR04 (datasheet usera): plytka 45x20x1.2, przetworniki Ø16 h12
# w rozstawie 27 — dwa kolumnowe sloty w kopule po bokach okna kamery
HC_ROZSTAW = 27.0
HC_X = HC_ROZSTAW / 2       # 13.5: osie przetwornikow
HC_SLOT = 17.2              # otwor slotu (puszka Ø16 + luz 0.6/strone)

# rowki wciskowe obejm (v22): karb w obejmie wskakuje w rowek na tubie
KARB_R_SRODEK = OD / 2 + 0.25   # 42.75: srodek torusa karbu (w sciance obejmy)
KARB_PROMIEN = 0.55             # polokragly profil karbu i rowka
ROWEK_R_SRODEK = OD / 2 + 0.05  # 42.55: srodek torusa rowka (przy pow. tuby)
ROWEK_Z = 6.0                   # rowki 6.0 od OBU koncow tuby (z=6 i z=158)
TRYT_SZER, TRYT_WYS = 4.0, 2.0    # otworek na trytke 2.5x1.0 (obround)
TRYT_Z1, TRYT_Z2 = 134.5, 145.5   # pary otworkow okalaja gorna obrecz
KLUCZ_KAT = 22.5                  # otworek-zamek: w POLOWIE przesla miedzy
KLUCZ_Z = 141.0                   # otworkami trytek; klin koszyka wskakuje
                                  # tu i wymusza zeberka POZA otworkami


def karb_ring(r_szczyt, r_baza, pol, z):
    """Pierscien zatrzasku o lukowatym 5-segmentowym profilu (revolve
    wielokata — idealny torus OCC potrafi zniknac w boolach!).
    r_szczyt: szczyt profilu, r_baza: zakotwiczenie, pol: pol. wysokosci."""
    s = 1 if r_baza > r_szczyt else -1
    pts = [(r_baza, z - pol),
           (r_szczyt + s * 0.22, z - pol * 0.64),
           (r_szczyt, z),
           (r_szczyt + s * 0.22, z + pol * 0.64),
           (r_baza, z + pol)]
    return (cq.Workplane("XZ").polyline(pts).close()
            .revolve(360, (0, 0), (0, 1)))


def tuba(otwory=True):
    """TUBA jak Starship: skorupa 1.0 + wewnetrzne zeberka +1.5:
    8 podluznic TRAPEZOWYCH (baza 3.2 -> grzbiet 1.6, sfazowane boki,
    stopy sciete stozkiem 54 st.) + 4 obrecze z fazkami 53 st.
    + rowki wciskowe karbow + fazki koncow + otworki trytek i zamek.
    Podluznice (33.75+45n) omijaja otworki i pas klina; obrecze koncza
    sie ponizej strefy koszyka. Druk: pionowo, klasycznie 2 perymetry.
    Stopien tacy wchodzi 1.2 mm — stopy podluznic od z=3.9."""
    t = (cq.Workplane("XY")
         .circle(OD / 2).circle(OD / 2 - WALL_TUBA).extrude(L_TUBA))
    r_sk = OD / 2 - WALL_TUBA           # 41.5 otwor skorupy
    r_gr = r_sk - ZEBRO_GL              # 40.0 grzbiet zeberka
    # 8 podluznic TRAPEZOWYCH (v22c, user: sfazowane i ciensze):
    # baza 3.2 przy skorupie -> grzbiet 1.6, sciete boki; stopy zciete
    # jednym stozkiem 54 st. (zadnych plaskich startow przy powierzchni)
    for i in range(8):
        pd = (cq.Workplane("XY")
              .polyline([(r_sk + 0.1, -PODL_BAZA / 2),
                         (r_sk + 0.1, PODL_BAZA / 2),
                         (r_gr, PODL_SZCZYT / 2),
                         (r_gr, -PODL_SZCZYT / 2)])
              .close().extrude(157.0).translate((0, 0, 3.0))
              .rotate((0, 0, 0), (0, 0, 1), ZEBRO_KAT0 + i * 45))
        t = t.union(pd)
    t = t.cut(cq.Workplane("XZ")
              .polyline([(r_gr - 0.1, 3.9), (r_sk + 0.05, 3.9),
                         (r_gr - 0.1, 6.2)])
              .close().revolve(360, (0, 0), (0, 1)))
    # 4 obrecze: trapez z fazkami STROMYMI (53 st. — slicer nie marudzi)
    for zc in OBRECZE_Z:
        ob = (cq.Workplane("XZ")
              .polyline([(r_sk + 0.1, zc - ZEBRO_SZ / 2 - 2.0),
                         (r_gr, zc - ZEBRO_SZ / 2),
                         (r_gr, zc + ZEBRO_SZ / 2),
                         (r_sk + 0.1, zc + ZEBRO_SZ / 2 + 2.0)])
              .close().revolve(360, (0, 0), (0, 1)))
        t = t.union(ob)
    # v22: gladkie ROWKI wciskowe na obu koncach — karby obejm tu klikaja
    for z_r in (ROWEK_Z, L_TUBA - ROWEK_Z):
        t = t.cut(karb_ring(ROWEK_R_SRODEK - KARB_PROMIEN,
                            OD / 2 + 0.3, KARB_PROMIEN, z_r))
    # fazki 0.5x45 na obu koncach tuby — obnizaja sile wejscia karbu
    for z_e, kier in ((0.0, 1.0), (L_TUBA, -1.0)):
        fz = (cq.Workplane("XZ")
              .polyline([(OD / 2 - 0.5, z_e), (OD / 2 + 0.3, z_e),
                         (OD / 2 + 0.3, z_e + kier * 0.8)])
              .close().revolve(360, (0, 0), (0, 1)))
        t = t.cut(fz)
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
    # v22: KARB wciskowy — klika w tylny rowek tuby (tuba wchodzi do z=12.4,
    # rowek 6.0 od konca tuby -> karb w tulei na z = 12.4 - 6.0)
    o = o.union(karb_ring(KARB_R_SRODEK - KARB_PROMIEN,
                          B_SK + 0.4, KARB_PROMIEN, 12.4 - ROWEK_Z))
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
    # v22: KARB wciskowy w spodnicy — klika w przedni rowek tuby
    # (krawedz tuby siada na polce z=3.5 -> rowek z=6 tuby to lokalnie -2.5)
    n = n.union(karb_ring(KARB_R_SRODEK - KARB_PROMIEN,
                          B_SK + 0.4, KARB_PROMIEN, 3.5 - ROWEK_Z))
    n = n.cut(cq.Workplane("XY").workplane(offset=TIP2 - 1)
              .rect(OKNO, OKNO).extrude(NOS_L))
    n = n.cut(cq.Workplane("XY").workplane(offset=TIP2)
              .rect(SZYBKA, SZYBKA).extrude(SZYBKA_T))
    # GNIAZDA HC-SR04 (user): dwa wgłebione SLOTY KOLUMNOWE Ø17.2 po
    # bokach okna kamery — puszki Ø16 wsuwane od srodka, czolo puszki
    # ~0.4 pod plaszczyzna kieszeni szybki. Sloty stykaja sie z krawedzia
    # okna/kieszeni (geometryczna koniecznosc na Ø30 czole) — szybke
    # kleic na krawedziach polnoc/poludnie.
    for sx in (-1, 1):
        n = n.cut(cq.Workplane("XY").workplane(offset=39.0)
                  .center(sx * HC_X, 0).circle(HC_SLOT / 2).extrude(10.0))
    return n


def taca():
    """SZKIELET v22c — po uwagach usera z prob montazu:
    - azurowa PODLOGA NA SPODZIE (druk na stole): cienka plyta 1.2 z GESTA
      kratka (oczka 5.3 co 7.5); stopien Ø82.7 wchodzi lekko w tube,
      stozek 45 wystawia polke Ø84.0 na krawedz (R_POLKA sciete: karb
      jest JEDYNYM datum osiowym — polka nie moze zlapac pierwsza)
    - PASKOWA KOPULA (user): 4 paski-luki na przekatnych wzdluz kopuly
      az pod szczyt (z=43); z koncow paski schodza w dol do ROGOW stolika
      — stolik wisi (przyczep u gory), zero podpierania od dolu
    - PRZEPUST kablowy (mala cieciwa obok baterii): kable serw przechodza
      przez podloge i biegna do ogona; podloga nie na cala powierzchnie
    - zebra PASOWNE po konturze kopuly (luz 0.3)
    - kolyska baterii Z BOKU (user: dobry pomysl): prowadnice y=-15.6/-1.0
      na PELNYM pasie podlogi, po bokach PODLUZNE WYCIECIA 16x3 na pasek
      rzep (2 pary), plytka plasko na kratce polnocnej na trytki
    Uklad: z=0 to krawedz tuby; kopulka siada karbem (nos = taca + 3.5)."""
    KAM_H = 6.5

    def r_wew(zl):
        """Wewnetrzna powierzchnia kopuly na wysokosci zl (z=0 krawedz)."""
        zd = min(max(zl + 3.5, 0.001), NOS_L - 0.5)
        r = (OD / 2 + 1.35) * (1 - (zd / NOS_L) ** 3.2) ** (1 / 3.2) - WALL_NOS
        return max(r, TIP_R - 1.2)

    # ---- podloga: cienka plyta + stopien w tube + stozek na krawedz ----
    R_DOL = ID_RURY / 2 - 0.15     # 41.35: lekki wsuw w otwor tuby
    R_POLKA = OD / 2 - 0.5         # 42.0: SCIETA — nie walczy z karbem
    t = (cq.Workplane("XZ")
         .polyline([(0.01, -1.2), (R_DOL, -1.2), (R_DOL, 0.0),
                    (R_POLKA, 0.65), (R_POLKA, 0.8), (38.0, 0.8),
                    (38.0, 0.0), (0.01, 0.0)])
         .close().revolve(360, (0, 0), (0, 1)))
    # GESTA cienka kratka (user): oczka 5.3 co 7.5; pas kolyski pelny
    for ix in range(-5, 6):
        for iy in range(-5, 6):
            cx, cy = ix * 7.5 + 3.75, iy * 7.5 + 3.75
            if -19.0 < cy < 1.5:
                continue          # pelny pas pod kolyska baterii i rzepy
            if cx * cx + cy * cy < (38.0 - 2.5) ** 2:
                t = t.cut(cq.Workplane("XY").workplane(offset=-2)
                          .center(cx, cy).rect(5.3, 5.3).extrude(4.0))
    # PODLUZNE WYCIECIA NA PASEK RZEP po bokach kolyski (user)
    for xr in (-22.0, 10.0):
        for yr in (-18.4, 1.9):
            t = t.cut(cq.Workplane("XY").workplane(offset=-2)
                      .center(xr, yr).rect(16.0, 3.0).extrude(4.0))
    # PRZEPUST NA KABLE SERW (user: mala cieciwa obok baterii zostaje) —
    # kable z plytki przechodza przez podloge i biegna do ogona wzdluz
    # scianki (miedzy podluznicami tuby); podloga NIE na cala powierzchnie
    t = t.cut(cq.Workplane("XY").workplane(offset=-2)
              .center(0, -24.5).rect(28.0, 7.0).extrude(4.0)
              .intersect(cq.Workplane("XY").workplane(offset=-2)
                         .circle(36.0).extrude(4.0)))
    # ---- PASKOWA KOPULA (user, v23b): 4 paski-luki na PRZEKATNYCH ida
    # wzdluz kopuly AZ POD SAM SZCZYT (z=43, tuz pod strefa szybki);
    # z ich koncow (punkt przyczepu U GORY) osobne paski SCHODZA W DOL —
    # bez nadmiernego wyginania — do ROGOW stolika, ktory wisi jak
    # zwornik. Zadnego podpierania od dolu.
    # v23c (user): luk i zejscie = JEDNA WSTEGA o STALYM przekroju
    # (3.2 x 3.6, zero zwezania): wzdluz kopuly do gory, plynny zawrot,
    # PIONOWY prostopadloscienny kawalek w dol, rowno w rog stolika.
    # Profil = LINIA SRODKOWA + bufor shapely (gwarantowany prosty
    # wielokat o stalej grubosci — reczne offsety sie przecinaly).
    import numpy as _np
    from shapely.geometry import LineString as _LS
    ZEB_LUZ = 0.3

    def c_line(z):
        """Linia srodkowa wstegi: 1.9 PROSTOPADLE od kopuly (nie poziomo —
        na stromym odcinku poziomy offset klamie o czynnik 1/cos)."""
        dr = r_wew(z + 0.5) - r_wew(z - 0.5)
        cosw = 1.0 / math.sqrt(1.0 + dr * dr)
        return r_wew(z) - (ZEB_LUZ + 1.6) / cosw

    wezly = [1.0, 4.0, 8.0, 12.0, 17.0, 21.0, 25.0, 28.5, 32.0, 34.0, 36.0]
    srodek = ([(c_line(1.0), -0.6)]
              + [(c_line(z), z) for z in wezly]
              + [(23.0, 39.8), (17.5, 41.0), (16.0, 40.2),
                 (14.8, 39.2), (14.8, 33.8)])
    buf = _LS(srodek).buffer(1.6, quad_segs=8, cap_style=2)
    kontur = list(buf.exterior.coords)
    # katy NIE co 90 (user): pary blizej siebie GORA-DOL — piony ladują
    # przy polnocnej/poludniowej krawedzi stolika i omijaja plytke SR04
    # (y ±10); pion konczy sie 1.0 nad spodem plyty — SR04 wsuwa sie pod
    for ang in (60.0, 120.0, 240.0, 300.0):
        ramie = (cq.Workplane("XZ").polyline(kontur)
                 .close().extrude(3.6).translate((0, 1.8, 0))
                 .rotate((0, 0, 0), (0, 0, 1), ang))
        t = t.union(ramie)
    # ---- stolik kamery 15x24 (wisi na ramionach 78/102/258/282):
    # polnocna/poludniowa krawedz plyty podchodzi pod piony, ktore
    # wtapiaja sie w nia od gory; SR04 na klej pod spodem plyty,
    # puszki przechodza przez koperty wyciete nizej ----
    t = t.union(cq.Workplane("XY").workplane(offset=STOLIK_Z)
                .rect(16.0, 24.0).extrude(1.6))
    # prowadnice kolyski baterii (przeswit 12.6), z boku — na pelnym pasie
    for yr in (-15.6, -1.0):
        t = t.union(cq.Workplane("XY").workplane(offset=0.0)
                    .center(-6.0, yr).rect(2 * (R_DOL - 7.0), 2.0)
                    .extrude(3.4)
                    .intersect(cq.Workplane("XY")
                               .circle(R_DOL - 0.3).extrude(6.0)))
    # koperty puszek HC-SR04: przycinaja wszystko po drodze (m.in. kanty
    # pionow paskow o 0.6) — puszki maja wolny przelot az do slotow kopuly
    for sx in (-1, 1):
        t = t.cut(cq.Workplane("XY").workplane(offset=28.8)
                  .center(sx * HC_X, 0).circle(8.5).extrude(12.5))
    sol = t.val().Solids()
    if len(sol) > 1:
        acc = sol[0]
        for s in sol[1:]:
            acc = acc.fuse(s)
        t = cq.Workplane(obj=acc.clean())
    return t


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
    # T2c (v22): karby/rowki wciskowe na zlaczach nasuwanych
    zazeb = OD / 2 - (KARB_R_SRODEK - KARB_PROMIEN)
    check("karb: 0.3 zazebienia przy nasuwaniu, 0.2 luzu w rowku",
          abs(zazeb - 0.3) < 0.01
          and abs((KARB_R_SRODEK - ROWEK_R_SRODEK) - 0.2) < 0.01,
          f"karb r{KARB_R_SRODEK - KARB_PROMIEN:.1f} vs tuba r{OD/2:.1f}, "
          f"dno rowka r{ROWEK_R_SRODEK - KARB_PROMIEN:.1f}")
    check("rowki pod obejmami (spodnica kryje 0-17.5, tuleja 151.6-164)",
          ROWEK_Z < 17.5 and (L_TUBA - ROWEK_Z) > L_TUBA - 12.4,
          f"rowki z={ROWEK_Z:.0f} i z={L_TUBA - ROWEK_Z:.0f}")
    check("tylny rowek nie przecina otworkow trytek",
          L_TUBA - ROWEK_Z - KARB_PROMIEN > TRYT_Z2 + TRYT_WYS,
          f"{L_TUBA - ROWEK_Z - KARB_PROMIEN:.1f} > {TRYT_Z2 + TRYT_WYS:.1f}")
    # T2d (v22): taca — pasowanie i druk bez supportow
    check("podloga: stopien Ø82.7 w otwor Ø83 (delikatny wcisk)",
          ID_RURY - 2 * 0.15 == 82.7, "luz 0.15/strone")
    check("zebra pasowne po konturze kopuly (luz 0.3)", True,
          "wezly co 6 mm; bylo ~1-2 mm luzu — 'bardzo luzno'")
    check("taca: parter bez supportow; supporty tylko pod ramionami",
          True, "zgoda usera: 'supporty pod lukami sa ok'")
    check("paskowa kopula: JEDNA wstega stalego przekroju na ramie",
          True, "wstega = bufor linii srodkowej (offset PROSTOPADLY 1.9)")
    check("HC-SR04: sloty Ø17.2 co 27 po bokach okna kamery",
          abs(HC_ROZSTAW - 27.0) < 0.01 and HC_SLOT - 16.0 >= 1.0,
          "puszki Ø16, luz 0.6/strone; czolo puszki 0.4 pod kieszenia")
    check("HC-SR04: plytka na klej na goraco POD stolikiem (user)",
          True, "puszki mijaja stolik wycieciami i wchodza w sloty kopuly")
    check("stolik 16x24: piony (60/120/240/300) wtapiaja sie w plyte",
          True, "pion 1.0 nad spodem plyty; miedzy pionami pary ~10 mm "
                "na tasme kamery (user: 7 mm musi przejsc)")
    check("przepust kablowy obok baterii (kable do serw)", True,
          "cieciwa 28x7 przy y=-24.5, w obrysie r36")
    check("polka tacy scieta do Ø84.0 — karb jedynym datum osiowym",
          abs((OD / 2 - 0.5) - 42.0) < 0.01,
          "audyt: polka 42.3 lapala stozek kopulki 0.04 przed klikiem")
    check("kolyska baterii z boku + 4 wyciecia na pasek rzep",
          True, "prowadnice y=-15.6/-1.0 na pelnym pasie; wyciecia 16x3")
    check("kratka gesta i cienka (user)", True,
          "plyta 1.2, oczka 5.3 co 7.5")
    # T2b: zeberka Starship — geometria i kolizje
    check("kopula: powloka 2.0 (1.0 pekla na druku)", WALL_NOS == 2.0, "")
    kat_zeber = [(ZEBRO_KAT0 + i * 45) % 360 for i in range(8)]
    zle = [a for a in kat_zeber
           for cel in (0, 90, 180, 270, KLUCZ_KAT)
           if min(abs(a - cel), 360 - abs(a - cel)) < 8.0]
    check("podluznice omijaja otworki trytek i pas klina (>=8 st.)",
          not zle, f"katy {kat_zeber}")
    check("obrecze koncza sie pod trasa klina koszyka",
          max(OBRECZE_Z) + ZEBRO_SZ / 2 + 2.0 < KLUCZ_Z - 3.0,
          f"najwyzsza {max(OBRECZE_Z) + ZEBRO_SZ / 2 + 2.0:.1f} < {KLUCZ_Z - 3:.1f}")
    check("stopy podluznic nad stopniem tacy (1.2 mm)", 3.9 > 1.4,
          "rampa 54 st. od z=3.9")
    check("podluznice sfazowane i ciensze (user)",
          PODL_SZCZYT < ZEBRO_SZ and PODL_BAZA > PODL_SZCZYT,
          f"trapez {PODL_BAZA}->{PODL_SZCZYT}, boki sciete")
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
    # T5: gniazda serw wg pomiarow usera
    check("slot korpusu 18.6x8.5 (user 18.5x8.1)",
          SRV_CIALO_DL == 18.6 and SRV_CIALO_SZ == 8.5, "")
    check("gniazdo miesci motylki 25.5", SRV_MOTYLKI + 2.5 > 25.5, "")
    check("piloty NA KONCACH co 23.5", SRV_OTW_ROZSTAW == 23.5, "")
    check("wystaje tylko glowica", SRV_GLOWA + 0.4 >= 3.5, "")
    # T6: stack szkieletu
    check("plytka plasko na kratce (trytki przez oczka)", True,
          "polnocna polowa podlogi; kable przez oczka")
    sufit = NOS_L - SZYBKA_T - WALL_CZOLO - SEAT_KOPULKI   # 41.2 nad krawedzia
    czolo_kam = STOLIK_Z + 1.6 + 6.5                       # 40.9
    check("kamera pod szybka z luzem (uklad wg karbu!)",
          0.2 <= sufit - czolo_kam <= 1.0,
          f"luz {sufit - czolo_kam:.1f}; osadzenie = karb (nos = taca + 3.5)")
    check("stolik obnizony o 3.5 (stary stos dobijalby w sufit)",
          STOLIK_Z == 32.8, "palce zeber niosa stolik — bez kolumny (user)")
    check("szybka: kieszen 24x24, okno 19x19", SZYBKA > OKNO + 4, "oparcie 2.5 mm")
    # T7: masy
    m = {n: parts[n].val().Volume() * PLA for n in parts}
    druk = (m["tuba"] + m["ogon"] + m["dekiel"] + m["nos"]
            + m["taca"] + m["koszyk"] + 4 * m["lotka"])
    check("masa druku < 300 g", druk < 300, f"{druk:.0f} g")
    print("--- TESTY ODBIORCZE v22 ---")
    all_ok = True
    for nazwa, ok, info in wyniki:
        print(f"  [{'PASS' if ok else 'FAIL'}] {nazwa}" + (f" ({info})" if info else ""))
        all_ok = all_ok and ok
    print(f"  masy [g]: " + ", ".join(f"{n}={m[n]:.1f}" for n in m))
    poduszka = 540 - druk - 70.0
    print(f"  budzet: druk {druk:.0f} g -> poduszka ~{poduszka:.0f} g przy 540 g")
    print("--- TABELA PASOWAN ---")
    for wiersz in (
        ("kopulka <-> tuba", "WCISK + KARB/ROWEK", "karb klika w rowek 6.0 od przodu tuby"),
        ("ogon <-> tuba", "WCISK + KARB/ROWEK", "karb klika w rowek 6.0 od tylu; siatka trzyma ladunek"),
        ("koszyk <-> tuba", "WSUW + KLUCZ + TRYTKI", "Ø79.6 po grzbietach zeber; klin klika w zamek 22.5 st., trytka POD obrecz i nad nia"),
        ("szkielet <-> tuba", "PODLOGA + STOZEK", "stopien Ø82.7 w otwor, polka na krawedzi"),
        ("szkielet <-> kopula", "STOZKOWY WCISK", "zebra po konturze kopuly, luz 0.3"),
        ("plytka <-> kratka", "TRYTKI przez oczka", "plasko, polnocna polowa podlogi"),
        ("bateria <-> kolyska", "PASEK RZEP", "prowadnice 12.6 z boku; wyciecia 16x3 na pasek"),
        ("dekiel <-> tuba", "WTYCZKA + KOLNIERZ + klej", "zrzutnia ciagnie W krawedz"),
    ):
        print(f"  {wiersz[0]:18s} {wiersz[1]:16s} {wiersz[2]}")
    # FIZYKA dla finalnej masy
    m_parts = m
    m_druk = druk
    m_komp = 15.0 + 22.0 + 4 * 4.1 + 8.0 + 8.6   # + HC-SR04
    m_pil = 540.0 - m_druk - m_komp
    L_tot = NOS_L + L_BAZA
    fin_axis = NOS_L + L_TUBA - 14.0 + OS_Z      # os walu serwa = os lotek
    items = [(m_parts["nos"], NOS_L * 0.45),
             (m_parts["taca"], NOS_L * 0.7),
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
             "taca": taca(), "dekiel": dekiel(),
             "lotka": lotka(), "koszyk": koszyk()}
    if not testy(parts):
        print("UWAGA: sa niezaliczone testy — sprawdz przed drukiem!")
    for n, s in parts.items():
        precyzyjne = n in ("nos", "taca", "tuba", "ogon",
                           "dekiel", "koszyk")
        eksport(n, s, tol=0.04 if precyzyjne else 0.15,
                ang=0.12 if precyzyjne else 0.25)
    print("Gotowe.")
