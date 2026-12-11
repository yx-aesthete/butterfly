#!/usr/bin/env python3
"""Rejestrator IMU: wgrywa firmware/lib/apps/imu_log.py i zapisuje CSV.

Nagranie referencyjne do wyznaczenia progow detektora faz:
    przenoszenie pod dronem -> swobodny spadek -> ziemia

Zapis: data/imu_<stempel>.csv  (kolumny: t_host, t_board, ax, ay, az, gx, gy, gz)
Na biezaco drukuje puls: liczba probek, Hz, |a| w g, |gyro| w deg/s oraz
WSTEPNA zgadywanke fazy — sluzy tylko do potwierdzenia, ze cos sie dzieje;
prawdziwe progi wyznaczamy pozniej z calego nagrania.

Uzycie:
    python3 tools/record_imu.py                 # 300 s albo do pliku STOP
    python3 tools/record_imu.py --seconds 120
Zatrzymanie z zewnatrz: utworz plik data/STOP
"""
import glob
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

DATA = os.path.join(ROOT, "data")
STOP = os.path.join(DATA, "STOP")


def _port():
    p = sorted(glob.glob("/dev/cu.usbserial*"))
    return p[0] if p else None


def main():
    seconds = 300
    if "--seconds" in sys.argv:
        seconds = int(sys.argv[sys.argv.index("--seconds") + 1])

    os.makedirs(DATA, exist_ok=True)
    if os.path.exists(STOP):
        os.remove(STOP)

    port = _port()
    if not port:
        print("PORT BRAK — przepnij USB plytki", flush=True)
        return 1

    from maix_link import bundle
    from maix_link.repl import Board

    code = bundle.build("imu_log")
    b = Board(port=port)
    b.hard_reset()
    b.exec_stream(code)

    stamp = time.strftime("%Y%m%d_%H%M%S")
    path = os.path.join(DATA, "imu_%s.csv" % stamp)
    f = open(path, "w")
    f.write("t_host,t_board,ax,ay,az,gx,gy,gz\n")

    print("NAGRYWAM -> %s" % path, flush=True)
    t0 = time.time()
    n = 0
    n_last = 0
    t_last = t0
    buf = b""
    a_mag = g_mag = 0.0
    try:
        while time.time() - t0 < seconds and not os.path.exists(STOP):
            chunk = b.ser.read(4096)
            if chunk:
                buf += chunk
                while b"\n" in buf:
                    line, buf = buf.split(b"\n", 1)
                    s = line.decode("utf-8", "replace").strip()
                    if not s.startswith("I "):
                        if s.startswith("#"):
                            print("  plytka: " + s, flush=True)
                        continue
                    p = s.split()
                    if len(p) != 8:
                        continue
                    try:
                        tb = int(p[1])
                        ax, ay, az = float(p[2]), float(p[3]), float(p[4])
                        gx, gy, gz = float(p[5]), float(p[6]), float(p[7])
                    except ValueError:
                        continue
                    f.write("%.4f,%d,%.4f,%.4f,%.4f,%.2f,%.2f,%.2f\n"
                            % (time.time() - t0, tb, ax, ay, az, gx, gy, gz))
                    n += 1
                    a_mag = math.sqrt(ax * ax + ay * ay + az * az)
                    g_mag = math.sqrt(gx * gx + gy * gy + gz * gz)
            now = time.time()
            if now - t_last >= 1.0:
                hz = (n - n_last) / (now - t_last)
                if a_mag < 0.35:
                    faza = "SPADEK?"
                elif g_mag < 8 and abs(a_mag - 1.0) < 0.06:
                    faza = "spokoj/ziemia"
                else:
                    faza = "ruch"
                print("  %5.1fs  %6d probek  %5.1f Hz   |a|=%.2f g  "
                      "|gyro|=%6.1f deg/s   %s"
                      % (now - t0, n, hz, a_mag, g_mag, faza), flush=True)
                t_last, n_last = now, n
    except KeyboardInterrupt:
        pass
    finally:
        f.close()
        try:
            b.ser.close()
        except Exception:
            pass
        if os.path.exists(STOP):
            os.remove(STOP)
    print("KONIEC. %d probek -> %s" % (n, path), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
