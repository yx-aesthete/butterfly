"""Autostart K210. MaixPy uruchamia TYLKO boot.py — main wolamy jawnie.
Dodajemy sciezki biblioteki i wchodzimy w main w try/except, zeby zla
petla nie zablokowala calkiem REPL-a."""
import gc
import sys

gc.collect()
for _p in ("/sd", "/sd/lib", "/flash", "/flash/lib"):
    if _p not in sys.path:
        sys.path.append(_p)

try:
    import main
    main.run()
except KeyboardInterrupt:
    print("# przerwano — REPL wolny")
except Exception as _e:
    print("BOOT ERR:", _e)
