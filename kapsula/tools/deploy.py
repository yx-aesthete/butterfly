#!/usr/bin/env python3
"""Wgranie modularnej biblioteki na karte SD kapsuly (FAT32 + MBR).

Najpewniejsza droga wg wnioskow spolecznosci K210: skopiowac drzewo na
karte przez czytnik (zero problemow z serialem, obsluguje podkatalogi).

Uzycie:
  python3 tools/deploy.py /Volumes/NAZWA_KARTY
  python3 tools/deploy.py --list          # pokaz zamontowane wolumeny

Uklada na karcie:
  /boot.py  /main.py  /config.py  /lib/{drivers,util,apps}/...
boot.py dodaje /sd i /sd/lib do sys.path, wiec importy dzialaja.
"""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FW = os.path.join(HERE, "..", "firmware")


def list_volumes():
    vols = [os.path.join("/Volumes", v) for v in os.listdir("/Volumes")]
    for v in vols:
        print(" ", v)


def deploy(dest):
    if not os.path.isdir(dest):
        sys.exit("BLAD: nie ma katalogu " + dest)
    for name in ("boot.py", "main.py", "config.py"):
        shutil.copy(os.path.join(FW, name), os.path.join(dest, name))
        print("  ->", name)
    libdst = os.path.join(dest, "lib")
    if os.path.isdir(libdst):
        shutil.rmtree(libdst)
    shutil.copytree(os.path.join(FW, "lib"), libdst,
                    ignore=shutil.ignore_patterns("__pycache__"))
    print("  -> lib/ (drivers, util, apps)")
    print("GOTOWE. Wysun karte, wloz do plytki, zresetuj — boot.py "
          "uruchomi telemetrie.")


if __name__ == "__main__":
    if "--list" in sys.argv or len(sys.argv) < 2:
        print("Zamontowane wolumeny (podaj sciezke do karty):")
        list_volumes()
    else:
        deploy(sys.argv[1])
