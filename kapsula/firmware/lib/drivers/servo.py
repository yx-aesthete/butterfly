"""Serwo (kat -> wypelnienie PWM) + bank 4 serw dla lotek.

MaixPy: kazdy PWM jest przypiety do kanalu Timera. Serwa siedza na
Timer0 kanaly 0..3 — nie kolidowac z Timer1 (buzzer).
"""
from machine import PWM, Timer

_CHANNELS = (Timer.CHANNEL0, Timer.CHANNEL1, Timer.CHANNEL2, Timer.CHANNEL3)


class Servo:
    def __init__(self, pin, channel, freq=50, min_duty=2.5, max_duty=12.5):
        self.min_duty = min_duty
        self.span = max_duty - min_duty
        tim = Timer(Timer.TIMER0, channel, mode=Timer.MODE_PWM)
        self.pwm = PWM(tim, freq=freq, duty=(min_duty + max_duty) / 2, pin=pin)
        self._angle = 90
        self._live = True

    def angle(self, deg):
        deg = 0 if deg < 0 else 180 if deg > 180 else deg
        self._angle = deg
        self._live = True
        self.pwm.duty(self.min_duty + self.span * deg / 180.0)

    def relax(self):
        """Luz: duty=0 -> brak impulsu -> serwo przestaje trzymac moment.

        Po ladowaniu lotka moze opierac sie o grunt; serwo probowaloby
        wtedy utrzymac pozycje, grzalo sie i zjadalo bateria.
        """
        self.pwm.duty(0)
        self._live = False

    @property
    def live(self):
        return self._live

    @property
    def current(self):
        return self._angle


class ServoBank:
    """Cztery lotki. limit = maks. wychylenie +-stopni od srodka (90)."""

    def __init__(self, pins, freq=50, min_duty=2.5, max_duty=12.5, limit=60):
        self.limit = limit
        self.servos = [Servo(p, c, freq, min_duty, max_duty)
                       for p, c in zip(pins, _CHANNELS)]

    def center(self):
        for s in self.servos:
            s.angle(90)

    def set(self, i, deg):
        lo, hi = 90 - self.limit, 90 + self.limit
        deg = lo if deg < lo else hi if deg > hi else deg
        self.servos[i].angle(deg)

    def set_all(self, degs):
        for i, d in enumerate(degs):
            self.set(i, d)

    def relax(self):
        for s in self.servos:
            s.relax()

    def angles(self):
        return [s.current for s in self.servos]

    @property
    def live(self):
        return any(s.live for s in self.servos)
