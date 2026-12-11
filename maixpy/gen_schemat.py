#!/usr/bin/env python3
"""Pelny schemat polaczen kapsuly (styl Fritzing), rozlozony na luzno:
szyny pelnej szerokosci, osobne korytarze kabli, dzielnik 5k/10k,
rozbudowany panel LED + buzzer PASYWNY (tranzystor). Kropka = joint."""

W, H = 1780, 1420
S, J = [], []
K = dict(v5="#e53935", v33="#fb8c00", gnd="#212121", sig="#f9a825",
         dig="#43a047", i2c="#1e88e5", ster="#8e24aa", tlo="#ffffff",
         box="#eef2f6", obr="#455a64", txt="#1a2327", ostrz="#e65100")


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def t(x, y, s, sz=15, c=None, w="normal", a="start"):
    S.append(f'<text x="{x}" y="{y}" font-size="{sz}" font-weight="{w}" '
             f'fill="{c or K["txt"]}" text-anchor="{a}" '
             f'font-family="Menlo,Consolas,monospace">{esc(s)}</text>')


def box(x, y, w, h, tytul, kol=None):
    S.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="9" '
             f'fill="{kol or K["box"]}" stroke="{K["obr"]}" stroke-width="2"/>')
    if tytul:
        t(x + 12, y + 23, tytul, 15, K["txt"], "bold")


def pad(x, y, etyk="", kol="#cfd8dc", strona="l", r=7):
    S.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{kol}" '
             f'stroke="{K["obr"]}" stroke-width="1.6"/>')
    if etyk:
        if strona == "l":
            t(x + 14, y + 5, etyk, 13)
        elif strona == "r":
            t(x - 14, y + 5, etyk, 13, a="end")
        elif strona == "d":
            t(x, y + 20, etyk, 12, a="middle")
    return (x, y)


def dot(x, y, c):
    J.append(f'<circle cx="{x}" cy="{y}" r="5.5" fill="{c}"/>')


def w_(pts, c, luty=True):
    d = "M " + " L ".join(f"{x} {y}" for x, y in pts)
    S.append(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="4.2" '
             f'stroke-linejoin="round" stroke-linecap="round"/>')
    if luty:
        dot(*pts[0], c)
        dot(*pts[-1], c)


def kanal(p1, chx, p2, c, luty=True):
    """p1 -> (chx,y1) -> (chx,y2) -> p2 : kabel przez pionowy korytarz chx."""
    w_([p1, (chx, p1[1]), (chx, p2[1]), p2], c, luty)


def do_szyny(p, ysz, c, chx=None):
    x, y = p
    cx = chx if chx is not None else x
    w_([p, (cx, y), (cx, ysz)], c, luty=False)
    dot(x, y, c)
    dot(cx, ysz, c)


def rez(x, y, w, etyk, pion=False):
    n = 6
    if not pion:
        pts = [(x, y)] + [(x + w / n * (i + .5), y + (8 if i % 2 == 0 else -8))
                          for i in range(n)] + [(x + w, y)]
        S.append('<polyline points="' + " ".join(f"{a},{b}" for a, b in pts)
                  + f'" fill="none" stroke="{K["obr"]}" stroke-width="2.4"/>')
        t(x + w / 2, y - 13, etyk, 13, a="middle", w="bold")
        return (x, y), (x + w, y)
    pts = [(x, y)] + [(x + (8 if i % 2 == 0 else -8), y + w / n * (i + .5))
                      for i in range(n)] + [(x, y + w)]
    S.append('<polyline points="' + " ".join(f"{a},{b}" for a, b in pts)
             + f'" fill="none" stroke="{K["obr"]}" stroke-width="2.4"/>')
    t(x + 16, y + w / 2, etyk, 13, w="bold")
    return (x, y), (x, y + w)


