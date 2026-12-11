#!/usr/bin/env python3
"""Szczegolowy schemat: LED + buzzer PASYWNY na IO35 (dwa warianty)."""

W, H = 1180, 900
S, J = [], []
K = dict(sig="#8e24aa", gnd="#212121", v5="#e53935", txt="#1a2327",
         obr="#455a64", tlo="#ffffff", box="#f4f6f9", ostrz="#e65100")


def t(x, y, s, sz=15, c=None, w="normal", a="start"):
    S.append(f'<text x="{x}" y="{y}" font-size="{sz}" font-weight="{w}" '
             f'fill="{c or K["txt"]}" text-anchor="{a}" '
             f'font-family="Menlo,Consolas,monospace">'
             f'{s.replace(chr(38),"&amp;").replace(chr(60),"&lt;")}</text>')


def wire(pts, c, luty=True):
    d = "M " + " L ".join(f"{x} {y}" for x, y in pts)
    S.append(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="4" '
             f'stroke-linejoin="round" stroke-linecap="round"/>')
    if luty:
        J.append(f'<circle cx="{pts[0][0]}" cy="{pts[0][1]}" r="5" fill="{c}"/>')
        J.append(f'<circle cx="{pts[-1][0]}" cy="{pts[-1][1]}" r="5" fill="{c}"/>')


def dot(x, y, c):
    J.append(f'<circle cx="{x}" cy="{y}" r="5" fill="{c}"/>')


def rezystor(x, y, w, etyk, pion=False):
    """Zygzak rezystora. Zwraca (p_lewy/gora, p_prawy/dol)."""
    n = 6
    if not pion:
        seg = w / n
        pts = [(x, y)]
        for i in range(n):
            pts.append((x + seg * (i + 0.5), y + (8 if i % 2 == 0 else -8)))
        pts.append((x + w, y))
        S.append('<polyline points="' + " ".join(f"{a},{b}" for a, b in pts)
                  + f'" fill="none" stroke="{K["obr"]}" stroke-width="2.4"/>')
        t(x + w / 2, y - 14, etyk, 13, a="middle", w="bold")
        return (x, y), (x + w, y)
    else:
        seg = w / n
        pts = [(x, y)]
        for i in range(n):
            pts.append((x + (8 if i % 2 == 0 else -8), y + seg * (i + 0.5)))
        pts.append((x, y + w))
        S.append('<polyline points="' + " ".join(f"{a},{b}" for a, b in pts)
                  + f'" fill="none" stroke="{K["obr"]}" stroke-width="2.4"/>')
        t(x + 16, y + w / 2, etyk, 13, w="bold")
        return (x, y), (x, y + w)


def led(x, y, poziom=True):
    """Dioda LED: trojkat + kreska. Wejscie anoda (lewa/gora)."""
    if poziom:
        S.append(f'<polygon points="{x},{y-13} {x},{y+13} {x+24},{y}" '
                 f'fill="#ffca28" stroke="{K["obr"]}" stroke-width="2"/>')
        S.append(f'<line x1="{x+24}" y1="{y-15}" x2="{x+24}" y2="{y+15}" '
                 f'stroke="{K["obr"]}" stroke-width="3"/>')
        # strzalki swiatla
        S.append(f'<path d="M {x+8} {y-16} l 8 -8 M {x+16} {y-14} l 8 -8" '
                 f'stroke="#f9a825" stroke-width="2" fill="none"/>')
        t(x + 12, y + 32, "LED", 13, a="middle", w="bold")
        return (x, y), (x + 24, y)


