"""Aplikacja MISJI: sekwencja lotu kapsuly.

    ZASILANIE ON -> lotki POZIOMO
    PRZENOSZENIE -> lotki POZIOMO
    ZRZUT        -> lotki PIONOWO natychmiast, naprowadzanie + tlumienie wiru
    LADOWANIE    -> serwa NA LUZ + buzzer

Wszystkie nastawy siedza w firmware/mission.py — tu jest tylko przebieg.

Protokol (nadzbior telemetrii, panel rozumie oba):
  T <t> <ax> <ay> <az> <gx> <gy> <gz> <dist> <s0..s3> <fps>
  P <faza> <nazwa> <zrzuty> <lotki_bazowe> <yaw_cmd> <oslepiona>
  F:<jpeg_b64>
  #<log>
Komendy: C | S <i> <deg> | B <n> | L <0|1> | M <0|1>  (M = misja wl/wyl)
"""
import sys
import time

from machine import I2C
from Maix import GPIO
from fpioa_manager import fm

from config import (CAM_FRAME_EVERY, CAM_JPEG_QUALITY, CAM_POOL, HC_ECHO,
                    HC_TIMEOUT_US, HC_TRIG, I2C_FREQ, I2C_SCL, I2C_SDA,
                    LED_PIN, MPU_ACC_G, MPU_ADDR, MPU_GYR_DPS, SERVO_FREQ,
                    SERVO_LIMIT, SERVO_MAX_DUTY, SERVO_MIN_DUTY, SERVO_PINS,
                    SIGNAL_DUTY, SIGNAL_FREQ, SIGNAL_PIN)
from mission import (DROP_BEEP_COUNT, FIN_DESCENT_DEG, FIN_FLIGHT_DEG,
                     FIN_MAX_DEFLECT_DEG, FIN_TRIM_DEG, GUIDE_DEADZONE_PX,
                     GUIDE_ENABLED, GUIDE_KP, GUIDE_MAX_DEG,
                     LAND_BEEP_COUNT, LAND_RELAX_SERVOS, PH_ACC_SCALE,
                     PH_FREEFALL_G, PH_FREEFALL_MS, PH_IMPACT_G,
                     PH_LANDED_MS, PH_MOVING_MS, PH_STILL_DEV_G,
                     PH_STILL_GYRO_DPS, POWER_UP_FINS, YAW_BLIND_DPS,
                     YAW_DAMP_ENABLED, YAW_DAMP_KD, YAW_DAMP_MAX_DEG,
                     YOLO_MODEL_PATH, YOLO_ANCHORS, YOLO_TARGET_CLASS,
                     YOLO_THRESHOLD, YOLO_NMS, YOLO_AUTO_ZOOM)
from drivers.camera import Camera
import KPU as kpu
from drivers.hcsr04 import HCSR04
from drivers.led import Led
from drivers.mpu6050 import MPU6050
from drivers.servo import ServoBank
from drivers.signal_io import SignalIO
from util.fins import DESCENT, FinMixer
from util.flight_phase import NAMES, FlightPhase
from util.link import CommandReader


def _try(nazwa, fn):
    try:
        obj = fn()
        print("#OK " + nazwa)
        return obj
    except Exception as e:
        print("#FAIL %s: %s" % (nazwa, e))
        return None


def build():
    print("#BUILD start")
    i2c = I2C(I2C.I2C0, freq=I2C_FREQ, scl=I2C_SCL, sda=I2C_SDA)

    def _mpu():
        m = MPU6050(i2c, MPU_ADDR, MPU_ACC_G, MPU_GYR_DPS)
        _ = m.who_am_i
        return m

    def _hc():
        fm.register(HC_TRIG, fm.fpioa.GPIOHS0, force=True)
        fm.register(HC_ECHO, fm.fpioa.GPIOHS1, force=True)
        return HCSR04(GPIO(GPIO.GPIOHS0, GPIO.OUT),
                      GPIO(GPIO.GPIOHS1, GPIO.IN), HC_TIMEOUT_US)

    mpu = _try("mpu6050", _mpu)
    hc = _try("hcsr04", _hc)
    servos = _try("serwa", lambda: ServoBank(
        SERVO_PINS, SERVO_FREQ, SERVO_MIN_DUTY, SERVO_MAX_DUTY, SERVO_LIMIT))
    sig = _try("buzzer", lambda: SignalIO(SIGNAL_PIN, SIGNAL_FREQ, SIGNAL_DUTY))
    led = _try("led", lambda: Led(LED_PIN))
    cam = _try("kamera", Camera)
    print("#BUILD done")
    return mpu, hc, servos, sig, led, cam


