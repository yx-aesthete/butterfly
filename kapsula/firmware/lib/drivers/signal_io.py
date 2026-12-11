"""Buzzer PASYWNY na PWM.

Buzzer pasywny to przetwornik BEZ oscylatora — membrana rusza sie tylko
wtedy, gdy napiecie SIE ZMIENIA. Stale HIGH daje jedno wychylenie (cichy
trzask) i cisze, choćby trzymac je godzine. Dlatego wersja na golym GPIO
milczala. Gra sie tym wylacznie przebiegiem zmiennym: PWM ~2-4 kHz.

Timer: serwa zajmuja Timer0 kanaly 0..3 (drivers/servo.py), buzzer siedzi
na Timer1 kanale 0 — bez kolizji.

GWARANCJA CISZY: duty=0 juz w konstruktorze, off() zeruje duty i (jesli
build MaixPy to wspiera) wylacza kanal.
"""
import utime
from machine import PWM, Timer
from fpioa_manager import fm


class SignalIO:
    def __init__(self, pin, freq=3000, duty=50,
                 timer=Timer.TIMER1, channel=Timer.CHANNEL0):
        self.pin = pin
        self.freq = freq
        self.duty_on = duty
        # pad mogl zostac zarejestrowany jako GPIOHS przez poprzedni sterownik
        # (mapowanie FPIOA przezywa soft-reset) — zwolnij, inaczej PWM rzuci
        try:
            fm.unregister(pin)
        except Exception:
            pass
        # Timer trzymamy na self: lokalna referencja padlaby ofiara GC
        self._tim = Timer(timer, channel, mode=Timer.MODE_PWM)
        self.pwm = PWM(self._tim, freq=freq, duty=0, pin=pin)
        self.off()

    def _enable(self, on):
        """enable()/disable() nie istnieja w kazdym buildzie MaixPy."""
        try:
            self.pwm.enable() if on else self.pwm.disable()
        except Exception:
            pass

    def on(self):
        self._enable(True)
        self.pwm.duty(self.duty_on)

    def off(self):
        self.pwm.duty(0)
        self._enable(False)

    def tone(self, hz, ms):
        """Pojedynczy ton o zadanej wysokosci."""
        try:
            self.pwm.freq(hz)
        except Exception:
            pass
        self.on()
        utime.sleep_ms(ms)
        self.off()

    def beep(self, times=2, ms=110):
        for _ in range(times):
            self.on()
            utime.sleep_ms(ms)
            self.off()
            utime.sleep_ms(ms)
        self.off()

    def deinit(self):
        self.off()
        try:
            self.pwm.deinit()
            self._tim.deinit()
        except Exception:
            pass
