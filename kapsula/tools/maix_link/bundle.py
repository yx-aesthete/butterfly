"""Bundler: skleja modularne zrodla firmware w JEDEN blob do uruchomienia
przez raw-REPL (testy na zywo bez wgrywania na SD).

Zrodla pozostaja modularne (config + drivers + util + apps). Bundler tylko
usuwa lokalne importy (from config/drivers/util/apps ...), bo po sklejeniu
wszystko jest w jednej przestrzeni nazw. Kolejnosc: config -> drivers ->
util -> app -> wywolanie run().
"""
import pathlib
import re

FW = pathlib.Path(__file__).resolve().parents[2] / "firmware"
_LOCAL = re.compile(r"^\s*(from|import)\s+(config|mission|drivers|util|apps)\b")
_CONFIGS = ("config", "mission")
_DRIVERS = ("mpu6050", "hcsr04", "servo", "signal_io", "led", "camera")
_UTIL = ("link", "flight_phase", "fins")


def _strip_local(src):
    """Usuwa lokalne importy — TAKZE wieloliniowe `from x import (a, b, ...)`
    (inaczej osierocone, wciete linie kontynuacji lamia skladnie)."""
    out = []
    skip = False
    for ln in src.splitlines():
        if skip:
            if ")" in ln:
                skip = False
            continue
        if _LOCAL.match(ln):
            if "(" in ln and ")" not in ln:
                skip = True          # pomijaj do zamykajacego nawiasu
            continue
        out.append(ln)
    return "\n".join(out)


def build(app="telemetry", call="run()"):
    parts = [_strip_local((FW / (n + ".py")).read_text()) for n in _CONFIGS]
    for name in _DRIVERS:
        parts.append(_strip_local((FW / "lib/drivers" / (name + ".py")).read_text()))
    for name in _UTIL:
        parts.append(_strip_local((FW / "lib/util" / (name + ".py")).read_text()))
    parts.append(_strip_local((FW / "lib/apps" / (app + ".py")).read_text()))
    if call:
        parts.append(call)
    return "\n\n".join(parts)


if __name__ == "__main__":
    import sys
    print(build(sys.argv[1] if len(sys.argv) > 1 else "telemetry"))
