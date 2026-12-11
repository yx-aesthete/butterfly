"""Rejestrator lotu: klatki na SD + metadane, zeby dalo sie potem
POWIEDZIEC DLA KAZDEJ WYSOKOSCI, czy kamera widzi czlowieka.

CO ZAPISUJE (katalog /sd/lotNN/):
  k00001.jpg   czysta klatka (BEZ ramek — nadaje sie na dane treningowe)
  meta.csv     jedna linia na ZAPISANA klatke: czas, faza, wysokosc, detekcja
  ses.txt      naglowek sesji: rozdzielczosc, jakosc, model, profil wysokosci

DLACZEGO SEKWENCJA JPEG, A NIE .AVI
-----------------------------------
Modul `video` (jest tylko w PELNYM firmware) nagrywa MJPEG AVI, ale
avi_record_finish() dopiero na koncu wpisuje rozmiar RIFF, rozmiar bloku
movi i liczbe klatek — i nie zapisuje indeksu idx1 w ogole. Zanik zasilania
albo uderzenie w wode = plik z zerowym licznikiem klatek, ktorego zaden
odtwarzacz normalnie nie otworzy. Dodatkowo record() ma w srodku petle
busy-wait wymuszajaca zadany interwal, wiec BLOKUJE petle sterowania.
Sekwencja osobnych .jpg jest odporna: kazdy plik jest zamkniety zaraz po
zapisie, wiec urwanie zasilania kosztuje najwyzej ostatnia klatke.

JAK POWSTAJE WYSOKOSC
---------------------
HC-SR04 to dalmierz do ~4 m — na wysokosci przelotowej NIE MA prawa nic
zwrocic. Sluzy tylko do ostatnich metrow. Wysokosc przelotowa bierze sie z
PROFILU: pilot leci schodkami wg harmonogramu, a kapsula sama pilnuje czasu
i sygnalizuje buzzerem moment zmiany stopnia. Dzieki temu kazda klatka ma
przypisana NOMINALNA wysokosc bez zadnego dodatkowego czujnika.
Jesli dojdzie barometr (BMP280 na tej samej magistrali I2C0) — podepnij go
przez parametr `zrodlo_alt` i profil stanie sie tylko kontrola krzyzowa.
"""
import gc
import os
import sys
import time

from machine import I2C

from config import (HC_ECHO, HC_TIMEOUT_US, HC_TRIG, I2C_FREQ, I2C_SCL,
                    I2C_SDA, LED_PIN, MPU_ACC_G, MPU_ADDR, MPU_GYR_DPS,
                    SIGNAL_DUTY, SIGNAL_FREQ, SIGNAL_PIN)
from util.flight_phase import FlightPhase

# --- co i jak zapisywac -----------------------------------------------
# JAKOSC: nie schodz ponizej 60. W jpeg.c enkoder przelacza podprobkowanie
# chrominancji progami: >=60 daje 4:4:4, 36..59 daje 4:2:1, <=35 daje 4:2:0.
# Na granicy zasiegu czlowiek ma ~20-30 px, czyli 3-4 makrobloki — 4:2:0
# skasowalby dokladnie ten detal, ktory chcemy zmierzyc.
# QVGA: q50 ~5 KB, q70 ~9 KB, q85 ~18 KB na klatke.
JAKOSC = 80
ZAPIS_CO = 1         # zapisuj co ktora klatke petli
FLUSH_CO = 10        # co ile klatek f_sync na meta.csv (kompromis: ryzyko
                     # utraty ogona logu vs. dodatkowe ~2 zapisy sektorow)
DETEKCJA = True      # False = tylko nagrywaj (szybciej, model offline)
MODEL_ADDR = 0x500000
PROG = 0.3           # nisko celowo: chcemy WIEDZIEC, gdzie zaczyna widziec
KLASA_OSOBA = 14     # VOC: person
KOTWICE = (1.08, 1.19, 3.42, 4.41, 6.63, 11.38, 9.42, 5.11, 16.62, 10.52)

# --- profil wysokosci: (sekunda_od_startu, wysokosc_m) ----------------
# Pilot trzyma kazdy stopien do nastepnego wpisu. Kapsula piszczy przy
# zmianie stopnia — 1 pisk = stopien 1, 2 piski = stopien 2 itd.
# 30 s na stopien przy 5 fps = 150 klatek na wysokosc, az nadto na
# wiarygodny procent detekcji.
PROFIL = ((0, 0), (20, 5), (50, 10), (80, 15), (110, 20), (140, 30),
          (170, 40), (200, 50), (230, 60), (260, 80), (290, 0))


