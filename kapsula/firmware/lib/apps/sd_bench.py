"""Benchmark karty SD — ZMIERZ, nie zgaduj.

Predkosc zapisu na K210 zalezy od EGZEMPLARZA karty bardziej niz od
czegokolwiek innego: sterownik (components/drivers/sd_card/src/sdcard.c)
zapisuje KAZDY sektor 512 B osobna komenda CMD24 (single block write) —
nie ma CMD25 (multi-block). Po kazdym sektorze czeka na koniec programowania
karty, odpytujac ja BAJT PO BAJCIE. Dlatego liczy sie nie "class 10" tylko
czas zajetosci karty po pojedynczym bloku, a ten rozni sie 10-krotnie
miedzy kartami.

Ten skrypt mierzy to, co naprawde boli w locie:
  1. surowa przepustowosc sekwencyjna (bez FS-owego narzutu),
  2. narzut open/write/close na PLIK (kazda klatka to osobny plik),
  3. czas kompresji JPEG na K210 (to CPU, nie karta),
  4. pelny cykl snapshot -> save dla kilku rozdzielczosci i jakosci,
  5. NAJGORSZA klatke — bo to ona gubi petle sterowania, nie srednia.

Uruchomienie: bez modelu KPU i bez IDE (IDE kradnie ~polowe fps).
"""
import gc
import os
import sys
import time

import sensor

KAT = "/sd/bench"
POWTORZENIA = 30


def _ms():
    return time.ticks_ms()


def _diff(t0):
    return time.ticks_diff(time.ticks_ms(), t0)


