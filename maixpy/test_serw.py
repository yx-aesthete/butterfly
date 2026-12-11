# TEST 4 SERW (IO17/IO24/IO25/IO33): reset do srodka + choreografia.
# Bez kamery. Ruchy plynne, +/-30 st. — bezpieczne dla lotek.
import math
import time

from machine import Timer, PWM

PINY = (17, 24, 25, 33)
CHANNELS = (Timer.CHANNEL0, Timer.CHANNEL1, Timer.CHANNEL2, Timer.CHANNEL3)
serwa = []
for ch, pin in zip(CHANNELS, PINY):
    t = Timer(Timer.TIMER0, ch, mode=Timer.MODE_PWM)
    serwa.append(PWM(t, freq=50, duty=7.5, pin=pin))


def kat(i, a):
    """a: -90..90 wzgledem srodka."""
    serwa[i].duty((a + 90.0) / 180.0 * 10.0 + 2.5)


def wszystkie(a):
    for i in range(4):
        kat(i, a)


def plynnie(cel, start, krokow=20, pauza_ms=25):
    for k in range(krokow + 1):
        a = start + (cel - start) * k / krokow
        wszystkie(a)
        time.sleep_ms(pauza_ms)


print("=== TEST SERW ===")
print("1) RESET: wszystkie na srodek (0 st.)")
wszystkie(0)
time.sleep(2)

print("2) Pojedynczo: S1..S4, -30 -> +30 -> 0")
for i in range(4):
    print("   SERWO S%d (IO%d)" % (i + 1, PINY[i]))
    for k in range(21):
        kat(i, -30 + 60 * k / 20)
        time.sleep_ms(30)
    for k in range(21):
        kat(i, 30 - 30 * k / 20)
        time.sleep_ms(20)
    time.sleep_ms(300)

print("3) Synchronicznie: wszystkie razem x2")
for _ in range(2):
    plynnie(-30, 0)
    plynnie(30, -30, krokow=30)
    plynnie(0, 30)
    time.sleep_ms(200)

print("4) FALA (przesuniecie fazowe co 90 st.)")
t0 = time.ticks_ms()
while time.ticks_diff(time.ticks_ms(), t0) < 6000:
    t = time.ticks_diff(time.ticks_ms(), t0) / 1000.0
    for i in range(4):
        kat(i, 30.0 * math.sin(2 * math.pi * t / 1.2 - i * math.pi / 2))
    time.sleep_ms(20)

print("5) Krzyzowo (jak sterowanie): pary naprzeciwlegle")
for _ in range(3):
    kat(0, 25); kat(2, -25); kat(1, 0); kat(3, 0)
    time.sleep_ms(500)
    kat(0, -25); kat(2, 25)
    time.sleep_ms(500)
    kat(0, 0); kat(2, 0); kat(1, 25); kat(3, -25)
    time.sleep_ms(500)
    kat(1, -25); kat(3, 25)
    time.sleep_ms(500)
wszystkie(0)

print("=== KONIEC: wszystkie serwa z powrotem na srodku ===")