def npn(cx, cy):
    """Symbol NPN. Zwraca dict pinow B(lewo), C(gora), E(dol)."""
    S.append(f'<circle cx="{cx}" cy="{cy}" r="30" fill="none" '
             f'stroke="{K["obr"]}" stroke-width="2"/>')
    S.append(f'<line x1="{cx-14}" y1="{cy-16}" x2="{cx-14}" y2="{cy+16}" '
             f'stroke="{K["obr"]}" stroke-width="4"/>')          # baza (kreska)
    S.append(f'<line x1="{cx-30}" y1="{cy}" x2="{cx-14}" y2="{cy}" '
             f'stroke="{K["obr"]}" stroke-width="2.4"/>')        # baza wyprow.
    S.append(f'<line x1="{cx-14}" y1="{cy-8}" x2="{cx+12}" y2="{cy-22}" '
             f'stroke="{K["obr"]}" stroke-width="2.4"/>')        # kolektor
    S.append(f'<line x1="{cx+12}" y1="{cy-22}" x2="{cx+12}" y2="{cy-40}" '
             f'stroke="{K["obr"]}" stroke-width="2.4"/>')
    S.append(f'<line x1="{cx-14}" y1="{cy+8}" x2="{cx+12}" y2="{cy+22}" '
             f'stroke="{K["obr"]}" stroke-width="2.4"/>')        # emiter
    S.append(f'<line x1="{cx+12}" y1="{cy+22}" x2="{cx+12}" y2="{cy+40}" '
             f'stroke="{K["obr"]}" stroke-width="2.4"/>')
    S.append(f'<polygon points="{cx+2},{cy+13} {cx+12},{cy+22} {cx+0},{cy+24}" '
             f'fill="{K["obr"]}"/>')                             # strzalka emit.
    t(cx, cy + 4, "NPN", 11, a="middle")
    return dict(B=(cx - 30, cy), C=(cx + 12, cy - 40), E=(cx + 12, cy + 40))


def buzzer(x, y, r=26):
    """Buzzer: kolo z falami + '+'? pasywny -> bez polaryzacji. 2 piny gora."""
    S.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="#eceff1" '
             f'stroke="{K["obr"]}" stroke-width="2"/>')
    S.append(f'<path d="M {x-8} {y} a 8 8 0 0 1 16 0 M {x-13} {y} '
             f'a 13 13 0 0 1 26 0" fill="none" stroke="{K["obr"]}" '
             f'stroke-width="1.8"/>')
    t(x, y + 4, ")))", 13, a="middle")
    p1 = (x - 14, y - r)
    p2 = (x + 14, y - r)
    S.append(f'<line x1="{p1[0]}" y1="{y-r+6}" x2="{p1[0]}" y2="{y}" '
             f'stroke="{K["obr"]}" stroke-width="2"/>')
    S.append(f'<line x1="{p2[0]}" y1="{y-r+6}" x2="{p2[0]}" y2="{y}" '
             f'stroke="{K["obr"]}" stroke-width="2"/>')
    return p1, p2


def dioda(x, y, dl):
    """Dioda 1N4148 pozioma, anoda lewa. Zwraca (l, r)."""
    S.append(f'<polygon points="{x+dl-16},{y-11} {x+dl-16},{y+11} {x+dl},{y}" '
             f'fill="none" stroke="{K["obr"]}" stroke-width="2"/>')
    S.append(f'<line x1="{x+dl}" y1="{y-11}" x2="{x+dl}" y2="{y+11}" '
             f'stroke="{K["obr"]}" stroke-width="2.6"/>')
    S.append(f'<line x1="{x}" y1="{y}" x2="{x+dl-16}" y2="{y}" '
             f'stroke="{K["obr"]}" stroke-width="2"/>')
    t(x + dl / 2, y - 16, "1N4148", 11, a="middle")
    return (x, y), (x + dl, y)


def pin35(x, y):
    S.append(f'<circle cx="{x}" cy="{y}" r="9" fill="{K["sig"]}" '
             f'stroke="{K["obr"]}" stroke-width="2"/>')
    t(x - 14, y + 5, "IO35", 15, K["sig"], "bold", "end")


