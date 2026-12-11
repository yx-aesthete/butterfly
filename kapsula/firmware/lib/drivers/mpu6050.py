"""Sterownik MPU-6050 (akcelerometr + zyroskop) na magistrali I2C.

Wzorzec (Adafruit / micropython-lib): klasa dostaje GOTOWY obiekt I2C,
sama go nie tworzy — dzieki temu jedna szyna obsluguje wiele czujnikow.
"""
import ustruct

_PWR_MGMT_1 = 0x6B
_ACCEL_XOUT = 0x3B
_WHO_AM_I = 0x75
_GYRO_CONFIG = 0x1B
_ACCEL_CONFIG = 0x1C

# Zakresy sa KONFIGUROWALNE, bo domyslne +-2 g / +-250 dps NIE WYSTARCZAJA:
# w nagraniu referencyjnym zyroskop nasycal sie przez 7,6% czasu (zmierzone
# |gyro|max = 433,2 dps = dokladnie sqrt(3)*250, czyli sufit na trzech osiach).
# Przy +-250 dps nie da sie zmierzyc wirowania szybszego niz ~42 obr/min,
# a to wlasnie ono oslepia kamere.
ACC_RANGES = {2: (0x00, 16384.0), 4: (0x08, 8192.0),
              8: (0x10, 4096.0), 16: (0x18, 2048.0)}
GYR_RANGES = {250: (0x00, 131.0), 500: (0x08, 65.5),
              1000: (0x10, 32.8), 2000: (0x18, 16.4)}


class MPU6050:
    def __init__(self, i2c, addr=0x68, acc_g=8, gyr_dps=1000):
        self.i2c = i2c
        self.addr = addr
        self.i2c.writeto_mem(addr, _PWR_MGMT_1, b"\x00")   # wybudz z uspienia
        acc_bits, self._acc_lsb = ACC_RANGES[acc_g]
        gyr_bits, self._gyr_lsb = GYR_RANGES[gyr_dps]
        self.i2c.writeto_mem(addr, _ACCEL_CONFIG, bytes([acc_bits]))
        self.i2c.writeto_mem(addr, _GYRO_CONFIG, bytes([gyr_bits]))
        self.acc_g = acc_g
        self.gyr_dps = gyr_dps

    @property
    def who_am_i(self):
        return self.i2c.readfrom_mem(self.addr, _WHO_AM_I, 1)[0]

    def read(self):
        """Zwraca dict: accel (g) i gyro (deg/s), po 3 osie."""
        raw = self.i2c.readfrom_mem(self.addr, _ACCEL_XOUT, 14)
        ax, ay, az, _temp, gx, gy, gz = ustruct.unpack(">hhhhhhh", raw)
        a, g = self._acc_lsb, self._gyr_lsb
        return {
            "accel": (ax / a, ay / a, az / a),
            "gyro": (gx / g, gy / g, gz / g),
        }