def katalog_lotu():
    """Kolejny wolny /sd/lotNN. None, gdy karty nie ma.

    Listuje TYLKO korzen /sd — nigdy katalog z klatkami. Przy 3000 plikach
    os.listdir() alokuje 3000 stringow w 512 KB stercie GC i potrafi
    wywrocic sie na MemoryError.
    """
    try:
        istniejace = os.listdir("/sd")
    except OSError:
        return None
    n = 0
    while ("lot%02d" % n) in istniejace:
        n += 1
    sciezka = "/sd/lot%02d" % n
    os.mkdir(sciezka)
    return sciezka


def stopien(t_s):
    """(indeks_stopnia, wysokosc_m) dla czasu t_s sekund od startu."""
    idx, alt = 0, PROFIL[0][1]
    for i, (t, a) in enumerate(PROFIL):
        if t_s >= t:
            idx, alt = i, a
        else:
            break
    return idx, alt


def _buduj():
    """Kazdy podsystem osobno — brak jednego nie moze zabic nagrywania."""
    from drivers.camera import Camera
    from drivers.hcsr04 import HCSR04
    from drivers.led import Led
    from drivers.mpu6050 import MPU6050
    from drivers.signal_io import SignalIO
    from Maix import GPIO
    from fpioa_manager import fm

    def _try(nazwa, fn):
        try:
            o = fn()
            print("#OK " + nazwa)
            return o
        except Exception as e:
            print("#FAIL %s: %s" % (nazwa, e))
            return None

    i2c = I2C(I2C.I2C0, freq=I2C_FREQ, scl=I2C_SCL, sda=I2C_SDA)

    def _hc():
        fm.register(HC_TRIG, fm.fpioa.GPIOHS0, force=True)
        fm.register(HC_ECHO, fm.fpioa.GPIOHS1, force=True)
        return HCSR04(GPIO(GPIO.GPIOHS0, GPIO.OUT),
                      GPIO(GPIO.GPIOHS1, GPIO.IN), HC_TIMEOUT_US)

    cam = _try("kamera", Camera)
    mpu = _try("mpu6050", lambda: MPU6050(i2c, MPU_ADDR, MPU_ACC_G,
                                          MPU_GYR_DPS))
    hc = _try("hcsr04", _hc)
    sig = _try("buzzer", lambda: SignalIO(SIGNAL_PIN, SIGNAL_FREQ,
                                          SIGNAL_DUTY))
    led = _try("led", lambda: Led(LED_PIN))
    return cam, mpu, hc, sig, led


def _zaladuj_model():
    import KPU as kpu
    task = kpu.load(MODEL_ADDR)          # z FLASHA, nie z /sd i nie do RAM
    kpu.init_yolo2(task, PROG, 0.3, 5, KOTWICE)
    return kpu, task