def led(x, y):
    S.append(f'<polygon points="{x},{y-13} {x},{y+13} {x+24},{y}" '
             f'fill="#ffca28" stroke="{K["obr"]}" stroke-width="2"/>')
    S.append(f'<line x1="{x+24}" y1="{y-15}" x2="{x+24}" y2="{y+15}" '
             f'stroke="{K["obr"]}" stroke-width="3"/>')
    S.append(f'<path d="M {x+9} {y-16} l 8 -8 M {x+17} {y-14} l 8 -8" '
             f'stroke="#f9a825" stroke-width="2" fill="none"/>')
    t(x + 12, y + 30, "LED", 12, a="middle", w="bold")
    return (x, y), (x + 24, y)


def npn(cx, cy):
    S.append(f'<circle cx="{cx}" cy="{cy}" r="30" fill="none" '
             f'stroke="{K["obr"]}" stroke-width="2"/>')
    S.append(f'<line x1="{cx-14}" y1="{cy-16}" x2="{cx-14}" y2="{cy+16}" '
             f'stroke="{K["obr"]}" stroke-width="4"/>')
    S.append(f'<line x1="{cx-30}" y1="{cy}" x2="{cx-14}" y2="{cy}" '
             f'stroke="{K["obr"]}" stroke-width="2.4"/>')
    S.append(f'<line x1="{cx-14}" y1="{cy-8}" x2="{cx+12}" y2="{cy-22}" '
             f'stroke="{K["obr"]}" stroke-width="2.4"/>')
    S.append(f'<line x1="{cx+12}" y1="{cy-22}" x2="{cx+12}" y2="{cy-44}" '
             f'stroke="{K["obr"]}" stroke-width="2.4"/>')
    S.append(f'<line x1="{cx-14}" y1="{cy+8}" x2="{cx+12}" y2="{cy+22}" '
             f'stroke="{K["obr"]}" stroke-width="2.4"/>')
    S.append(f'<line x1="{cx+12}" y1="{cy+22}" x2="{cx+12}" y2="{cy+44}" '
             f'stroke="{K["obr"]}" stroke-width="2.4"/>')
    S.append(f'<polygon points="{cx+1},{cy+13} {cx+12},{cy+22} {cx-1},{cy+25}" '
             f'fill="{K["obr"]}"/>')
    t(cx - 2, cy + 4, "NPN", 10, a="middle")
    return dict(B=(cx - 30, cy), C=(cx + 12, cy - 44), E=(cx + 12, cy + 44))


def buzzer(x, y, r=26):
    S.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#eceff1" '
             f'stroke="{K["obr"]}" stroke-width="2"/>')
    S.append(f'<path d="M {x-8} {y} a 8 8 0 0 1 16 0 M {x-13} {y} '
             f'a 13 13 0 0 1 26 0" fill="none" stroke="{K["obr"]}" '
             f'stroke-width="1.8"/>')
    t(x, y + 5, ")))", 12, a="middle")
    return (x - 14, y - r), (x + 14, y - r)


def dioda(x, y, dl):
    S.append(f'<polygon points="{x+dl-15},{y-10} {x+dl-15},{y+10} {x+dl},{y}" '
             f'fill="none" stroke="{K["obr"]}" stroke-width="2"/>')
    S.append(f'<line x1="{x+dl}" y1="{y-10}" x2="{x+dl}" y2="{y+10}" '
             f'stroke="{K["obr"]}" stroke-width="2.6"/>')
    S.append(f'<line x1="{x}" y1="{y}" x2="{x+dl-15}" y2="{y}" '
             f'stroke="{K["obr"]}" stroke-width="2"/>')
    t(x + dl / 2, y - 14, "1N4148", 10, a="middle")
    return (x, y), (x + dl, y)


# ============ tlo / tytul / legenda ============
S.append(f'<rect width="{W}" height="{H}" fill="{K["tlo"]}"/>')
t(W / 2, 34, "SCHEMAT POLACZEN — kapsula (Maix Bit)  ·  kropka = lut/joint",
  23, K["txt"], "bold", "middle")
