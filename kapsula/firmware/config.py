"""Konfiguracja sprzetowa kapsuly — JEDNO miejsce na piny/adresy/progi.

Zmieniasz podlaczenie? Zmieniasz tu, nigdzie indziej. Sterowniki sa
generyczne (dostaja piny z zewnatrz), wiec ten plik jest jedynym
zaleznym od konkretnej plytki.
"""

# --- serwa (lotki): Timer0, kanaly 0..3 ---
SERVO_PINS = (17, 24, 25, 33)      # S1..S4 = lotka 0deg / 90 / 180 / 270
SERVO_FREQ = 50
SERVO_MIN_DUTY = 2.5               # 0 deg  (~0.5 ms)
SERVO_MAX_DUTY = 12.5              # 180 deg (~2.5 ms)
SERVO_LIMIT = 60                   # +-stopni od srodka (ochrona lotek)

# --- MPU-6050 (I2C0) ---
I2C_SCL = 31
I2C_SDA = 30
I2C_FREQ = 400000
MPU_ADDR = 0x68                    # AD0->GND; 0x69 gdy AD0->VCC
# Zakresy: domyslne +-2 g / +-250 dps sie NASYCALY (zyroskop 7,6% czasu).
# +-1000 dps = do ~167 obr/min, wystarczy na wirowanie kapsuly w spadku.
MPU_ACC_G = 8                      # 2 | 4 | 8 | 16
MPU_GYR_DPS = 1000                 # 250 | 500 | 1000 | 2000

# --- HC-SR04 (ECHO przez dzielnik 5k/10k!) ---
HC_TRIG = 21
HC_ECHO = 22
HC_TIMEOUT_US = 30000
HC_MAX_CM = 450

# --- buzzer PASYWNY: gra WYLACZNIE od PWM, stale HIGH = cisza ---
# IO35 porzucony (uszkodzony). Buzzer siedzi sam na IO34.
SIGNAL_PIN = 34
SIGNAL_FREQ = 3000                 # rezonans typowego piezo: 2-4 kHz
SIGNAL_DUTY = 50                   # % wypelnienia przy graniu

# --- LED: osobny pin, zwykle GPIO (dioda swieci od DC) ---
LED_PIN = 23

# --- kamera / telemetria ---
CAM_FRAME_EVERY = 6                # co ktora klatke wyslac podglad JPEG
CAM_JPEG_QUALITY = 45
CAM_POOL = 4                       # mean_pool: 4 -> 80x60 (lekki na serial)
