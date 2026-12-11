# SAR Person — maszyna faz sterowana wysokoscia (Maix Bit / OV2640 + obiektyw 6mm)
#
# Faza A (>20 m)  : szeroki FOV, CNN nie widzi sylwetek -> find_blobs (kontrast)
# Faza B (5-20 m) : QVGA pelne FOV + kpu YOLOv2 (sylwetki widoczne)
# Faza C (<5 m)   : VGA + windowing(224) = ~2.86x crop natywny, nizszy prog,
#                   blad srodka -> korekta serw (tu tylko print)
#
# Wysokosc: integracja opadania od deploy + korekta z wielkosci boxa,
#           ponizej ~4.5 m nadpisywana przez HC-SR04 (jesli podlaczony).
# Jeden kmodel w RAM; miedzy fazami zmieniamy tylko parametry runtime.
#
# Wgraj na SD: model_dataset2.kmodel + ten plik.
# Po treningu zaktualizuj ANCHOR/wyjscia z kotwice_dataset2.txt!
import time
import sensor
import image
import KPU as kpu

# ── model (z kotwice_dataset2.txt) ──
KLASY = ["Person"]
ANCHOR = (0.43133, 0.89506, 0.63636, 1.45042, 0.99456,
          2.24019, 1.11524, 1.30553, 1.77642, 2.23732)
GRID = 7
OUT_DIM = 30  # 5 kotwic * (5 + 1 klasa)

# ── fazy ──
ALT_BLOB = 20.0      # m: powyzej -> faza A (bloby)
ALT_TERMINAL = 5.0   # m: ponizej -> faza C (VGA+windowing)
PROG_B = 0.35
PROG_C = 0.20
NMS = 0.3

# ── estymator wysokosci ──
ALT0 = 30.0          # m: wysokosc deployu (ustaw wg misji)
DESCENT = 4.0        # m/s: nominalne opadanie kapsuly
# box->wysokosc: h_px @224 ~= K / alt  (obiektyw 6 mm, czlowiek 1.7 m, skos 45 st.)
K_BOX = 600.0
BOX_BLEND = 0.35     # ile ufamy korekcie z boxa

# HC-SR04 na kapsule (ESP32) — jesli echo dociera po UART, podepnij tutaj.
def ultrasonic_m():
    return None  # brak na Maix Bit w podgladzie


class AltEstimator:
    def __init__(self):
        self.t0 = time.ticks_ms()
        self.alt = ALT0

    def update(self, box_h_px=None):
        t = time.ticks_diff(time.ticks_ms(), self.t0) / 1000.0
        dead_reckon = ALT0 - DESCENT * t
        if dead_reckon < 0.0:
            dead_reckon = 0.0
        self.alt = dead_reckon
        if box_h_px and box_h_px > 4:
            alt_box = K_BOX / box_h_px
            self.alt = (1.0 - BOX_BLEND) * self.alt + BOX_BLEND * alt_box
        us = ultrasonic_m()
        if us is not None and us < 4.5:
            self.alt = us
        return self.alt


# ── sensor + kpu ──
def sensor_qvga():
    sensor.set_framesize(sensor.QVGA)
    sensor.set_windowing(None)
    sensor.skip_frames(4)


def sensor_vga_window():
    sensor.set_framesize(sensor.VGA)
    sensor.set_windowing((224, 224))
    sensor.skip_frames(4)


sensor.reset(dual_buff=False)
sensor.set_pixformat(sensor.RGB565)
sensor.set_auto_exposure(True)
sensor_qvga()
sensor.skip_frames(30)

task = kpu.load("/sd/model_dataset2.kmodel")
kpu.set_outputs(task, 0, GRID, GRID, OUT_DIM)
kpu.init_yolo2(task, PROG_B, NMS, 5, ANCHOR)
prog_active = PROG_B

# bloby: ciemne i jasne plamy na L-kanale (wysoki kontrast na gruncie)
BLOB_DARK = (0, 45, -128, 127, -128, 127)
BLOB_BRIGHT = (70, 100, -128, 127, -128, 127)
BLOB_PIX_MIN = 25


def set_prog(p):
    global prog_active
    if p != prog_active:
        kpu.init_yolo2(task, p, NMS, 5, ANCHOR)
        prog_active = p


est = AltEstimator()
phase = "B"
clock = time.clock()
print("=== SAR phase machine START (alt0=%.0fm) ===" % ALT0)

while True:
    clock.tick()
    alt = est.alt

    # ── wybor fazy (histereza 1 m) ──
    new_phase = phase
    if alt > ALT_BLOB + 1.0:
        new_phase = "A"
    elif alt > ALT_TERMINAL + 1.0:
        new_phase = "B"
    elif alt < ALT_TERMINAL - 0.5:
        new_phase = "C"

    if new_phase != phase:
        print(">> PHASE %s -> %s (alt=%.1fm)" % (phase, new_phase, alt))
        if new_phase == "C":
            sensor_vga_window()
            set_prog(PROG_C)
        else:
            if phase == "C":
                sensor_qvga()
            set_prog(PROG_B)
        phase = new_phase

    img = sensor.snapshot()

    if phase == "A":
        # kontrastowe plamy — kandydaci na kontakt z gruntem
        blobs = img.find_blobs([BLOB_DARK, BLOB_BRIGHT],
                               pixels_threshold=BLOB_PIX_MIN,
                               area_threshold=BLOB_PIX_MIN, merge=True)
        best = None
        for b in blobs:
            if best is None or b.pixels() > best.pixels():
                best = b
        if best:
            img.draw_rectangle(best.rect(), color=(255, 255, 0), thickness=2)
            print("A alt=%.1f blob @%d,%d px=%d | fps %.1f"
                  % (alt, best.cx(), best.cy(), best.pixels(), clock.fps()))
        else:
            print("A alt=%.1f szukam blobow | fps %.1f" % (alt, clock.fps()))
        est.update()
        continue

    # ── fazy B i C: CNN ──
    res = kpu.run_yolo2(task, img)
    if res:
        r = max(res, key=lambda x: x.w() * x.h())
        img.draw_rectangle(r.rect(), color=(0, 255, 0), thickness=2)
        cx = r.x() + r.w() // 2
        cy = r.y() + r.h() // 2
        img.draw_cross(cx, cy, color=(255, 0, 0), size=8, thickness=2)
        # wysokosc z wielkosci sylwetki (h w px na wejsciu 224)
        est.update(box_h_px=r.h())
        if phase == "C":
            # blad srodka dla serw (tu tylko print; kapsula czyta po UART)
            ex = cx - 112
            ey = cy - 112
            print("C alt=%.1f %s %.0f%% err=(%d,%d) | fps %.1f"
                  % (alt, KLASY[0], r.value() * 100, ex, ey, clock.fps()))
        else:
            print("B alt=%.1f %s %.0f%% @ %d,%d | fps %.1f"
                  % (alt, KLASY[0], r.value() * 100, cx, cy, clock.fps()))
    else:
        est.update()
        print("%s alt=%.1f szukam... | fps %.1f" % (phase, alt, clock.fps()))
