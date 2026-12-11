"""Szybki rejestrator IMU — dane do rozpoznawania faz lotu.

Bez kamery, bez ruszania serwami: caly budzet czasu i pasma idzie w jak
najgestsze probkowanie MPU-6050. To sluzy do NAGRANIA referencyjnego
przebiegu (przenoszenie pod dronem -> zrzut -> ziemia), z ktorego dopiero
wyznaczamy progi detektora faz.

Linia:  I <t_ms> <ax> <ay> <az> <gx> <gy> <gz>
        accel w g, gyro w deg/s
"""
import sys
import time

from machine import I2C

from config import (I2C_FREQ, I2C_SCL, I2C_SDA, MPU_ACC_G,
                    MPU_ADDR, MPU_GYR_DPS)
from drivers.mpu6050 import MPU6050


def run():
    try:
        i2c = I2C(I2C.I2C0, freq=I2C_FREQ, scl=I2C_SCL, sda=I2C_SDA)
        mpu = MPU6050(i2c, MPU_ADDR, MPU_ACC_G, MPU_GYR_DPS)
        who = mpu.who_am_i
        print("#IMULOG start who=0x%02x acc=+-%dg gyr=+-%ddps"
              % (who, MPU_ACC_G, MPU_GYR_DPS))
        n = 0
        t_stat = time.ticks_ms()
        while True:
            d = mpu.read()
            ax, ay, az = d["accel"]
            gx, gy, gz = d["gyro"]
            print("I %d %.3f %.3f %.3f %.1f %.1f %.1f"
                  % (time.ticks_ms(), ax, ay, az, gx, gy, gz))
            n += 1
            if n % 200 == 0:                     # co ~2 s krotki puls zycia
                now = time.ticks_ms()
                print("#HZ %.0f" % (200000.0 / max(1, now - t_stat)))
                t_stat = now
    except Exception as e:
        print("#FATAL", e)
        sys.print_exception(e)
