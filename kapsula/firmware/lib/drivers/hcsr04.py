"""Sterownik HC-SR04 (ultradzwiekowy dalmierz).

Dostaje gotowe obiekty GPIO (trig=OUT, echo=IN). Pomiar wlasna petla na
ticks_us (machine.time_pulse_us nie jest w API MaixPy). Timeout -> OSError.
"""
import utime


class HCSR04:
    def __init__(self, trig, echo, timeout_us=30000):
        self.trig = trig
        self.echo = echo
        self.timeout_us = timeout_us
        self.trig.value(0)

    def _echo_us(self):
        self.trig.value(0)
        utime.sleep_us(4)
        self.trig.value(1)
        utime.sleep_us(10)
        self.trig.value(0)
        t0 = utime.ticks_us()
        while self.echo.value() == 0:
            if utime.ticks_diff(utime.ticks_us(), t0) > self.timeout_us:
                raise OSError("brak echa")
        start = utime.ticks_us()
        while self.echo.value() == 1:
            if utime.ticks_diff(utime.ticks_us(), start) > self.timeout_us:
                raise OSError("echo zawieszone")
        return utime.ticks_diff(utime.ticks_us(), start)

    def distance_cm(self):
        return self._echo_us() / 58.0