# ===== tlo + tytul =====
S.append(f'<rect width="{W}" height="{H}" fill="{K["tlo"]}"/>')
t(W / 2, 34, "LED + BUZZER PASYWNY na IO35 — szczegol", 22, K["txt"],
  "bold", "middle")
t(W / 2, 58, "kropka = lut/joint   ·   buzzer pasywny GRA tylko z PWM w kodzie",
  13, K["obr"], "normal", "middle")

# ===== PANEL LED (gora) =====
S.append(f'<rect x="30" y="80" width="1120" height="150" rx="10" '
         f'fill="{K["box"]}" stroke="{K["obr"]}" stroke-width="1.5"/>')
t(48, 108, "1) LED — galaz zawsze taka sama", 16, K["txt"], "bold")
ly = 170
pin35(90, ly)
rl, rr = rezystor(150, ly, 120, "R = 220 Om ... 2.2 kOm  (najlepiej 1 kOm)")
wire([(99, ly), rl], K["sig"])
la, _lk = led(360, ly)
wire([rr, la], K["sig"], luty=False)
dot(*rr, K["sig"])
gnd_led = (384, ly)
wire([(384, ly), (384, ly + 40), (900, ly + 40)], K["gnd"], luty=False)
dot(*gnd_led, K["gnd"])
t(910, ly + 45, "-> do szyny GND", 13)
t(150, ly + 62, "Anoda (trojkat) od strony rezystora, katoda (kreska) do GND.",
  12.5, K["obr"])

# ===== PANEL BUZZER — wybor =====
t(48, 268, "2) BUZZER — sprawdz omomierzem i wybierz wariant:", 16,
  K["txt"], "bold")

# --- WARIANT A: piezo, wprost ---
S.append(f'<rect x="30" y="290" width="545" height="330" rx="10" '
         f'fill="{K["box"]}" stroke="{K["obr"]}" stroke-width="1.5"/>')
t(48, 318, "A) PIEZO (omomierz: OL / bardzo duzy opor)", 15, "#1565c0", "bold")
t(48, 340, "buzzer bez cewki -> mozna WPROST z pinu", 12.5, K["obr"])
ax, ay = 110, 400
pin35(ax, ay)
b1, b2 = buzzer(230, ay + 6)
wire([(ax + 9, ay), (b1[0], ay), b1], K["sig"])
wire([b2, (b2[0], ay + 70), (ax, ay + 70), (ax, ay)], K["gnd"], luty=False)
dot(*b2, K["gnd"]); dot(ax, ay, K["gnd"])
t(300, ay + 6, "buzzer pasywny", 13)
t(300, ay + 26, "(bez +/-)", 12, K["obr"])
wire([(ax, ay + 70), (ax - 40, ay + 70), (ax - 40, ay + 130)], K["gnd"],
     luty=False)
dot(ax, ay + 70, K["gnd"])
t(ax - 40, ay + 148, "GND", 13, a="middle")
S.append(f'<rect x="55" y="540" width="495" height="62" rx="6" '
         f'fill="#e8f5e9" stroke="#43a047" stroke-width="1.2"/>')
t(66, 562, "W kodzie: PWM ~3 kHz na IO35 (nie samo HIGH!).", 12.5)
t(66, 582, "LED na tym samym pinie mruga 3 kHz = niewidocznie, swieci.", 12.5)

# --- WARIANT B: magnetyczny, przez tranzystor ---
S.append(f'<rect x="600" y="290" width="550" height="330" rx="10" '
         f'fill="{K["box"]}" stroke="{K["obr"]}" stroke-width="1.5"/>')
t(618, 318, "B) MAGNETYCZNY (omomierz: 16 - 50 Om)", 15, "#e53935", "bold")
t(618, 340, "cewka -> ZA DUZY prad na pin -> tranzystor NPN + 5V", 12.5,
  K["obr"])
# +5V szyna (gora prawego panelu)
t(1130, 372, "+5V", 14, K["v5"], "bold", "end")
S.append(f'<line x1="760" y1="372" x2="1120" y2="372" stroke="{K["v5"]}" '
         f'stroke-width="5"/>')
