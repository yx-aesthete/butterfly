"""Nieblokujace czytanie komend z portu REPL (K210 nie ma uselect).

Trik spolecznosci MaixPy: machine.UART.repl_uart() zwraca obiekt UART
konsoli, z ktorego mozna czytac .any()/.read() bez blokowania petli.
"""
try:
    from machine import UART
    _REPL = UART.repl_uart()
except Exception:
    _REPL = None


class CommandReader:
    """Buforuje bajty z portu i wydaje kompletne linie-komendy."""

    def __init__(self):
        self._buf = b""

    def poll(self):
        out = []
        if _REPL is None:
            return out
        try:
            n = _REPL.any()
        except Exception:
            return out
        if n:
            chunk = _REPL.read(n)
            if chunk:
                self._buf += chunk
        while b"\n" in self._buf:
            line, self._buf = self._buf.split(b"\n", 1)
            s = line.strip()
            if s:
                out.append(s.decode("ascii", "ignore"))
        return out
