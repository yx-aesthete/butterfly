# DIAGNOZA KAMERY: sprawdza lacze sterujace (SCCB/I2C) i lacze danych (DVP).
import time

import sensor

print("=== DIAGNOZA KAMERY ===")
try:
    sensor.reset(dual_buff=False)
    print("1) sensor.reset(): OK")
except Exception as e:
    print("1) sensor.reset() BLAD:", e)
    raise SystemExit

try:
    print("2) ID sensora: 0x%04X  (OV2640 = 0x2642)" % sensor.get_id())
except Exception as e:
    print("2) get_id BLAD:", e)

sensor.set_pixformat(sensor.GRAYSCALE)   # tylko luminancja = polowa bitow
sensor.set_framesize(sensor.QVGA)
sensor.skip_frames(30)
img = sensor.snapshot()
st = img.get_statistics()
print("3) GRAYSCALE: srednia %d, min %d, max %d, stddev %d"
      % (st.mean(), st.min(), st.max(), st.stdev()))

# test kolumnowy: czy sasiednie kolumny sa podejrzanie rozne (pasy pionowe)
w, h = img.width(), img.height()
y = h // 2
parz = sum(img.get_pixel(x, y) for x in range(0, w, 2)) / (w // 2)
nieparz = sum(img.get_pixel(x, y) for x in range(1, w, 2)) / (w // 2)
print("4) kolumny parzyste %.0f vs nieparzyste %.0f -> roznica %.0f"
      % (parz, nieparz, abs(parz - nieparz)))
print("   (roznica > 25 = pasy pionowe/zla synchronizacja DVP)")

sensor.set_pixformat(sensor.RGB565)
sensor.skip_frames(20)
img = sensor.snapshot()
sr = img.get_statistics()
print("5) RGB565 kanaly: L=%d A=%d B=%d" % (sr.l_mean(), sr.a_mean(), sr.b_mean()))
print("   (|A| lub |B| > 30 na bialym ekranie = przekłamane bity koloru)")
print("=== KONIEC DIAGNOZY ===")
