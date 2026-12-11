# Kapsuła — firmware K210 + panel kontrolny

Modularna struktura sterowania kapsułą: sterowniki czujników jako osobne
klasy, czysty podział „kod na płytce" / „narzędzia na Macu", panel SCADA
na żywo. Struktura i wzorce wg sprawdzonych praktyk MicroPython/MaixPy
(patrz `docs/wnioski.md`).

## Struktura

```
kapsula/
├── firmware/                 # kod uruchamiany NA K210 (Maix Bit)
│   ├── boot.py               # autostart: sys.path + wywołanie main (MaixPy
│   │                         #   uruchamia TYLKO boot.py!)
│   ├── main.py               # punkt wejścia — wybiera aplikację
│   ├── config.py             # WSZYSTKIE piny/adresy/progi w jednym miejscu
│   └── lib/
│       ├── drivers/          # jeden plik = jeden czujnik, klasa z read()
│       │   ├── mpu6050.py     #   akcelerometr + żyroskop (I2C)
│       │   ├── hcsr04.py      #   dalmierz ultradźwiękowy
│       │   ├── servo.py       #   Servo + ServoBank (4 lotki)
│       │   ├── signal_io.py   #   LED + buzzer (PWM)
│       │   └── camera.py      #   wrapper kamery -> JPEG
│       ├── util/link.py       # nieblokujące komendy z serialu (repl_uart)
│       └── apps/telemetry.py  # pętla: czujniki -> serial, komendy <- host
└── tools/                     # kod uruchamiany NA MACU
    ├── maix_link/
    │   ├── repl.py            # raw-REPL: twardy reset + wgranie + strumień
    │   └── bundle.py          # skleja moduły w 1 blob do testów na żywo
    ├── bridge.py              # serial <-> HTTP/SSE + serwuje panel
    └── deploy.py              # kopiuje firmware na kartę SD
└── dashboard/index.html       # panel SCADA (kamera, dystans, IMU, serwa)
```

**Zasada:** sterowniki są generyczne — dostają magistralę/piny z zewnątrz,
same nic nie inicjalizują. `config.py` to jedyny plik zależny od konkretnej
płytki. Chcesz dołożyć czujnik? Nowy plik w `drivers/`, piny w `config.py`,
użycie w `apps/`.

## Panel kontrolny (na żywo)

```bash
# 1) podłącz płytkę do USB, zamknij MaixPy IDE
python3 tools/bridge.py                 # wgrywa telemetrię i serwuje panel
# 2) otwórz w przeglądarce:
open http://127.0.0.1:8722
```

Panel pokazuje: podgląd kamery, odległość (HC-SR04), sztuczny horyzont +
akcel/żyro (MPU-6050), suwaki 4 serw, przycisk buzzera, dziennik zdarzeń.
Suwaki i przyciski sterują płytką w czasie rzeczywistym.

Bez płytki (podgląd wyglądu): `python3 tools/bridge.py --demo`.

## Wgranie na płytkę (praca autonomiczna, bez Maca)

```bash
python3 tools/deploy.py --list          # znajdź kartę SD
python3 tools/deploy.py /Volumes/TWOJA_KARTA
# wysuń, włóż do płytki, reset -> boot.py sam odpali telemetrię
```

## Diagnostyka

`firmware/lib/apps/` można rozszerzyć o self-test; szybki test całości:
bundler potrafi też uruchomić diagnostykę zamiast telemetrii.
