#!/usr/bin/env python3
"""Mostek kapsula <-> przegladarka.

- watek szeregowy: (re)laczy sie z plytka, wgrywa telemetrie (bundle),
  parsuje linie T/F/# do wspoldzielonego stanu; wysyla komendy z kolejki.
- serwer HTTP (stdlib): panel + strumien SSE + ostatnia klatka + komendy.
- tryb --demo: syntetyczna telemetria bez plytki (do dopracowania panelu).

Uzycie:
  python3 tools/bridge.py            # z plytka
  python3 tools/bridge.py --demo     # bez plytki (podglad panelu)
  python3 tools/bridge.py --port /dev/cu.xxx --http 8722
"""
import base64
import json
import math
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from queue import Empty, Queue

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

STATE = {
    "online": False, "t": 0, "acc": [0, 0, 0], "gyr": [0, 0, 0],
    "dist": -1.0, "servos": [90, 90, 90, 90], "fps": 0.0,
    "sensors": {"mpu": False, "cam": False, "hc": False}, "log": [],
    # sterowanie polaczeniem (przycisk "Polacz" w panelu):
    "conn": "idle",            # idle | connecting | live | error
    "port": None, "ports": [],
}
FRAME = {"jpeg": b""}
LOCK = threading.Lock()
CMDQ = Queue()
CONN = {"want": False, "port": None}   # zyczenie z panelu


def log(msg):
    with LOCK:
        STATE["log"].append("%s  %s" % (time.strftime("%H:%M:%S"), msg))
        STATE["log"] = STATE["log"][-60:]


def list_ports():
    import glob
    return sorted(glob.glob("/dev/cu.usbserial*") + glob.glob("/dev/tty.usbserial*")
                  + glob.glob("/dev/cu.usbmodem*"))


def _set_conn(status, port=None):
    with LOCK:
        STATE["conn"] = status
        STATE["online"] = (status == "live")
        if port is not None:
            STATE["port"] = port


# ----------------------------- WATEK PLYTKI -----------------------------
def serial_worker(default_port):
    """Czeka na zyczenie polaczenia (CONN['want']) i utrzymuje link.
    Nie laczy sam z siebie — dopiero po przycisku 'Polacz' w panelu."""
    from maix_link import bundle
    from maix_link.repl import Board
    while True:
        # odswiez liste portow gdy bezczynny
        with LOCK:
            STATE["ports"] = list_ports()
        if not CONN["want"]:
            _set_conn("idle")
            time.sleep(0.5)
            continue
        port = CONN["port"] or default_port or (list_ports()[:1] or [None])[0]
        if not port:
            _set_conn("error")
            log("brak portu — podlacz plytke i odswiez")
            CONN["want"] = False
            continue
        try:
            _set_conn("connecting", port)
            log("lacze z plytka %s ..." % port)
            # buduj bundle PRZY KAZDYM polaczeniu — inaczej "Polacz" wgrywa
            # snapshot firmware z momentu startu procesu (edycje bez efektu)
            code = bundle.build(CONN.get("app") or "telemetry")
            b = Board(port=port)
            b.hard_reset()
            b.exec_stream(code)
            _set_conn("live", port)
            log("telemetria wgrana, czytam...")
            _read_loop(b)          # trwa dopoki link zyje i CONN['want']
        except Exception as e:
            _set_conn("error", port)
            log("blad polaczenia: %s" % e)
            time.sleep(1.5)
        finally:
            try:
                b.close()
            except Exception:
                pass


def _read_loop(board):
    buf = b""
    while CONN["want"]:            # rozlaczenie z panelu przerwie petle
        # komendy do plytki
        try:
            while True:
                board.send_command(CMDQ.get_nowait())
        except Empty:
            pass
        # czytaj SUROWE bajty i skladaj pelne linie (klatka JPEG ~2KB nie
        # zmiesci sie w jednym readline z krotkim timeoutem -> ucinala sie)
        chunk = board.ser.read(8192)
        if not chunk:
            continue
        buf += chunk
        while b"\n" in buf:
            line, buf = buf.split(b"\n", 1)
            _parse_line(line.decode("utf-8", "replace").strip())


def _parse_line(s):
    # ODPORNE: zniekształcona linia jest POMIJANA, nie zrywa polaczenia
    try:
        if s.startswith("T "):
            p = s.split()
            if len(p) >= 14:
                with LOCK:
                    STATE.update(
                        t=int(p[1]), acc=[float(p[2]), float(p[3]), float(p[4])],
                        gyr=[float(p[5]), float(p[6]), float(p[7])],
                        dist=float(p[8]),
                        servos=[int(p[9]), int(p[10]), int(p[11]), int(p[12])],
                        fps=float(p[13]), online=True)
                    STATE["sensors"]["mpu"] = any(STATE["acc"])
                    STATE["sensors"]["hc"] = STATE["dist"] >= 0
                    STATE["sensors"]["cam"] = bool(FRAME["jpeg"])
        elif s.startswith("F:"):
            FRAME["jpeg"] = base64.b64decode(s[2:])
            with LOCK:
                STATE["sensors"]["cam"] = True
        elif s.startswith("#"):
            log("plytka: " + s[1:].strip())
        elif s not in (">", ">>>", "OK", "raw REPL; CTRL-B to exit"):
            log("PLYTKA! " + s)
    except Exception:
        pass          # niekompletna/zniekształcona linia -> pomijamy