def _mixer():
    return FinMixer(FIN_FLIGHT_DEG, FIN_DESCENT_DEG, FIN_TRIM_DEG,
                    FIN_MAX_DEFLECT_DEG, GUIDE_KP, GUIDE_MAX_DEG,
                    GUIDE_DEADZONE_PX, YAW_DAMP_KD, YAW_DAMP_MAX_DEG,
                    YAW_BLIND_DPS, GUIDE_ENABLED, YAW_DAMP_ENABLED)


def _detector():
    return FlightPhase(PH_FREEFALL_G, PH_FREEFALL_MS, PH_IMPACT_G,
                       PH_STILL_GYRO_DPS, PH_STILL_DEV_G, PH_LANDED_MS,
                       PH_MOVING_MS, 0.10, PH_ACC_SCALE)


def run():
    try:
        mpu, hc, servos, sig, led, cam = build()
        cmd = CommandReader()
        mix = _mixer()
        det = _detector()
        print("#READY mpu=%d hc=%d srv=%d sig=%d led=%d cam=%d"
              % (bool(mpu), bool(hc), bool(servos), bool(sig), bool(led),
                 bool(cam)))

        # Inicjalizacja modelu AI na KPU
        task = None
        try:
            from mission import YOLO_GRID, YOLO_OUT_CH
            task = kpu.load(YOLO_MODEL_PATH)
            kpu.set_outputs(task, 0, YOLO_GRID, YOLO_GRID, YOLO_OUT_CH)
            kpu.init_yolo2(task, YOLO_THRESHOLD, YOLO_NMS, len(YOLO_ANCHORS)//2, YOLO_ANCHORS)
            print("#YOLO zaladowano: %s (klasa celu: %d)" % (YOLO_MODEL_PATH, YOLO_TARGET_CLASS))
        except Exception as e:
            print("#YOLO brak lub błąd modelu: %s" % e)

        # --- stan poczatkowy lotek: POZIOMO, od razu po zasilaniu ---
        misja = True
        if servos:
            if POWER_UP_FINS == "RELAX":
                servos.relax()
            else:
                faza0 = DESCENT if POWER_UP_FINS == "DESCENT" else 0
                servos.set_all(mix.compute(faza0)[0])
        print("#START lotki=%s" % POWER_UP_FINS)

        clock = time.clock()
        frame = 0
        dist = -1.0
        prev_state = det.state
        target = None            # (dx, dy) — na razie brak wizji celu
        while True:
            clock.tick()
            for line in cmd.poll():
                try:
                    p = line.split()
                    if not p:
                        continue
                    if p[0] == "M":
                        misja = bool(int(p[1])) if len(p) > 1 else True
                        print("#MISJA %d" % misja)
                    elif p[0] == "C" and servos:
                        servos.center()
                    elif p[0] == "S" and len(p) >= 3 and servos:
                        servos.set(int(p[1]), int(p[2]))
                    elif p[0] == "B":
                        if sig:
                            sig.beep(int(p[1]) if len(p) > 1 else 2)
                        else:
                            print("#NOBUZZ")
                    elif p[0] == "L":
                        if led:
                            led.set(int(p[1]) if len(p) > 1 else 1)
                        else:
                            print("#NOLED")
                except Exception as e:
                    print("#CMDERR", e)

            ax = ay = az = gx = gy = gz = 0.0
            if mpu:
                try:
                    d = mpu.read()
                    ax, ay, az = d["accel"]
                    gx, gy, gz = d["gyro"]
                except Exception:
                    pass

            state = det.update(ax, ay, az, gx, gy, gz, time.ticks_ms())

            # --- przejscia faz ---
            if state != prev_state:
                print("#FAZA %s -> %s" % (NAMES[prev_state], NAMES[state]))
                if state == DESCENT:
                    if sig and DROP_BEEP_COUNT:
                        sig.beep(DROP_BEEP_COUNT, 60)
                    if led:
                        led.on()
                elif prev_state == DESCENT:
                    # wyladowal
                    if led:
                        led.off()
                    if sig and LAND_BEEP_COUNT:
                        sig.beep(LAND_BEEP_COUNT, 120)
                    if servos and LAND_RELAX_SERVOS:
                        servos.relax()
                        print("#SERWA luz")
                prev_state = state

            # --- sterowanie lotkami ---
            info = {"base": 0, "yaw": 0.0, "blinded": False}
            if misja and servos and servos.live:
                dx = dy = None
                if target:
                    dx, dy = target
                angles, info = mix.compute(state, dx, dy, gz)
                servos.set_all(angles)

            if hc and frame % 3 == 0:
                try:
                    dist = hc.distance_cm()
                except Exception:
                    dist = -1.0

            a = servos.angles() if servos else [90, 90, 90, 90]
            print("T %d %.3f %.3f %.3f %.1f %.1f %.1f %.1f %d %d %d %d %.1f"
                  % (time.ticks_ms(), ax, ay, az, gx, gy, gz, dist,
                     a[0], a[1], a[2], a[3], clock.fps()))
            if frame % 5 == 0:
                print("P %d %s %d %d %.1f %d"
                      % (state, NAMES[state], det.drops, info["base"],
                         info["yaw"], int(info["blinded"])))
            if cam and frame % CAM_FRAME_EVERY == 0:
                try:
                    img = cam.snapshot()
                    
                    target = None
                    if task:
                        # K210 wymaga 224x224 (co gwarantuje nam camera.py przez windowing)
                        objects = kpu.run_yolo2(task, img)
                        if objects:
                            valid_objs = [o for o in objects if o.classid() == YOLO_TARGET_CLASS]
                            if valid_objs:
                                # Wybieramy najbardziej pewny obiekt
                                best = max(valid_objs, key=lambda o: o.value())
                                # Srodek obrazu to 112, 112. Liczymy uchyb dx, dy
                                cx = best.x() + best.w() // 2
                                cy = best.y() + best.h() // 2
                                dx = cx - 112
                                dy = cy - 112
                                target = (dx, dy)
                                
                                # Auto Zoom - cel blisko srodka, mozna przyblizyc 
                                if YOLO_AUTO_ZOOM and cam.mode == "wide" and abs(dx) < 30 and abs(dy) < 30:
                                    cam.set_mode("zoom")
                                    print("#YOLO ZOOM IN (dx=%d, dy=%d)" % (dx, dy))
                        else:
                            # Zgubilismy cel z oczu, wracamy do szerokiego pola widzenia by go znalezc
                            if YOLO_AUTO_ZOOM and cam.mode == "zoom":
                                cam.set_mode("wide")
                                print("#YOLO ZOOM OUT (cel zgubiony)")

                    # Rysujemy cel na klatce przed wysłaniem na panel do podgladu
                    if target:
                        img.draw_rectangle(best.x(), best.y(), best.w(), best.h(), color=(0, 255, 0), thickness=2)
                        img.draw_cross(112 + target[0], 112 + target[1], color=(255, 0, 0), size=5)

                    print("F:" + cam.jpeg_b64(img, CAM_POOL, CAM_JPEG_QUALITY))
                except Exception as e:
                    print("#FRAMEERR", e)
            frame += 1
    except Exception as e:
        print("#FATAL", e)
        sys.print_exception(e)
