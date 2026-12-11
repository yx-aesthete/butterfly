#!/usr/bin/env python3
"""Okienko z podgladem kamery K210 (JPEG po serialu, base64) + log
detekcji z timestampami hosta. Zamkniecie: klawisz q w oknie.
Uzycie: python3 podglad.py [log.txt]"""
import base64
import sys
import time

import os

import cv2
import numpy as np
import serial

TRYB_PLIK = "--plik" in sys.argv
PLIK_KLATKI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "testy_ekranowe", "klatka.jpg")
PLIK_TMP = PLIK_KLATKI.replace("klatka.jpg", "klatka_tmp.jpg")

PORT = "/dev/cu.usbserial-89522CB75A"
log_plik = sys.argv[1] if len(sys.argv) > 1 else "/tmp/podglad_log.txt"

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
if "--szary" in sys.argv:
    skrypt_plytki = "podglad_szary.py"
elif "--cel" in sys.argv:
    skrypt_plytki = "podglad_celowanie.py"
else:
    skrypt_plytki = "podglad_kamera.py"
kod = open(skrypt_plytki, "rb").read()
for i in range(0, len(kod), 256):
    ser.write(kod[i:i + 256]); time.sleep(0.02)
ser.write(b"\x04")
print("skrypt wyslany, czekam na ramki...")

bufor = b""
n_ramek = 0
log = open(log_plik, "w")
log.write("# start %d\n" % int(time.time() * 1000))
try:
    while True:
        d = ser.read(8192)
        if d:
            bufor += d
        while b"\n" in bufor:
            linia, bufor = bufor.split(b"\n", 1)
            ts = int(time.time() * 1000)
            if linia.startswith(b"RAMKA:"):
                try:
                    surowe = base64.b64decode(linia[6:].strip())
                    obraz = cv2.imdecode(np.frombuffer(surowe, np.uint8),
                                         cv2.IMREAD_COLOR)
                    if obraz is not None:
                        duzy = cv2.resize(obraz, None, fx=4, fy=4,
                                          interpolation=cv2.INTER_NEAREST)
                        if TRYB_PLIK:
                            cv2.imwrite(PLIK_TMP, duzy)
                            os.replace(PLIK_TMP, PLIK_KLATKI)
                        else:
                            cv2.imshow("Kamera K210 (q = wyjscie)", duzy)
                        n_ramek += 1
                        if n_ramek % 5 == 1:
                            print("klatka %d (%.1f KB)" % (n_ramek, len(surowe) / 1024))
                except Exception as e:
                    print("zla ramka:", e)
            else:
                tekst = linia.decode("utf-8", "replace").strip()
                if tekst:
                    log.write("%d %s\n" % (ts, tekst))
                    log.flush()
        if not TRYB_PLIK and cv2.waitKey(1) & 0xFF == ord("q"):
            break
except KeyboardInterrupt:
    pass
ser.write(b"\r\x03\x03"); time.sleep(0.3); ser.write(b"\x02"); ser.close()
cv2.destroyAllWindows()
print("koniec podgladu; log:", log_plik)
