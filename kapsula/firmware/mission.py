"""Konfiguracja MISJI — CO kapsula ma robic. Nie myl z config.py.

    config.py    = SPRZET      (piny, adresy, zakresy czujnikow)
    mission.py   = ZACHOWANIE  (pozycje lotek, progi faz, nastawy sterowania)

Zmieniasz strategie lotu, progi albo nastawy? Ruszasz TYLKO ten plik.
Przelutowales cos? Ruszasz TYLKO config.py.

--------------------------------------------------------------------------
SEKWENCJA MISJI
--------------------------------------------------------------------------
    ZASILANIE ON -> lotki POZIOMO (pozycja lotu), czekamy
    PRZENOSZENIE -> lotki POZIOMO (mniejszy opor pod dronem)
    ZRZUT        -> lotki PIONOWO natychmiast + naprowadzanie
    LADOWANIE    -> serwa NA LUZ (nie opieraja sie o grunt) + buzzer

Faza OPADANIE jest ZATRZASKIWANA: nieważkosc trwa tylko na poczatku spadku,
potem opor powietrza przywraca ~1 g. Szczegoly w lib/util/flight_phase.py.
"""

# ==========================================================================
# POZYCJE LOTEK  [stopnie serwa, srodek = 90]
# ==========================================================================
# UWAGA: te wartosci zaleza od TWOJEJ mechaniki i trzeba je skalibrowac.
# Uzyj panelu SCADA (suwaki serw), znajdz kat, przy ktorym lotka jest
# faktycznie pozioma i pionowa, i wpisz je tutaj.
FIN_FLIGHT_DEG = 45           # lotka POZIOMO — faza lotu pod dronem
FIN_DESCENT_DEG = 135         # lotka PIONOWO — faza opadania, sterowanie
FIN_TRIM_DEG = (0, 0, 0, 0)   # korekta mechaniczna kazdej lotki z osobna
FIN_SETTLE_MS = 400           # ile czekac, az serwa dojada po zmianie fazy

# ==========================================================================
# ZACHOWANIE W FAZACH
# ==========================================================================
POWER_UP_FINS = "FLIGHT"      # "FLIGHT" | "DESCENT" | "RELAX"
LAND_RELAX_SERVOS = True      # po ladowaniu odciac PWM (serwa na luz)
LAND_BEEP_COUNT = 5           # buzzer po ladowaniu — ulatwia znalezienie
DROP_BEEP_COUNT = 1           # krotki sygnal w chwili wykrycia zrzutu

# ==========================================================================
# DETEKTOR FAZ — progi wyznaczone z nagran referencyjnych
#   data/imu_20260808_021424.csv  (3 zrzuty, 274 Hz)
#   data/imu_20260808_021908.csv  (300 s bezruchu -> szum i bias)
# ==========================================================================
PH_FREEFALL_G = 0.45          # zrzuty mialy |a|sr 0,15-0,18 g
PH_FREEFALL_MS = 200          # zrzuty 301-401 ms, odbicia 100-104 ms
PH_IMPACT_G = 2.0             # uderzenia dobijaly do 3,46 g
PH_STILL_GYRO_DPS = 8.0       # na ziemi realnie 1,3 dps
PH_STILL_DEV_G = 0.02         # na ziemi realnie 0,005 g
PH_LANDED_MS = 1500
PH_MOVING_MS = 300            # debounce — bez niego migotal stan na bezruchu
PH_ACC_SCALE = 1.0440         # zmierzony blad skali -4,2% (|a|=0,958 zamiast 1,0)

# ==========================================================================
# NAPROWADZANIE NA CEL  (wspolrzedne celu w pikselach wzgledem srodka kadru)
# ==========================================================================
GUIDE_ENABLED = True
GUIDE_KP = 0.09               # stopni wychylenia na piksel uchybu
GUIDE_MAX_DEG = 20            # maks. wychylenie od naprowadzania
GUIDE_DEADZONE_PX = 10        # martwa strefa — nie goni szumu
GUIDE_TIMEOUT_MS = 1200       # brak celu dluzej niz to -> lotki neutralnie

# ==========================================================================
# TLUMIENIE WIROWANIA  (kluczowe: wirujaca kapsula = oslepiona kamera)
# ==========================================================================
# Cztery lotki wychylone ZGODNIE (w tym samym sensie obrotu) daja moment
# wokol osi pionowej. Uzywamy tego jako TLUMIKA PREDKOSCI, nie regulatora
# kata: wychylenie proporcjonalne do -gyro_z gasi obrot, zamiast go gonic.
# Regulator kata w tej roli sam rozkreca oscylacje.
YAW_DAMP_ENABLED = True
YAW_DAMP_KD = 0.05            # stopni na kazdy deg/s obrotu
YAW_DAMP_MAX_DEG = 15
# Powyzej tej predkosci obrotu obraz jest rozmazany i naprowadzanie na nim
# szkodzi (goni artefakty). Wstrzymujemy naprowadzanie i najpierw gasimy wir.
YAW_BLIND_DPS = 120

# Laczny limit wychylenia od neutralnej pozycji fazy (naprowadzanie + tlumienie)
FIN_MAX_DEFLECT_DEG = 30

# ==========================================================================
# ROZPOZNAWANIE OBRAZU (YOLO KPU) — model JEDNOKLASOWY 'Person' (SAR ladowy)
# ==========================================================================
# WAZNE: te wartosci MUSZA pasowac do modelu, ktorym trenowano
# (model/config_dataset2.json). Wczesniej byly tu resztki po 12-klasowym
# zbiorze — zle kotwice i zly indeks klasy = rozjechana detekcja.
YOLO_MODEL_PATH = "/sd/model.kmodel"
# Model DWUKLASOWY (sorted): person=0, vehicle=1
YOLO_LABELS = ("person", "vehicle")
YOLO_TARGET_CLASS = -1             # -1 = naprowadzaj na DOWOLNY cel (oba)
# Prog 0.25: przy nim zmierzono pojazd 90% detekcji, 74% trafien w srodek,
# a puste sceny 88% czyste (12% false-positive). Nizej = wiecej szumu na tle.
YOLO_THRESHOLD = 0.25
YOLO_NMS = 0.3
YOLO_CLASSES = 2                   # person + vehicle
YOLO_GRID = 7                      # 224/32 (5 maxpool) = siatka 7x7
# kmodel v4 wymaga kpu.set_outputs(task, 0, GRID, GRID, CH), gdzie
# CH = n_kotwic * (5 + n_klas) = 5 * (5+2) = 35
YOLO_OUT_CH = (5 * (5 + YOLO_CLASSES))
# Kotwice k-means z syntetycznego zbioru (rzadkie sceny, person+vehicle)
YOLO_ANCHORS = (0.75, 0.76827, 1.48174, 1.30095, 2.837, 1.76698,
                2.14159, 2.69848, 3.58666, 3.24547)
# Automatyczny "cyfrowy zoom" (wieloskalowosc): jesli wykryjemy cel blisko srodka - powiekszamy
YOLO_AUTO_ZOOM = True
