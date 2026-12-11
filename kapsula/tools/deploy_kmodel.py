#!/usr/bin/env python3
"""Przesyla plik (kmodel) na karte SD w plytce przez zwykly REPL.

K210 laduje tylko .kmodel; karta SD jest w plytce, wiec model idzie przez
port. Metoda ODPORNA: kazdy kawalek to jedna linia REPL
`_f.write(a2b_base64('...'));print('#A<i>')`, a host CZEKA na potwierdzenie
'#A<i>' przed wyslaniem nastepnego — brak desynchronizacji. Na koncu
weryfikacja rozmiaru pliku na karcie == rozmiar zrodla.

Uzycie:
  python3 tools/deploy_kmodel.py <plik.kmodel> [/sd/model.kmodel]
"""
import base64
import glob
import os
import sys
import time

import serial

CHUNK = 768                       # bajtow surowych -> ~1024 znaki base64/linia
BAUD = 115200


def _port():
    p = sorted(glob.glob("/dev/cu.usbserial*"))
    return p[0] if p else None


def _reset_repl(s):
    s.dtr = False
    s.rts = False
    s.dtr = True
    time.sleep(0.12)
    s.dtr = False
    time.sleep(2.8)
    for _ in range(6):            # ubij ewentualny autostart main.py
        s.write(b"\r\x03")
        time.sleep(0.2)
    s.reset_input_buffer()
    time.sleep(0.3)


def _cmd(s, line, wait_token, timeout=6):
    s.write((line + "\r").encode())
    t0 = time.time()
    buf = b""
    while time.time() - t0 < timeout:
        d = s.read(1024)
        if d:
            buf += d
            if wait_token.encode() in buf:
                return True
    return False


def main():
    if len(sys.argv) < 2:
        print("uzycie: deploy_kmodel.py <plik.kmodel> [/sd/model.kmodel]")
        return 2
    src = os.path.abspath(sys.argv[1])
    dst = sys.argv[2] if len(sys.argv) > 2 else "/sd/model.kmodel"
    data = open(src, "rb").read()
    total = len(data)
    print("zrodlo: %s (%.2f MB)  ->  %s" % (src, total / 1e6, dst))

    port = _port()
    if not port:
        print("PORT BRAK — przepnij USB")
        return 1
    s = serial.Serial(port, BAUD, timeout=0.3)
    _reset_repl(s)

    if not _cmd(s, "import os, ubinascii", ">", timeout=5):
        print("REPL nie odpowiada (import)")
        s.close()
        return 1
    if not _cmd(s, "_f=open('%s','wb')" % dst, ">", timeout=6):
        print("nie moge otworzyc pliku na plytce — czy /sd jest zamontowane?")
        s.close()
        return 1

    n = total // CHUNK + (1 if total % CHUNK else 0)
    t0 = time.time()
    for i in range(n):
        chunk = data[i * CHUNK:(i + 1) * CHUNK]
        b64 = base64.b64encode(chunk).decode()
        line = "_f.write(ubinascii.a2b_base64('%s'));print('#A%d')" % (b64, i)
        ok = False
        for _try in range(3):
            if _cmd(s, line, "#A%d" % i, timeout=6):
                ok = True
                break
            time.sleep(0.2)
            s.reset_input_buffer()
        if not ok:
            print("\nBLAD: kawalek %d/%d bez potwierdzenia — przerywam" % (i, n))
            s.close()
            return 1
        if i % 25 == 0 or i == n - 1:
            done = min((i + 1) * CHUNK, total)
            spd = done / max(0.1, time.time() - t0) / 1024
            print("  %d/%d B (%.0f%%)  %.1f kB/s" %
                  (done, total, 100 * done / total, spd), flush=True)

    _cmd(s, "_f.close()", ">", timeout=5)
    s.write(("print('SIZE', os.stat('%s')[6])\r" % dst).encode())
    time.sleep(0.6)
    buf = s.read(4096).decode("utf-8", "replace")
    s.close()

    got = None
    if "SIZE" in buf:
        for tok in buf.split("SIZE", 1)[1].split():
            if tok.isdigit():
                got = int(tok)
                break
    ok = (got == total)
    print("rozmiar na karcie: %s (host=%d)  czas=%.0fs" %
          (got, total, time.time() - t0))
    print("WYNIK:", "OK — model na %s" % dst if ok else "NIEZGODNY")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