# ------------------------------ TRYB DEMO ------------------------------
def demo_worker():
    log("TRYB DEMO — kliknij POLACZ, aby wystartowac syntetyczna telemetrie")
    jpeg = _demo_jpeg()
    i = 0
    while True:
        with LOCK:
            STATE["ports"] = ["/dev/cu.DEMO"]
        if not CONN["want"]:
            _set_conn("idle")
            time.sleep(0.3)
            continue
        _set_conn("live", CONN["port"] or "/dev/cu.DEMO")
        t = time.time()
        with LOCK:
            STATE.update(
                online=True, t=int(t * 1000),
                acc=[0.15 * math.sin(t), 0.15 * math.cos(t * 0.7),
                     -0.98 + 0.03 * math.sin(t * 2)],
                gyr=[20 * math.sin(t * 1.5), 12 * math.cos(t),
                     6 * math.sin(t * 0.5)],
                dist=80 + 60 * (0.5 + 0.5 * math.sin(t * 0.4)),
                fps=15.0)
            STATE["sensors"] = {"mpu": True, "cam": bool(jpeg), "hc": True}
        if jpeg:
            FRAME["jpeg"] = jpeg
        # odbierz komendy (echo do logu)
        try:
            while True:
                c = CMDQ.get_nowait()
                p = c.split()
                if p and p[0] == "S" and len(p) >= 3:
                    with LOCK:
                        STATE["servos"][int(p[1])] = int(p[2])
                elif p and p[0] == "C":
                    with LOCK:
                        STATE["servos"] = [90, 90, 90, 90]
                log("demo <- " + c)
        except Empty:
            pass
        i += 1
        time.sleep(0.05)


def _demo_jpeg():
    try:
        from PIL import Image, ImageDraw
        im = Image.new("RGB", (160, 120), (18, 26, 34))
        d = ImageDraw.Draw(im)
        for y in range(0, 120, 12):
            d.line((0, y, 160, y), fill=(30, 44, 56))
        d.line((80, 0, 80, 120), fill=(60, 90, 80))
        d.line((0, 60, 160, 60), fill=(60, 90, 80))
        d.ellipse((70, 50, 90, 70), outline=(90, 220, 160), width=2)
        d.text((44, 4), "DEMO CAM", fill=(120, 200, 170))
        import io
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=70)
        return buf.getvalue()
    except Exception:
        return b""


# ------------------------------- HTTP ---------------------------------
class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, ctype, body):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?", 1)[0]     # odetnij ?cache-bust
        if path == "/" or path.startswith("/index"):
            with open(os.path.join(HERE, "..", "dashboard", "index.html"),
                      "rb") as f:
                self._send(200, "text/html; charset=utf-8", f.read())
        elif path == "/frame":
            j = FRAME["jpeg"]
            if j:
                self._send(200, "image/jpeg", j)
            else:
                self._send(204, "image/jpeg", b"")
        elif path == "/state":
            with LOCK:
                self._send(200, "application/json",
                           json.dumps(STATE).encode())
        elif path == "/stream":
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Connection", "keep-alive")
            self.end_headers()
            try:
                while True:
                    with LOCK:
                        payload = json.dumps(STATE)
                    self.wfile.write(("data: %s\n\n" % payload).encode())
                    self.wfile.flush()
                    time.sleep(0.06)
            except (BrokenPipeError, ConnectionResetError):
                return
        else:
            self._send(404, "text/plain", b"nie ma")

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        body = self.rfile.read(n).decode("utf-8", "ignore").strip() if n else ""
        if self.path == "/cmd":
            if body:
                CMDQ.put(body)
                log("host -> " + body)
            self._send(200, "application/json", b'{"ok":true}')
        elif self.path == "/connect":
            port = None
            if body:
                try:
                    port = json.loads(body).get("port") or None
                except Exception:
                    port = body or None
            app = None
            if body:
                try:
                    app = json.loads(body).get("app")
                except Exception:
                    app = None
            CONN["port"] = port
            CONN["app"] = app or "telemetry"
            CONN["want"] = True
            log("panel: POLACZ %s app=%s" % (port or "(auto)", CONN["app"]))
            self._send(200, "application/json", b'{"ok":true}')
        elif self.path == "/disconnect":
            CONN["want"] = False
            log("panel: ROZLACZ")
            self._send(200, "application/json", b'{"ok":true}')
        else:
            self._send(404, "text/plain", b"nie ma")


def main():
    port = "/dev/cu.usbserial-89522CB75A"
    http = 8722
    demo = "--demo" in sys.argv
    if "--port" in sys.argv:
        port = sys.argv[sys.argv.index("--port") + 1]
    if "--http" in sys.argv:
        http = int(sys.argv[sys.argv.index("--http") + 1])

    worker = demo_worker if demo else (lambda: serial_worker(port))
    threading.Thread(target=worker, daemon=True).start()
    srv = ThreadingHTTPServer(("127.0.0.1", http), Handler)
    print("PANEL: http://127.0.0.1:%d   (%s)"
          % (http, "DEMO" if demo else port), flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