def _stat_ms(probki):
    """(srednia, mediana, max) w ms — max jest najwazniejszy."""
    s = sorted(probki)
    n = len(s)
    return (sum(s) / n, s[n // 2], s[-1])


def _sprzataj():
    try:
        for f in os.listdir(KAT):
            os.remove(KAT + "/" + f)
        os.rmdir(KAT)
    except OSError:
        pass


def karta_jest():
    """True, gdy /sd rzeczywiscie zamontowane (nie mylic z istnieniem slotu)."""
    try:
        return "sd" in os.listdir("/")
    except OSError:
        return False


def test_surowy(mb_kb=512, blok=4096):
    """Sekwencyjny zapis jednego duzego pliku — gorna granica przepustowosci."""
    dane = b"\xa5" * blok
    n = (mb_kb * 1024) // blok
    f = open(KAT + "/raw.bin", "wb")
    t0 = _ms()
    for _ in range(n):
        f.write(dane)
    f.flush()
    f.close()
    dt = _diff(t0)
    kbs = (mb_kb * 1000.0) / max(1, dt)
    print("#SUROWY %d KB w %d ms -> %.0f KB/s (blok %d B)"
          % (mb_kb, dt, kbs, blok))
    os.remove(KAT + "/raw.bin")
    return kbs


def test_pliki(ile=50, rozmiar=5120):
    """Narzut na PLIK: open + write + close + wpis w katalogu FAT."""
    dane = b"\xa5" * rozmiar
    czasy = []
    for i in range(ile):
        t0 = _ms()
        f = open("%s/p%05d.bin" % (KAT, i), "wb")
        f.write(dane)
        f.close()
        czasy.append(_diff(t0))
    sr, med, mx = _stat_ms(czasy)
    print("#PLIKI %d x %d B: sr %.1f ms, mediana %.0f ms, MAX %.0f ms"
          % (ile, rozmiar, sr, med, mx))
    for i in range(ile):
        os.remove("%s/p%05d.bin" % (KAT, i))
    return sr, mx


def test_klatki(framesize, nazwa, jakosc, powt=POWTORZENIA):
    """Pelny cykl: snapshot -> (kompresja) -> zapis pliku .jpg.

    Rozbija czas na CPU (kompresja) i karte (zapis), bo lekarstwo na
    kazde z nich jest inne: mniejsza rozdzielczosc vs rzadszy zapis.
    """
    try:
        sensor.set_framesize(framesize)
        sensor.skip_frames(10)
    except Exception as e:
        print("#POMIN %s: %s" % (nazwa, e))
        return None

    t_snap, t_zapis, rozmiary = [], [], []
    sciezka = KAT + "/k.jpg"
    for i in range(powt):
        gc.collect()
        t0 = _ms()
        img = sensor.snapshot()
        t_snap.append(_diff(t0))
        t0 = _ms()
        try:
            # save() na obrazie RGB565 robi fb_alloc_all() + jpeg_compress
            # + zapis. To jest ten wariant, ktorego uzywa sie w locie.
            img.save(sciezka, quality=jakosc)
        except Exception as e:
            print("#BLAD %s q%d: %s" % (nazwa, jakosc, e))
            return None
        t_zapis.append(_diff(t0))
        rozmiary.append(os.stat(sciezka)[6])
    os.remove(sciezka)

    s_sr, s_med, s_mx = _stat_ms(t_snap)
    z_sr, z_med, z_mx = _stat_ms(t_zapis)
    kb = sum(rozmiary) / len(rozmiary) / 1024.0
    fps = 1000.0 / max(1, (s_sr + z_sr))
    print("#KLATKA %-6s q%-2d | snapshot %.0f ms | save sr %.0f / med %.0f / "
          "MAX %.0f ms | %.1f KB | razem %.1f fps"
          % (nazwa, jakosc, s_sr, z_sr, z_med, z_mx, kb, fps))
    return {"nazwa": nazwa, "q": jakosc, "snap": s_sr, "save": z_sr,
            "save_max": z_mx, "kb": kb, "fps": fps}


def test_kompresja(jakosc=60, powt=15):
    """Sam CPU: ile kosztuje JPEG bez dotykania karty (compress in place)."""
    czasy = []
    for _ in range(powt):
        img = sensor.snapshot()
        t0 = _ms()
        img.compress(quality=jakosc)      # UWAGA: niszczy obraz w miejscu
        czasy.append(_diff(t0))
    sr, med, mx = _stat_ms(czasy)
    print("#KOMPRESJA q%d: sr %.0f ms, MAX %.0f ms (to CPU, nie karta)"
          % (jakosc, sr, mx))
    return sr


def run():
    try:
        if not karta_jest():
            print("#FATAL brak /sd — karta niewidoczna. Sprawdz: FAT32 + MBR,"
                  " wlozona PRZED wlaczeniem plytki, os.listdir('/')")
            return
        _sprzataj()
        os.mkdir(KAT)
        print("#BENCH start, wolne GC %d KB" % (gc.mem_free() // 1024))

        test_surowy()
        test_pliki()

        sensor.reset(dual_buff=False)     # dual_buff=True zjada pamiec na fb
        sensor.set_pixformat(sensor.RGB565)
        sensor.skip_frames(30)

        test_kompresja(60)

        wyniki = []
        for fs, nazwa in ((sensor.QQVGA, "QQVGA"),
                          (sensor.QVGA, "QVGA"),
                          (sensor.VGA, "VGA")):
            for q in (50, 70, 85):
                r = test_klatki(fs, nazwa, q)
                if r:
                    wyniki.append(r)

        print("#PODSUMOWANIE (10 min lotu = 600 s)")
        for r in wyniki:
            for fps_cel in (2, 5):
                mb = r["kb"] * fps_cel * 600 / 1024.0
                budzet = 1000.0 / fps_cel
                ok = "OK" if (r["save"] + r["snap"]) < budzet else "ZA WOLNO"
                print("#  %-6s q%-2d @ %d fps -> %5.1f MB / 10 min  [%s]"
                      % (r["nazwa"], r["q"], fps_cel, mb, ok))
        _sprzataj()
        print("#BENCH koniec")
    except Exception as e:
        print("#FATAL", e)
        sys.print_exception(e)
