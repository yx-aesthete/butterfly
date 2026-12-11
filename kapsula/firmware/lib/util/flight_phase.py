"""Detektor faz lotu: ZIEMIA / PRZENOSZENIE / OPADANIE.

Progi wyznaczone z nagrania referencyjnego (data/imu_20260808_021424.csv,
3 zrzuty przy 274 Hz) oraz z 300 s bezruchu (imu_20260808_021908.csv).

DLACZEGO STAN OPADANIA JEST ZATRZASKIWANY
-----------------------------------------
Nieważkosc trwa TYLKO na poczatku spadku. Gdy poduszka zlapie opor
powietrza i kapsula ustali predkosc opadania, opor rownowazy ciezar i
akcelerometr WRACA do ~1 g — czyli pokazuje to samo, co pod dronem.
Dlatego |a| < prog to ZDARZENIE zrzutu, a nie stan opadania: raz wykryte
zatrzaskuje tryb OPADANIE, ktory trwa az do wykrycia ladowania.

DLACZEGO MINIMALNY CZAS NIEWAZKOSCI
-----------------------------------
Po ladowaniu kapsula sie odbija i kazde odbicie to krotka nieważkosc.
W nagraniu: prawdziwe zrzuty trwaly 301-401 ms, odbicia 100-104 ms.
Prog 200 ms rozdziela je z duzym zapasem.

Modul jest czystym Pythonem (bez importow MaixPy), zeby dalo sie go
odtworzyc na hoscie na nagranym CSV — patrz tools/test_phase.py.
"""
from math import sqrt

GROUND = 0
CARRIED = 1
DESCENT = 2
NAMES = ("ZIEMIA", "PRZENOSZENIE", "OPADANIE")


class FlightPhase:
    def __init__(self, freefall_g=0.45, freefall_ms=200, impact_g=2.0,
                 still_gyro_dps=8.0, still_dev_g=0.02, landed_ms=1500,
                 moving_ms=300, tau_s=0.10, acc_scale=1.0):
        self.freefall_g = freefall_g
        self.freefall_ms = freefall_ms
        self.impact_g = impact_g            # uderzenie = koniec opadania
        self.still_gyro = still_gyro_dps
        self.still_dev = still_dev_g
        self.landed_ms = landed_ms
        self.moving_ms = moving_ms          # debounce wyjscia z bezruchu
        self.tau = tau_s
        self.acc_scale = acc_scale          # korekta bledu skali (np. 1.044)

        self.state = GROUND
        self.ema_a = 1.0
        self.ema_dev = 0.0
        self._t_prev = None
        self._t_ff = None                   # poczatek biezacej nieważkosci
        self._t_still = None                # poczatek biezacego bezruchu
        self._t_move = None                 # poczatek biezacego ruchu
        self.drops = 0                      # ile zrzutow zatrzasnieto
        self.impacts = 0

    def update(self, ax, ay, az, gx, gy, gz, t_ms):
        amag = sqrt(ax * ax + ay * ay + az * az) * self.acc_scale
        gmag = sqrt(gx * gx + gy * gy + gz * gz)

        if self._t_prev is None:
            self.ema_a = amag
            self._t_prev = t_ms
        dt = (t_ms - self._t_prev) / 1000.0
        self._t_prev = t_ms
        if dt <= 0 or dt > 1.0:             # przeskok zegara / zawieszka
            dt = 0.004
        k = dt / (self.tau + dt)            # alfa EMA niezalezna od Hz
        self.ema_a += k * (amag - self.ema_a)
        self.ema_dev += k * (abs(amag - self.ema_a) - self.ema_dev)

        # --- zdarzenie: nieważkosc utrzymana dostatecznie dlugo ---
        if amag < self.freefall_g:
            if self._t_ff is None:
                self._t_ff = t_ms
            elif (t_ms - self._t_ff) >= self.freefall_ms \
                    and self.state != DESCENT:
                self.state = DESCENT
                self.drops += 1
                self._t_still = None
        else:
            self._t_ff = None

        # --- ladowanie: UDERZENIE konczy faze opadania ---
        # Sam bezruch nie wystarczy: kapsula po ladowaniu moze sie toczyc,
        # falowac na wodzie albo zostac od razu podniesiona. Uderzenie jest
        # jednoznaczne i natychmiastowe. Czy to juz ziemia — rozstrzyga
        # ponizsza logika bezruchu.
        if self.state == DESCENT and amag > self.impact_g:
            self.state = CARRIED
            self.impacts += 1
            self._t_still = None
            self._t_move = t_ms

        # --- bezruch vs ruch, obie strony z debounce ---
        # Debounce jest konieczny: w 300 s czystego bezruchu trafialy sie
        # pojedyncze odstajace probki (|a| 0,82..1,09 przy sd 0,004), ktore
        # bez niego przerzucaly stan ZIEMIA -> PRZENOSZENIE i z powrotem.
        still = (self.ema_dev < self.still_dev) and (gmag < self.still_gyro)
        if still:
            self._t_move = None
            if self._t_still is None:
                self._t_still = t_ms
            elif (t_ms - self._t_still) >= self.landed_ms:
                self.state = GROUND
        else:
            self._t_still = None
            if self._t_move is None:
                self._t_move = t_ms
            elif (t_ms - self._t_move) >= self.moving_ms \
                    and self.state == GROUND:
                self.state = CARRIED

        return self.state

    @property
    def name(self):
        return NAMES[self.state]
