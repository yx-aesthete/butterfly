# PODGLAD W SKALI SZAROSCI: 1 bajt/piksel — odporny na przekłamanie
# kolejnosci bajtow na magistrali DVP (test hipotezy o tasmie).
import time
import ubinascii

import sensor

sensor.reset(dual_buff=False)
sensor.set_pixformat(sensor.GRAYSCALE)
sensor.set_framesize(sensor.QVGA)
sensor.skip_frames(30)

klatka = 0
print("=== PODGLAD SZARY START ===")
while True:
    img = sensor.snapshot()
    img.draw_cross(160, 120, color=(255, 255, 255), size=14, thickness=2)
    klatka += 1
    if klatka % 3 == 0:
        img.mean_pool(2, 2)
        img.compress(quality=45)
        print("RAMKA:" + ubinascii.b2a_base64(img).decode().strip())
