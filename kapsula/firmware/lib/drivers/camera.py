"""Cienki wrapper na kamere OV2640: init + klatka jako JPEG base64.

Bez modelu KPU (sam podglad) mamy pelny RAM, wiec kompresja dziala.
mean_pool zmniejsza obraz W MIEJSCU (kluczowe przy malym RAM).
"""
import gc

import sensor
import ubinascii


class Camera:
    def __init__(self, pixformat=None, framesize=None):
        sensor.reset(dual_buff=False)
        sensor.set_pixformat(pixformat if pixformat is not None else sensor.RGB565)
        
        self.mode = "wide"
        # Tryb szeroki: matryca daje 320x240, wycinamy srodek 224x224 (Prawie pelny kat)
        sensor.set_framesize(sensor.QVGA)
        sensor.set_windowing((224, 224))
        
        sensor.skip_frames(30)
        
    def set_mode(self, mode):
        """Przłącza tryb kamery: 'wide' (QVGA crop) lub 'zoom' (VGA crop)"""
        if mode == self.mode:
            return
        if mode == "zoom":
            # Matryca 640x480, wycinamy 224x224 -> ZOOM
            sensor.set_framesize(sensor.VGA)
            sensor.set_windowing((224, 224))
        else:
            # Matryca 320x240, wycinamy 224x224 -> WIDE
            sensor.set_framesize(sensor.QVGA)
            sensor.set_windowing((224, 224))
        sensor.skip_frames(5) # Odczekanie na stabilizacje po zmianie
        self.mode = mode

    def snapshot(self):
        return sensor.snapshot()

    def jpeg_b64(self, img, pool=4, quality=45):
        gc.collect()
        if pool > 1:
            img.mean_pool(pool, pool)
        img.compress(quality=quality)
        return ubinascii.b2a_base64(img).decode().strip()

    @property
    def sensor_id(self):
        return sensor.get_id()
