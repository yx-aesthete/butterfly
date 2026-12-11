# Sledzenie sylwetki + ZAPIS na karte microSD (do pozniejszego treningu).
# Jak sledzenie_sylwetki.py, ale kazda N-ta klatka leci na /sd/lotXX/
# jako CZYSTY jpg (bez ramek!) + log.csv z detekcjami = gotowe dane
# treningowe (klatka + etykieta). Kazda klatka to osobny plik, wiec
# uderzenie w wode / utrata zasilania nie psuje wczesniejszych klatek.
#
# Karta: microSD 8-32 GB, FAT32 (MBR). Wlozyc PRZED wlaczeniem plytki.
# Bez karty skrypt dziala jak zwykle sledzenie (tylko ostrzega).
import os
import sensor
import time
import KPU as kpu
from machine import Timer, PWM

DIR = 1          # zamien na -1, jesli obrot w przeciwna strone
MAX_ANGLE = 15   # maksymalne wychylenie [stopnie]
SMOOTH = 0.5     # 0..0.9: wieksze = plynniej, wolniejsza reakcja
THRESHOLD = 0.4  # prog pewnosci detekcji
PERSON = 14
ZAPIS_CO = 2     # zapisuj co ktora klatke (2 = co druga; 1 = kazda,
                 # ale kazdy zapis to ~50-150 ms i spada fps sterowania)
JAKOSC = 80      # jakosc jpg (50-90)


def katalog_lotu():
    """Kolejny wolny /sd/lotXX. None, gdy brak karty."""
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


sensor.reset()
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.QVGA)
sensor.skip_frames(30)

tim = Timer(Timer.TIMER0, Timer.CHANNEL0, mode=Timer.MODE_PWM)
servo = PWM(tim, freq=50, duty=7.5, pin=17)

task = kpu.load(0x500000)
anchor = (1.08, 1.19, 3.42, 4.41, 6.63, 11.38, 9.42, 5.11, 16.62, 10.52)
kpu.init_yolo2(task, THRESHOLD, 0.3, 5, anchor)

kat = katalog_lotu()
log = None
if kat:
    log = open(kat + "/log.csv", "w")
    log.write("klatka;t_ms;x;y;w;h;pewnosc;kat_serwa\n")
    print("ZAPIS -> " + kat)
else:
    print("UWAGA: brak karty SD — lece bez zapisu")

angle = 0.0
klatka = 0
t0 = time.ticks_ms()
clock = time.clock()
while True:
    clock.tick()
    img = sensor.snapshot()
    res = kpu.run_yolo2(task, img)
    people = [r for r in res if r.classid() == PERSON] if res else []
    p = max(people, key=lambda r: r.w() * r.h()) if people else None
    # 1) najpierw STEROWANIE (zapis nie moze opozniac serwa)
    if p:
        cx = p.x() + p.w() // 2
        err = (cx - 160) / 160.0
        target = DIR * err * MAX_ANGLE
        angle = SMOOTH * angle + (1.0 - SMOOTH) * target
        servo.duty((angle + 90) / 180 * 10 + 2.5)
    # 2) potem ZAPIS czystej klatki (PRZED rysowaniem ramki!) + log
    if kat and klatka % ZAPIS_CO == 0:
        try:
            img.save("%s/f%05d.jpg" % (kat, klatka), quality=JAKOSC)
            t = time.ticks_diff(time.ticks_ms(), t0)
            if p:
                log.write("%d;%d;%d;%d;%d;%d;%.2f;%.1f\n" % (
                    klatka, t, p.x(), p.y(), p.w(), p.h(), p.value(), angle))
            else:
                log.write("%d;%d;;;;;;%.1f\n" % (klatka, t, angle))
            if klatka % 10 == 0:
                log.flush()      # zeby uderzenie nie zjadlo ogona logu
        except OSError as e:
            print("blad zapisu: %s — wylaczam zapis" % e)
            kat = None
    # 3) podglad w IDE
    if p:
        img.draw_rectangle(p.rect(), thickness=2)
        print("cx=%d kat=%+.1f fps=%.1f" % (
            p.x() + p.w() // 2, angle, clock.fps()))
    else:
        print("brak sylwetki, fps=%.1f" % clock.fps())
    klatka += 1
