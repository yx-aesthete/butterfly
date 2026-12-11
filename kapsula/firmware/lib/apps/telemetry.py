"""Telemetria dla panelu SCADA: czyta czujniki, wysyla linie po serialu,
odbiera komendy. ODPORNA: awaria jednego czujnika nie zabija reszty,
kazdy blad laduje w logu (#...), a fatalny z pelnym tracebackiem (#FATAL).

Protokol linii (host je parsuje):
  T <t_ms> <ax> <ay> <az> <gx> <gy> <gz> <dist_cm> <s0> <s1> <s2> <s3> <fps>
  F:<jpeg_base64>        (podglad kamery, co CAM_FRAME_EVERY klatek)
  #<tekst>               (status / logi)

Komendy z hosta (\\n na koncu):  C | S <i> <deg> | B <n>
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
from drivers.camera import Camera
from drivers.hcsr04 import HCSR04
from drivers.led import Led
from drivers.mpu6050 import MPU6050
from drivers.servo import ServoBank
from drivers.signal_io import SignalIO
from util.link import CommandReader


def _try(nazwa, fn):
    """Buduje podsystem; przy bledzie loguje i zwraca None (nie wywala calosci)."""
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

    def _srv():
        b = ServoBank(SERVO_PINS, SERVO_FREQ, SERVO_MIN_DUTY,
                      SERVO_MAX_DUTY, SERVO_LIMIT)
        b.center()
        return b

    mpu = _try("mpu6050", _mpu)
    hc = _try("hcsr04", _hc)
    servos = _try("serwa", _srv)
    sig = _try("buzzer", lambda: SignalIO(SIGNAL_PIN, SIGNAL_FREQ, SIGNAL_DUTY))
    led = _try("led", lambda: Led(LED_PIN))
    cam = _try("kamera", Camera)
    print("#BUILD done")
    return mpu, hc, servos, sig, led, cam


def _handle(line, servos, sig, led):
    p = line.split()
    if not p:
        return
    if p[0] == "C" and servos:
        servos.center()
    elif p[0] == "S" and len(p) >= 3 and servos:
        servos.set(int(p[1]), int(p[2]))
    elif p[0] == "B":
        # NIE polykaj po cichu — inaczej nie odroznisz ciszy sprzetu
        # od podsystemu, ktory sie nie zbudowal
        if sig:
            sig.beep(int(p[1]) if len(p) > 1 else 2)
        else:
            print("#NOBUZZ komenda B zignorowana (SignalIO sie nie zbudowal)")
    elif p[0] == "L":
        if led:
            led.set(int(p[1]) if len(p) > 1 else 1)
        else:
            print("#NOLED komenda L zignorowana (Led sie nie zbudowal)")


def run():
    try:
        mpu, hc, servos, sig, led, cam = build()
        cmd = CommandReader()
        print("#READY mpu=%d hc=%d srv=%d sig=%d led=%d cam=%d"
              % (bool(mpu), bool(hc), bool(servos), bool(sig), bool(led),
                 bool(cam)))
        clock = time.clock()
        frame = 0
        dist = -1.0
        while True:
            clock.tick()
            for line in cmd.poll():
                try:
                    _handle(line, servos, sig, led)
                except Exception as e:
                    print("#CMDERR", e)
            if mpu:
                try:
                    d = mpu.read()
                    ax, ay, az = d["accel"]
                    gx, gy, gz = d["gyro"]
                except Exception:
                    ax = ay = az = gx = gy = gz = 0.0
            else:
                ax = ay = az = gx = gy = gz = 0.0
            if hc and frame % 3 == 0:
                try:
                    dist = hc.distance_cm()
                except Exception:
                    dist = -1.0
            a = servos.angles() if servos else [90, 90, 90, 90]
            print("T %d %.3f %.3f %.3f %.1f %.1f %.1f %.1f %d %d %d %d %.1f"
                  % (time.ticks_ms(), ax, ay, az, gx, gy, gz, dist,
                     a[0], a[1], a[2], a[3], clock.fps()))
            if cam and frame % CAM_FRAME_EVERY == 0:
                try:
                    img = cam.snapshot()
                    print("F:" + cam.jpeg_b64(img, CAM_POOL, CAM_JPEG_QUALITY))
                except Exception as e:
                    print("#FRAMEERR", e)
            frame += 1
    except Exception as e:
        print("#FATAL", e)
        sys.print_exception(e)