lx = 40
for nz, c in [("+5V", K["v5"]), ("+3.3V", K["v33"]), ("GND", K["gnd"]),
              ("sygnal serwa", K["sig"]), ("HC-SR04", K["dig"]),
              ("I2C (MPU)", K["i2c"]), ("LED+buzzer", K["ster"])]:
    S.append(f'<line x1="{lx}" y1="54" x2="{lx+26}" y2="54" stroke="{c}" '
             f'stroke-width="5"/>')
    t(lx + 32, 59, nz, 13)
    lx += 70 + len(nz) * 8

# ============ 3 szyny (pelna szerokosc) ============
RX0, RX1 = 24, 1756
Y5, Y33, YG = 120, 158, 196
for y, c, o in ((Y5, K["v5"], "+5V"), (Y33, K["v33"], "+3.3V"),
                (YG, K["gnd"], "GND")):
    S.append(f'<line x1="{RX0}" y1="{y}" x2="{RX1}" y2="{y}" stroke="{c}" '
             f'stroke-width="6"/>')
    t(RX1 + 4, y + 5, o, 14, c, "bold")
t(W / 2, 96, "SZYNY ZASILANIA (wspolna masa!)", 13, K["obr"], "bold", "middle")
# kondensator na +5V/GND
S.append(f'<rect x="1690" y="{Y5}" width="10" height="{YG-Y5}" fill="#90a4ae"/>')
t(1690, YG + 18, "470-1000uF", 11, K["obr"], a="middle")
dot(1695, Y5, K["v5"]); dot(1695, YG, K["gnd"])

# ============ bateria -> wlacznik -> step-up ============
box(40, 250, 150, 84, "BATERIA 1S")
t(52, 300, "Li-Po 3.7V", 13)
bp = pad(190, 276, "+", K["v5"], "r")
bm = pad(190, 312, "-", K["gnd"], "r")
box(240, 250, 110, 46, "WLACZNIK")
sl = pad(240, 273, "", K["v5"])
sr = pad(350, 273, "", K["v5"], "r")
w_([bp, sl], K["v5"])
box(240, 322, 170, 96, "STEP-UP 5V")
t(252, 362, "MT3608 / 2A", 12)
t(252, 382, "3.7V -> 5.0V", 12, K["obr"])
i5 = pad(240, 352, "IN+", K["v5"])
im = pad(240, 392, "IN-", K["gnd"])
o5 = pad(410, 352, "OUT+", K["v5"], "r")
om = pad(410, 392, "OUT-", K["gnd"], "r")
w_([sr, (428, 273), (428, 352), i5], K["v5"])
w_([bm, (214, 312), (214, 392), im], K["gnd"])
do_szyny(o5, Y5, K["v5"], chx=452)
do_szyny(om, YG, K["gnd"], chx=470)

# ============ MAIX BIT ============
MX, MY, MW, MH = 90, 470, 240, 545
box(MX, MY, MW, MH, "SIPEED MAIX BIT")
t(MX + 12, MY + 44, "K210 · kamera na tasmie", 12, K["obr"])
px = MX + MW
P = {}
for nm, dy, c in [("5V", 60, K["v5"]), ("GND", 95, K["gnd"]),
                  ("3V3", 130, K["v33"]),
                  ("IO17", 185, K["sig"]), ("IO24", 218, K["sig"]),
                  ("IO25", 251, K["sig"]), ("IO33", 284, K["sig"]),
                  ("IO21", 338, K["dig"]), ("IO22", 371, K["dig"]),
                  ("IO30", 425, K["i2c"]), ("IO31", 458, K["i2c"]),
                  ("IO35", 512, K["ster"])]:
    P[nm] = pad(px, MY + dy, nm, c, "r")
do_szyny(P["5V"], Y5, K["v5"], chx=360)
do_szyny(P["GND"], YG, K["gnd"], chx=380)
do_szyny(P["3V3"], Y33, K["v33"], chx=400)

