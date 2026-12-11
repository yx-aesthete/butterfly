# TRYB CELOWANIA: podglad BEZ modelu (pelny RAM -> JPEG dziala).
# Krzyz na srodku kadru — ustaw go na czerwony krzyz kalibracji na ekranie.
import time
import ubinascii

import sensor

sensor.reset(dual_buff=False)
sensor.set_pixformat(sensor.RGB565)
sensor.set_framesize(sensor.QVGA)
sensor.skip_frames(30)

klatka = 0
print("=== CELOWANIE START ===")
while True:
    img = sensor.snapshot()
    img.draw_cross(160, 120, color=(255, 0, 0), size=14, thickness=2)
    img.draw_rectangle(120, 90, 80, 60, color=(255, 0, 0), thickness=1)
    klatka += 1
    if klatka % 3 == 0:
        img.mean_pool(2, 2)
        img.compress(quality=40)
        print("RAMKA:" + ubinascii.b2a_base64(img).decode().strip())
