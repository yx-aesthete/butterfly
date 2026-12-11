"""Mikser lotek: faza lotu + cel + zyroskop  ->  cztery katy serw.

UKLAD LOTEK (patrzac z gory, wzdluz osi opadania):

              lotka 0  (0 stopni, "przod")
                  |
    lotka 3 ----  +  ---- lotka 1        obrot dodatni = w prawo (yaw)
                  |
              lotka 2  (180 stopni)

Para 0/2 dziala w jednej osi, para 1/3 w drugiej — roznicowo. Wychylenie
WSZYSTKICH czterech w tym samym sensie obrotu daje moment wokol osi
pionowej i tego uzywamy do gaszenia wirowania.

DLACZEGO TLUMIENIE, A NIE REGULACJA KATA
----------------------------------------
Wirowanie zwalcza sie karac PREDKOSC obrotu (-Kd * gyro_z), a nie dazac do
zadanego kata. Regulator kata w spadajacym, slabo stlumionym obiekcie sam
podtrzymuje oscylacje: przeregulowuje, wraca, przeregulowuje. Czysty tlumik
tylko odbiera energie ruchowi obrotowemu i nie ma czego przeregulowac.

DLACZEGO PRZY SZYBKIM OBROCIE WSTRZYMUJEMY NAPROWADZANIE
--------------------------------------------------------
Powyzej ~120 deg/s klatka jest rozmazana, a wykryty "cel" czesto jest
artefaktem. Naprowadzanie na taki cel dokłada energii do wiru. Wiec:
najpierw gasimy obrot, potem sterujemy.

Czysty Python (bez MaixPy) — testowalne na hoscie: tools/test_mission.py
"""

GROUND = 0
CARRIED = 1
DESCENT = 2


def _clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


class FinMixer:
    def __init__(self, flight_deg=45, descent_deg=135, trim=(0, 0, 0, 0),
                 max_deflect=30, guide_kp=0.09, guide_max=20, deadzone_px=10,
                 yaw_kd=0.05, yaw_max=15, blind_dps=120,
                 guide_enabled=True, yaw_enabled=True):
        self.flight_deg = flight_deg
        self.descent_deg = descent_deg
        self.trim = tuple(trim)
        self.max_deflect = max_deflect
        self.guide_kp = guide_kp
        self.guide_max = guide_max
        self.deadzone = deadzone_px
        self.yaw_kd = yaw_kd
        self.yaw_max = yaw_max
        self.blind_dps = blind_dps
        self.guide_enabled = guide_enabled
        self.yaw_enabled = yaw_enabled
        self.blinded = False          # czy naprowadzanie jest wstrzymane

    def base_for(self, phase):
        """Neutralna pozycja lotek dla fazy."""
        return self.descent_deg if phase == DESCENT else self.flight_deg

    def compute(self, phase, dx=None, dy=None, gyro_z=0.0):
        """Zwraca (katy4, opis).

        dx, dy — uchyb celu w pikselach wzgledem srodka kadru (None = brak celu).
        gyro_z — predkosc obrotu wokol osi pionowej [deg/s].
        """
        base = self.base_for(phase)
        # Poza opadaniem lotki stoja w pozycji fazy — zadnego sterowania.
        if phase != DESCENT:
            self.blinded = False
            return [_clamp(base + t, 0, 180) for t in self.trim], {
                "base": base, "guide": (0.0, 0.0), "yaw": 0.0, "blinded": False}

        # --- tlumienie wirowania ---
        yaw = 0.0
        if self.yaw_enabled:
            yaw = _clamp(-self.yaw_kd * gyro_z, -self.yaw_max, self.yaw_max)

        # --- naprowadzanie (wstrzymane, gdy kapsula wiruje za szybko) ---
        self.blinded = abs(gyro_z) > self.blind_dps
        gx = gy = 0.0
        if self.guide_enabled and not self.blinded \
                and dx is not None and dy is not None:
            if abs(dx) > self.deadzone:
                gx = _clamp(self.guide_kp * dx, -self.guide_max, self.guide_max)
            if abs(dy) > self.deadzone:
                gy = _clamp(self.guide_kp * dy, -self.guide_max, self.guide_max)

        # --- mikser: para 0/2 w osi Y kadru, para 1/3 w osi X ---
        d = (gy + yaw, gx + yaw, -gy + yaw, -gx + yaw)
        out = []
        for i in range(4):
            v = _clamp(d[i], -self.max_deflect, self.max_deflect)
            out.append(_clamp(base + v + self.trim[i], 0, 180))
        return out, {"base": base, "guide": (gx, gy), "yaw": yaw,
                     "blinded": self.blinded}