# ============ 4 SERWA ============
SVX = 1120
for i, (tt, io) in enumerate([("SERWO S1", "IO17"), ("SERWO S2", "IO24"),
                              ("SERWO S3", "IO25"), ("SERWO S4", "IO33")]):
    sy = 290 + i * 104
    box(SVX, sy, 250, 92, f"{tt}  ({io})")
    sig = pad(SVX, sy + 46, "sygnal (zolty)", K["sig"])
    p5 = pad(SVX, sy + 64, "+5V (pomar.)", K["v5"])
    pg = pad(SVX, sy + 82, "GND (braz.)", K["gnd"])
    kanal(P[io], 720 + i * 30, sig, K["sig"])
    do_szyny(p5, Y5, K["v5"], chx=1075)
    do_szyny(pg, YG, K["gnd"], chx=1050)

# ============ HC-SR04 + DZIELNIK 5k/10k ============
HY = 720
box(SVX, HY, 250, 150, "HC-SR04 (ultradzwiek)")
hv = pad(SVX, HY + 42, "VCC", K["v5"])
ht = pad(SVX, HY + 74, "TRIG", K["dig"])
he = pad(SVX, HY + 106, "ECHO", K["dig"])
hg = pad(SVX, HY + 138, "GND", K["gnd"])
do_szyny(hv, Y5, K["v5"], chx=1075)
do_szyny(hg, YG, K["gnd"], chx=1030)
kanal(P["IO21"], 690, ht, K["dig"])
# dzielnik: ECHO -> R1(5k) -> wezel A -> IO22 ; wezel A -> R2(10k) -> GND
t(470, HY - 8, "DZIELNIK NAPIECIA — ECHO 5V -> 3.3V", 14, K["dig"], "bold")
t(470, HY + 12, "5V * 10/(5+10) = 3.33V", 12, K["obr"])
r1l, r1r = rez(760, HY + 106, 110, "R1 = 5 kOm")
w_([he, r1r], K["dig"])
wA = (700, HY + 106)
w_([r1l, wA], K["dig"], luty=False)
dot(*wA, K["dig"])
kanal(wA, 470, P["IO22"], K["dig"])
r2t, r2b = rez(700, HY + 140, 90, "R2 = 10 kOm", pion=True)
w_([wA, r2t], K["dig"], luty=False)
dot(*r2t, K["dig"])
do_szyny(r2b, YG, K["gnd"], chx=1030)

# ============ MPU-6050 ============
PY = 900
box(SVX, PY, 250, 150, "MPU-6050 (zyro+akcel)")
mv = pad(SVX, PY + 42, "VCC (3.3V!)", K["v33"])
mg = pad(SVX, PY + 74, "GND", K["gnd"])
msd = pad(SVX, PY + 106, "SDA", K["i2c"])
msc = pad(SVX, PY + 138, "SCL", K["i2c"])
ma = pad(SVX + 160, PY + 138, "AD0", K["gnd"], "d")
do_szyny(mv, Y33, K["v33"], chx=1090)
do_szyny(mg, YG, K["gnd"], chx=1050)
kanal(P["IO30"], 830, msd, K["i2c"])
kanal(P["IO31"], 858, msc, K["i2c"])
w_([ma, (SVX + 160, PY + 74), mg], K["gnd"], luty=True)

# ============ PANEL LED + BUZZER (rozlozony, LOKALNE szyny) ============
PBy, PBh = 1085, 285
box(40, PBy, 1700, PBh, "SYGNALIZACJA — LED + BUZZER PASYWNY (oba na IO35)")
t(56, PBy + 42, "Buzzer pasywny GRA tylko z PWM w kodzie (nie samo HIGH).  "
  "Piezo (omomierz: brak przewodzenia) -> mozna WPROST z IO35;  "
  "magnetyczny (16-50 Om) -> przez tranzystor jak nizej.", 12.5, K["obr"])
# lokalne szyny panelu (jeden pion po prawym skraju do glownych szyn)
V5B, GNDB = PBy + 70, PBy + 250
S.append(f'<line x1="70" y1="{V5B}" x2="1700" y2="{V5B}" stroke="{K["v5"]}" '
         f'stroke-width="5"/>')
