#!/usr/bin/env python3
"""Wysyla skrypt MaixPy na Maix Bit przez raw REPL i streamuje wyjscie.
Uzycie: python3 uruchom.py <skrypt.py> [czas_s] [--zostaw]
--zostaw: po uplywie czasu NIE przerywa skryptu (tylko dziala dopoki
zyje ten proces — zamkniecie portu moze zresetowac plytke przez DTR)."""
import sys
import time

import serial

PORT = "/dev/cu.usbserial-89522CB75A"

plik = sys.argv[1]
czas = float(sys.argv[2]) if len(sys.argv) > 2 else 30.0
zostaw = "--zostaw" in sys.argv

ser = serial.Serial(PORT, 115200, timeout=0.2)
# przerwij cokolwiek dziala i wejdz w raw REPL
# TWARDY RESET pulsem DTR (CH552 steruje RST) — jedyny pewny sposob:
# soft-reset bywa ignorowany gdy skrypt zalewa UART, a KPU nie zwalnia RAM
ser.dtr = False; ser.rts = False
ser.dtr = True; time.sleep(0.12); ser.dtr = False
t0 = time.time(); buf = b""
while time.time() - t0 < 5.0:
    d = ser.read(2048)
    if d:
        buf += d
        if b"MaixPy" in buf or b"MicroPython" in buf:
            break
time.sleep(0.6)
ser.write(b"\r\x03\x03"); time.sleep(0.4)   # przerwij boot.py
ser.reset_input_buffer()
ser.write(b"\r\x01"); time.sleep(0.4)
ser.read(ser.in_waiting or 1)

kod = open(plik, "rb").read()
for i in range(0, len(kod), 256):
    ser.write(kod[i:i + 256])
    time.sleep(0.02)
ser.write(b"\x04")   # wykonaj
print(f"--- wyslano {plik} ({len(kod)} B), sluchan przez {czas:.0f} s ---",
      flush=True)

t0 = time.time()
try:
    while time.time() - t0 < czas:
        d = ser.read(4096)
        if d:
            sys.stdout.write(d.decode("utf-8", "replace"))
            sys.stdout.flush()
except KeyboardInterrupt:
    pass
if not zostaw:
    ser.write(b"\r\x03\x03")
    time.sleep(0.3)
    ser.write(b"\x02")   # wyjscie z raw REPL
    ser.close()
    print("\n--- koniec (skrypt przerwany, port zwolniony) ---")
else:
    # trzymaj port otwarty do konca zycia procesu
    print("\n--- tryb --zostaw: trzymam port, skrypt dziala dalej ---",
          flush=True)
    try:
        while True:
            d = ser.read(4096)
            if d:
                sys.stdout.write(d.decode("utf-8", "replace"))
                sys.stdout.flush()
    except KeyboardInterrupt:
        ser.close()
