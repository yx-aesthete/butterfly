"""Klient raw-REPL K210: twardy reset (puls DTR), wgranie kodu, strumien.

Twardy reset jest pewniejszy niz Ctrl-D (soft), gdy poprzednia petla
zalewa UART albo KPU nie zwolnil RAM.
"""
import time

import serial

PORT = "/dev/cu.usbserial-89522CB75A"
BAUD = 115200


class Board:
    def __init__(self, port=PORT, baud=BAUD):
        self.ser = serial.Serial(port, baud, timeout=0.1)

    def hard_reset(self, wait=5.0):
        s = self.ser
        try:
            s.dtr = False
            s.rts = False
            s.dtr = True
            time.sleep(0.12)
            s.dtr = False
        except Exception:
            pass
        t0 = time.time()
        buf = b""
        while time.time() - t0 < wait:
            try:
                d = s.read(2048)          # USB moze mrugnac przy resecie
            except Exception:
                time.sleep(0.2)
                continue
            if d:
                buf += d
                if b"MaixPy" in buf or b"MicroPython" in buf:
                    break
        time.sleep(0.5)
        try:
            s.write(b"\r\x03\x03")
            time.sleep(0.3)
            s.reset_input_buffer()
        except Exception:
            pass

    def soft_reset(self):
        """Przerwanie petli bez DTR (nie re-enumeruje USB)."""
        s = self.ser
        for _ in range(3):
            s.write(b"\r\x03")
            time.sleep(0.2)
        s.reset_input_buffer()

    def exec_stream(self, code):
        """Wysyla kod przez raw-REPL i zostawia go dzialajacego (petla)."""
        s = self.ser
        s.write(b"\r\x01")
        time.sleep(0.3)
        s.read(s.in_waiting or 1)
        b = code.encode("utf-8")
        for i in range(0, len(b), 256):
            s.write(b[i:i + 256])
            time.sleep(0.02)
        s.write(b"\x04")

    def send_command(self, text):
        """Linia komendy do dzialajacego programu (czytana przez repl_uart)."""
        self.ser.write((text.strip() + "\n").encode("ascii"))

    def readline(self):
        return self.ser.readline()

    def close(self):
        try:
            self.ser.write(b"\r\x03\x03")
            time.sleep(0.2)
            self.ser.write(b"\x02")
        finally:
            self.ser.close()