# IO35 -> Rb -> baza
bx, byy = 700, 470
pin35(bx, byy)
rbl, rbr = rezystor(bx + 40, byy, 90, "Rb 1-5k (masz 5k)")
wire([(bx + 9, byy), rbl], K["sig"])
tr = npn(bx + 230, byy)
wire([rbr, tr["B"]], K["sig"], luty=False)
dot(*rbr, K["sig"])
# kolektor -> buzzer -> +5V
bp1, bp2 = buzzer(bx + 242, byy - 110)
wire([tr["C"], (tr["C"][0], byy - 84)], K["gnd"], luty=False)
wire([(tr["C"][0], byy - 84), (bp1[0], byy - 84), bp1], K["gnd"], luty=False)
dot(tr["C"][0], byy - 84, K["gnd"])
wire([bp2, (bp2[0], 372)], K["v5"], luty=False)
dot(*bp2, K["v5"]); dot(bp2[0], 372, K["v5"])
# dioda gaszaca rownolegle do buzzera (katoda do +5V)
dl_, dr_ = dioda(bx + 130, byy - 150, 90)
wire([bp1, (bp1[0], byy - 150), dl_], K["gnd"], luty=False)
wire([dr_, (dr_[0] + 20, byy - 150), (dr_[0] + 20, 372)], K["v5"], luty=False)
dot(bp1[0], byy - 150, K["gnd"]); dot(dr_[0] + 20, 372, K["v5"])
# emiter -> GND
wire([tr["E"], (tr["E"][0], byy + 70), (700, byy + 70), (700, byy + 110)],
     K["gnd"], luty=False)
dot(*tr["E"], K["gnd"])
t(700, byy + 128, "GND", 13, a="middle")
S.append(f'<rect x="620" y="556" width="510" height="46" rx="6" '
         f'fill="#e8f5e9" stroke="#43a047" stroke-width="1.2"/>')
t(632, 578, "NPN: 2N2222 / BC337 / S8050. W kodzie tez PWM na IO35.", 12.5)

# ===== PANEL: poprawka dzielnika ECHO =====
S.append(f'<rect x="30" y="640" width="1120" height="120" rx="10" '
         f'fill="#fff8e1" stroke="{K["ostrz"]}" stroke-width="1.6"/>')
t(48, 668, "POPRAWKA DZIELNIKA ECHO (Twoje 1k/3k lub 1k/5k = 3.75-4.2V "
  "= ZA DUZO dla K210!)", 15, K["ostrz"], "bold")
t(48, 694, "Zasada: Vwy = 5V * R_dol / (R_gora + R_dol) <= 3.3V. Licza sie "
  "PROPORCJE, nie wartosci.", 13)
t(48, 716, "Z Twoich 5k i 10k:  ECHO -> 5k -> wezel(-> IO22) -> 10k -> GND  "
  "=  5V * 10/15 = 3.33 V  (idealnie).", 14, "#1b5e20", "bold")
t(48, 738, "Gorny (od ECHO) MNIEJSZY, dolny (do GND) 2x wiekszy. Wyzsze opory "
  "tu nie szkodza.", 12.5, K["obr"])

# ===== legenda kolorow =====
lx = 40
for nz, c in [("IO35 (sygnal/PWM)", K["sig"]), ("GND", K["gnd"]),
              ("+5V", K["v5"])]:
    S.append(f'<line x1="{lx}" y1="792" x2="{lx+26}" y2="792" stroke="{c}" '
             f'stroke-width="5"/>')
    t(lx + 32, 797, nz, 13)
    lx += 90 + len(nz) * 8

open("schemat_led_buzzer.svg", "w").write(
    f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg">'
    + "".join(S) + "".join(J) + "</svg>")
print("OK led+buzzer:", len(S), "elem")