t(60, V5B + 5, "+5V", 12, K["v5"], "bold", "end")
S.append(f'<line x1="70" y1="{GNDB}" x2="1680" y2="{GNDB}" stroke="{K["gnd"]}" '
         f'stroke-width="5"/>')
t(60, GNDB + 5, "GND", 12, K["gnd"], "bold", "end")
w_([(1700, V5B), (1700, Y5)], K["v5"], luty=False)
dot(1700, V5B, K["v5"]); dot(1700, Y5, K["v5"])
w_([(1680, GNDB), (1680, YG)], K["gnd"], luty=False)
dot(1680, GNDB, K["gnd"]); dot(1680, YG, K["gnd"])
# IO35 z Maixa -> wezel N
kanal(P["IO35"], 360, (360, PBy + 155), K["ster"])
Nw = (440, PBy + 155)
w_([(360, PBy + 155), Nw], K["ster"], luty=False)
dot(*Nw, K["ster"])
t(380, PBy + 148, "IO35", 13, K["ster"], "bold", "end")

# --- galaz LED (do gory od wezla) ---
w_([Nw, (440, PBy + 120)], K["ster"], luty=False)
rl, rr = rez(480, PBy + 120, 120, "R = 1 kOm  (220..2.2 kOm)")
w_([(440, PBy + 120), rl], K["ster"], luty=False)
la, lk = led(650, PBy + 120)
w_([rr, la], K["ster"], luty=False)
dot(*rr, K["ster"])
w_([(lk[0], PBy + 120), (lk[0], GNDB)], K["gnd"], luty=False)  # katoda -> GND
dot(lk[0], PBy + 120, K["gnd"]); dot(lk[0], GNDB, K["gnd"])

# --- galaz BUZZER przez NPN (w dol od wezla) ---
w_([Nw, (440, PBy + 210)], K["ster"], luty=False)
rbl, rbr = rez(480, PBy + 210, 100, "Rb = 5 kOm")
w_([(440, PBy + 210), rbl], K["ster"], luty=False)
dot(440, PBy + 210, K["ster"])
TR = npn(760, PBy + 210)
w_([rbr, TR["B"]], K["ster"], luty=False)
dot(*rbr, K["ster"])
t(800, PBy + 240, "NPN: 2N2222 / BC337 / S8050", 12.5, K["obr"])
# buzzer nad kolektorem: kolektor -> buzzer -> +5V(lokalna szyna)
bz1, bz2 = buzzer(772, PBy + 150)
w_([TR["C"], (TR["C"][0], PBy + 176), bz1], K["gnd"], luty=False)
dot(*TR["C"], K["gnd"])
w_([bz2, (bz2[0], V5B)], K["v5"], luty=False)
dot(bz2[0], V5B, K["v5"])
# dioda gaszaca rownolegle do buzzera (katoda -> +5V)
dl_, dr_ = dioda(860, PBy + 176, 84)
w_([(bz1[0], PBy + 176), dl_], K["gnd"], luty=False)
w_([dr_, (dr_[0] + 16, PBy + 176), (dr_[0] + 16, V5B)], K["v5"], luty=False)
dot(dr_[0] + 16, V5B, K["v5"])
# emiter -> GND(lokalna)
w_([TR["E"], (TR["E"][0], GNDB)], K["gnd"], luty=False)
dot(*TR["E"], K["gnd"])

# ============ ramka WAZNE ============
uy = 1392
S.append(f'<rect x="40" y="{uy-20}" width="1700" height="24" rx="6" '
         f'fill="#fff8e1" stroke="{K["ostrz"]}" stroke-width="1.2"/>')
t(54, uy - 3, "WAZNE: serwa +5V z szyny (nie z pinu) · ECHO tylko przez "
  "dzielnik 5k/10k (=3.33V) · MPU na 3.3V · buzzer pasywny = PWM w kodzie",
  12.5, K["ostrz"], "bold")

open("schemat_polaczen.svg", "w").write(
    f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg">'
    + "".join(S) + "".join(J) + "</svg>")
print("OK:", len(S), "elem,", len(J), "joint")
