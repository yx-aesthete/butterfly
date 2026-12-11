# Diagnostyka calego ukladu po podlaczeniu wszystkich czujnikow.
# Kazdy podsystem w osobnym try/except -> czesciowa awaria nie blokuje reszty.
import gc
import time


def us_delay(us):
    t = time.ticks_us()
    while time.ticks_diff(time.ticks_us(), t) < us:
        pass


print("=== DIAGNOSTYKA KAPSULY ===")
print("[env] free RAM:", gc.mem_free(), "B")
try:
    import uselect          # noqa: F401
    print("[env] uselect: DOSTEPNY (mozliwe sterowanie 2-kierunkowe)")
except Exception as e:
    print("[env] uselect: BRAK (", e, ")")

# --- MPU-6050 (I2C: SDA=IO30, SCL=IO31) ---
try:
    from machine import I2C
    i2c = I2C(I2C.I2C0, freq=400000, scl=31, sda=30)
    devs = i2c.scan()
    print("[i2c] urzadzenia:", [hex(d) for d in devs])
    addr = 0x68 if 0x68 in devs else (0x69 if 0x69 in devs else None)
    if addr is None:
        print("[MPU] FAIL: brak 0x68/0x69 — sprawdz SDA=IO30, SCL=IO31, "
              "VCC=3.3V, GND")
    else:
        who = i2c.readfrom_mem(addr, 0x75, 1)[0]
        i2c.writeto_mem(addr, 0x6B, bytes([0]))     # wybudz z uspienia
        time.sleep_ms(50)

        def rd16(reg):
            d = i2c.readfrom_mem(addr, reg, 2)
            v = (d[0] << 8) | d[1]
            return v - 65536 if v > 32767 else v

        ax, ay, az = rd16(0x3B) / 16384, rd16(0x3D) / 16384, rd16(0x3F) / 16384
        gx, gy, gz = rd16(0x43) / 131, rd16(0x45) / 131, rd16(0x47) / 131
        g = (ax * ax + ay * ay + az * az) ** 0.5
        print("[MPU] OK  addr", hex(addr), " WHO_AM_I", hex(who))
        print("[MPU] accel[g] %.2f %.2f %.2f  |g|=%.2f (w spoczynku ~1.00)"
              % (ax, ay, az, g))
        print("[MPU] gyro[dps] %.1f %.1f %.1f  (w spoczynku ~0)"
              % (gx, gy, gz))
except Exception as e:
    print("[MPU] FAIL wyjatek:", e)

# --- HC-SR04 (TRIG=IO21, ECHO=IO22 przez dzielnik) ---
try:
    from Maix import GPIO
    from fpioa_manager import fm
    fm.register(21, fm.fpioa.GPIOHS0, force=True)
    fm.register(22, fm.fpioa.GPIOHS1, force=True)
    trig = GPIO(GPIO.GPIOHS0, GPIO.OUT)
    echo = GPIO(GPIO.GPIOHS1, GPIO.IN)

    def measure():
        trig.value(0)
        us_delay(3)
        trig.value(1)
        us_delay(10)
        trig.value(0)
        t0 = time.ticks_us()
        while echo.value() == 0:
            if time.ticks_diff(time.ticks_us(), t0) > 30000:
                return None
        s = time.ticks_us()
        while echo.value() == 1:
            if time.ticks_diff(time.ticks_us(), s) > 30000:
                return None
        return time.ticks_diff(time.ticks_us(), s) / 58.0

    vals = []
    for _ in range(6):
        d = measure()
        if d is not None and 1.0 < d < 450.0:
            vals.append(d)
        time.sleep_ms(60)
    if vals:
        print("[HC-SR04] OK: %d/6 pomiarow, srednio %.1f cm"
              % (len(vals), sum(vals) / len(vals)))
    else:
        print("[HC-SR04] FAIL: brak echa — sprawdz TRIG=IO21, "
              "ECHO=IO22 (dzielnik 5k/10k), VCC=5V")
except Exception as e:
    print("[HC-SR04] FAIL wyjatek:", e)

# --- SERWA (IO17/24/25/33) na SRODEK ---
try:
    from machine import Timer, PWM
    kan = (Timer.CHANNEL0, Timer.CHANNEL1, Timer.CHANNEL2, Timer.CHANNEL3)
    for ch, pin in zip(kan, (17, 24, 25, 33)):
        PWM(Timer(Timer.TIMER0, ch, mode=Timer.MODE_PWM),
            freq=50, duty=7.5, pin=pin)
    print("[SERWA] OK: IO17/24/25/33 PWM 50Hz -> srodek (7.5%)")
except Exception as e:
    print("[SERWA] FAIL:", e)

# --- LED + BUZZER (IO35) ---
try:
    from machine import Timer, PWM
    buz = PWM(Timer(Timer.TIMER1, Timer.CHANNEL0, mode=Timer.MODE_PWM),
              freq=3000, duty=0, pin=35)
    for _ in range(3):
        buz.duty(50)
        time.sleep_ms(150)
        buz.duty(0)
        time.sleep_ms(150)
    print("[LED/BUZZER] IO35: 3x pisk/mrug (patrz i sluchaj — dziala?)")
except Exception as e:
    print("[LED/BUZZER] FAIL:", e)

# --- KAMERA ---
try:
    import sensor
    sensor.reset(dual_buff=False)
    sensor.set_pixformat(sensor.RGB565)
    sensor.set_framesize(sensor.QVGA)
    sensor.skip_frames(30)
    img = sensor.snapshot()
    st = img.get_statistics()
    print("[KAMERA] OK: ID 0x%04X, jasnosc %d/255, %dx%d"
          % (sensor.get_id(), st.mean(), img.width(), img.height()))
except Exception as e:
    print("[KAMERA] FAIL:", e)

print("=== KONIEC DIAGNOSTYKI ===")
