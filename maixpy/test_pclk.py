# Czy pasy znikaja przy WOLNIEJSZYM zegarze pikseli? (slabsze wymagania
# na jakosc polaczenia). Porownuje "szum kolumnowy" na 3 rozdzielczosciach.
import sensor

def szum_kolumnowy(nazwa):
    img = sensor.snapshot()
    w, h = img.width(), img.height()
    suma = 0
    n = 0
    for y in range(h // 4, 3 * h // 4, 5):
        for x in range(2, w - 2, 2):
            a = img.get_pixel(x - 1, y)
            b = img.get_pixel(x, y)
            c = img.get_pixel(x + 1, y)
            suma += abs(b - (a + c) // 2)   # odchylka kolumny od sasiadow
            n += 1
    print("%-12s szum kolumnowy = %.1f  (czysty obraz: < 6)" % (nazwa, suma / n))

sensor.reset(dual_buff=False)
sensor.set_pixformat(sensor.GRAYSCALE)
for nazwa, rozm in (("QVGA 320x240", sensor.QVGA),
                    ("QQVGA 160x120", sensor.QQVGA),
                    ("QQQVGA 80x60", sensor.QQQVGA)):
    sensor.set_framesize(rozm)
    sensor.skip_frames(25)
    szum_kolumnowy(nazwa)
print("=== KONIEC ===")