def run():
    kat = None
    meta = None
    try:
        cam, mpu, hc, sig, led = _buduj()
        if cam is None:
            print("#FATAL bez kamery nie ma czego nagrywac")
            return

        kpu = task = None
        if DETEKCJA:
            try:
                kpu, task = _zaladuj_model()
                print("#OK model 0x%x" % MODEL_ADDR)
            except Exception as e:
                print("#FAIL model: %s — nagrywam bez detekcji" % e)

        kat = katalog_lotu()
        if kat is None:
            print("#FATAL brak /sd. FAT32 + MBR, karta wlozona PRZED "
                  "wlaczeniem plytki. Sprawdz os.listdir('/')")
            return
        print("#ZAPIS -> " + kat)

        with open(kat + "/ses.txt", "w") as f:
            f.write("rozdzielczosc=QVGA 320x240\njakosc=%d\nzapis_co=%d\n"
                    "detekcja=%d\nmodel=0x%x\nprog=%.2f\nprofil=%s\n"
                    % (JAKOSC, ZAPIS_CO, bool(kpu), MODEL_ADDR, PROG,
                       str(PROFIL)))

        meta = open(kat + "/meta.csv", "w")
        meta.write("klatka;t_ms;stopien;alt_nom_m;faza;dist_cm;"
                   "ax;ay;az;amag;det;x;y;w;h;conf;ms_petli;ms_zapisu\n")

        faza = FlightPhase()
        t0 = time.ticks_ms()
        klatka = 0
        zapisane = 0
        ost_stopien = -1
        dist = -1.0
        ms_zapisu = 0
        zapis_zywy = True

        while True:
            t_petli = time.ticks_ms()
            t_ms = time.ticks_diff(t_petli, t0)
            idx, alt = stopien(t_ms // 1000)
            if idx != ost_stopien:
                ost_stopien = idx
                print("#STOPIEN %d -> %d m (t=%d s)" % (idx, alt, t_ms // 1000))
                if sig:
                    try:
                        sig.beep(max(1, idx))
                    except Exception:
                        pass

            img = cam.snapshot()

            # 1) DETEKCJA przed zapisem — chcemy wiedziec, czy widzi
            det = p = None
            if kpu and task:
                try:
                    res = kpu.run_yolo2(task, img)
                    if res:
                        ludzie = [r for r in res
                                  if r.classid() == KLASA_OSOBA]
                        if ludzie:
                            p = max(ludzie, key=lambda r: r.w() * r.h())
                            det = 1
                    if det is None:
                        det = 0
                except Exception as e:
                    print("#KPUERR", e)
                    det = -1

            # 2) IMU + faza lotu
            ax = ay = az = 0.0
            if mpu:
                try:
                    d = mpu.read()
                    ax, ay, az = d["accel"]
                    gx, gy, gz = d["gyro"]
                    faza.update(ax, ay, az, gx, gy, gz, t_ms)
                except Exception:
                    pass
            amag = (ax * ax + ay * ay + az * az) ** 0.5

            # 3) HC-SR04 rzadko (kazdy pomiar to do 30 ms blokady na timeout)
            if hc and klatka % 5 == 0:
                try:
                    dist = hc.distance_cm()
                except Exception:
                    dist = -1.0

            # 4) ZAPIS czystej klatki — PRZED rysowaniem czegokolwiek
            if zapis_zywy and klatka % ZAPIS_CO == 0:
                tz = time.ticks_ms()
                try:
                    img.save("%s/k%05d.jpg" % (kat, klatka), quality=JAKOSC)
                    zapisane += 1
                except MemoryError as e:
                    # fb_alloc_all() w jpeg_write nie dostal pamieci
                    print("#MEM zapis: %s — gc.collect i probuje dalej" % e)
                    gc.collect()
                except OSError as e:
                    print("#SDERR %s — WYLACZAM zapis, lece dalej" % e)
                    zapis_zywy = False
                ms_zapisu = time.ticks_diff(time.ticks_ms(), tz)

                if p:
                    meta.write("%d;%d;%d;%d;%d;%.1f;%.3f;%.3f;%.3f;%.3f;"
                               "%d;%d;%d;%d;%d;%.2f;%d;%d\n"
                               % (klatka, t_ms, idx, alt, faza.state, dist,
                                  ax, ay, az, amag, det, p.x(), p.y(),
                                  p.w(), p.h(), p.value(),
                                  time.ticks_diff(time.ticks_ms(), t_petli),
                                  ms_zapisu))
                else:
                    meta.write("%d;%d;%d;%d;%d;%.1f;%.3f;%.3f;%.3f;%.3f;"
                               "%s;;;;;;%d;%d\n"
                               % (klatka, t_ms, idx, alt, faza.state, dist,
                                  ax, ay, az, amag,
                                  "" if det is None else str(det),
                                  time.ticks_diff(time.ticks_ms(), t_petli),
                                  ms_zapisu))
                if zapisane % FLUSH_CO == 0:
                    meta.flush()

            if led:
                try:
                    led.set(1 if det else 0)
                except Exception:
                    pass

            if klatka % 25 == 0:
                print("#T %d s stopien=%d alt=%d m faza=%s det=%s "
                      "zapis=%d ms klatek=%d wolne=%d KB"
                      % (t_ms // 1000, idx, alt, faza.name, det, ms_zapisu,
                         zapisane, gc.mem_free() // 1024))
            klatka += 1

    except KeyboardInterrupt:
        print("#STOP recznie")
    except Exception as e:
        print("#FATAL", e)
        sys.print_exception(e)
    finally:
        if meta:
            try:
                meta.flush()
                meta.close()
                print("#ZAMKNIETE meta.csv")
            except Exception:
                pass
