"""Dioda LED na wlasnym pinie, zwykle GPIO.

Dioda — w odroznieniu od pasywnego buzzera — swieci od stalego napiecia,
wiec zadnego PWM tu nie trzeba. Osobny pin (nie wspoldzielony z buzzerem):
dioda rownolegle do przetwornika zaciska napiecie wezla na ~2 V i odbiera
buzzerowi prad, ktorego pin K210 i tak ma malo.

Kanal GPIOHS: 0/1 zajmuje HC-SR04, wiec dioda dostaje 13.
"""
from Maix import GPIO
from fpioa_manager import fm


class Led:
    _GPIOHS = GPIO.GPIOHS13

    def __init__(self, pin):
        self.pin = pin
        fm.register(pin, fm.fpioa.GPIOHS13, force=True)
        self.gpio = GPIO(self._GPIOHS, GPIO.OUT)
        self.gpio.value(0)

    def on(self):
        self.gpio.value(1)

    def off(self):
        self.gpio.value(0)

    def set(self, state):
        self.gpio.value(1 if state else 0)

    def blink(self, times=2, ms=110):
        import utime
        for _ in range(times):
            self.gpio.value(1)
            utime.sleep_ms(ms)
            self.gpio.value(0)
            utime.sleep_ms(ms)
