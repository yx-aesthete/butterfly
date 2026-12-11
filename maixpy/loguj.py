#!/usr/bin/env python3
"""Wysyla skrypt na plytke i loguje kazda linie Z TIMESTAMPEM HOSTA
(epoch ms) — do korelacji z logiem bodzcow z przegladarki (Date.now()).
Uzycie: python3 loguj.py <skrypt.py> <log.txt> [czas_s]"""
import sys
import time

import serial

PORT = "/dev/cu.usbserial-89522CB75A"
plik, log_plik = sys.argv[1], sys.argv[2]
czas = float(sys.argv[3]) if len(sys.argv) > 3 else 600.0

ser = serial.Serial(PORT, 115200, timeout=0.2)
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
    ser.write(kod[i:i + 256]); time.sleep(0.02)
ser.write(b"\x04")

bufor = b""
t0 = time.time()
with open(log_plik, "w") as f:
    f.write("# start %d\n" % int(time.time() * 1000))
    try:
        while time.time() - t0 < czas:
            d = ser.read(4096)
            if not d:
                continue
            bufor += d
            while b"\n" in bufor:
                linia, bufor = bufor.split(b"\n", 1)
                f.write("%d %s\n" % (int(time.time() * 1000),
                                     linia.decode("utf-8", "replace").strip()))
            f.flush()
    except KeyboardInterrupt:
        pass
ser.write(b"\r\x03\x03"); time.sleep(0.3); ser.write(b"\x02"); ser.close()
print("koniec logowania ->", log_plik)
