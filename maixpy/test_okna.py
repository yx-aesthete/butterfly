# WERYFIKACJA: czy set_windowing to CROP (zysk zasiegu) czy RESIZE (zero zysku)?
# Metoda: ta sama scena, dwa tryby. Mierzymy ile PIKSELI zajmuje ten sam
# detal. Jesli crop -> detal bedzie ~2x wiekszy przy VGA+okno.
import time
import sensor

def ostrosc_i_skala(nazwa):
    """Zwraca 'energie krawedzi' — im wieksze powiekszenie, tym mniej
    krawedzi na piksel (detale sie rozciagaja)."""
    img = sensor.snapshot()
    st = img.get_statistics()
    w, h = img.width(), img.height()
    # srednia bezwzgledna roznica sasiednich pikseli w poziomie
    suma, n = 0, 0
    for y in range(10, h - 10, 4):
        for x in range(10, w - 10, 2):
            suma += abs(img.get_pixel(x, y) - img.get_pixel(x + 1, y))
            n += 1
    print("%-26s %3dx%-3d  jasnosc %3d  energia krawedzi %.2f"
          % (nazwa, w, h, st.mean(), suma / n))
    return suma / n

sensor.reset(dual_buff=False)
sensor.set_pixformat(sensor.GRAYSCALE)

print("=== TEST set_windowing ===")
sensor.set_framesize(sensor.QVGA)
sensor.skip_frames(30)
a = ostrosc_i_skala("QVGA 320x240 (dzis)")

try:
    sensor.set_framesize(sensor.VGA)
    sensor.set_windowing((320, 240))
    sensor.skip_frames(30)
    b = ostrosc_i_skala("VGA + okno 320x240")
    print()
    print("stosunek energii krawedzi QVGA/VGA-okno = %.2f" % (a / b if b else 0))
    print(">1.3  = CROP dziala: obraz powiekszony, detale rozciagniete (ZYSK ZASIEGU)")
    print("~1.0  = brak zysku (to bylo tylko przeskalowanie)")
except Exception as e:
    print("VGA+okno NIE DZIALA:", e)

# ile fps zostaje przy VGA?
t0 = time.ticks_ms()
for _ in range(20):
    sensor.snapshot()
print("\nVGA+okno: %.1f klatek/s" % (20000.0 / time.ticks_diff(time.ticks_ms(), t0)))
print("=== KONIEC ===")
