# Wnioski społeczności K210/MaixPy (zastosowane w tym projekcie)

## Praktyczne wnioski z wczesnych etapów

1. RAM to główne wąskie gardło: K210 dzieli pamięć na GC-heap (domyślnie ~512 KiB na obiekty Pythona) i heap systemowy (~3.5 MiB na bufory obrazu, model, LCD). Sprawdzaj OBA: gc.mem_free()/1024 oraz Maix.utils.heap_free()/1024. Duży model? Zmniejsz GC-heap; błędy alokacji zmiennych? Zwiększ GC-heap przez utils.gc_heap_size(...) + machine.reset(). Źródło: https://wiki.sipeed.com/soft/maixpy/en/course/others/mem.html

2. Firmware 'minimum'/'mini' zużywa ~600 KB zamiast ~2 MB — przełączenie się na nie daje ~3 MB więcej RAM. ALE wariant 'minimum' NIE ma find_blobs — do wizji potrzebujesz firmware z 'openmv' w nazwie. Dobierz build do potrzeb (wizja vs. czysty MCU). Źródło: https://wiki.sipeed.com/soft/maixpy/en/others/maixpy_faq.html

3. Duże modele (.kmodel) ładuj z flasha przez kpu.load_flash, nie do RAM; przy kilku modelach rób kpu.deinit() między nimi (time-sharing). Typowy błąd '2006 ERR_NO_MEM' = za mało RAM na model — przenieś model na /sd i/lub użyj mini firmware. Źródło: https://wiki.sipeed.com/soft/maixpy/en/others/maixpy_faq.html

4. Pułapka REPL/serial: wklejanie dużych porcji tekstu do REPL zostawia pamięć, której gc.collect() NIE zwalnia; czasem pomaga rozłączenie/podłączenie portu, ale często nie. Wniosek: nie wklejaj wielkich skryptów do REPL — wgrywaj jako pliki. Źródło: https://wiki.sipeed.com/soft/maixpy/en/course/others/mem.html

5. Boot-loop z winy configu/GC: częsty powód, że płytka nie wstaje, to źle odczytany plik konfiguracyjny we flashu albo złe wartości (np. za duży gc heap). Ratunek: kflash_gui + K210-chip_erase.kfpkg (wymaż całość) i przeflashuj firmware. Źródło: https://wiki.sipeed.com/soft/maixpy/en/others/maixpy_faq.html

6. NIE ustawiaj GPIO16 w stan wysoki w kodzie: podciągnięcie GPIO16 blokuje układ auto-download i wpycha K210 w tryb ISP, przez co skrypt startowy nie rusza. Klasyczna, trudna do namierzenia przyczyna 'nie startuje po zapisaniu do flasha'. Źródło: https://wiki.sipeed.com/soft/maixpy/en/others/maixpy_faq.html

7. Kamera: K210 daje maks VGA; do 320x240 LCD ustawiaj QVGA + RGB565. Rozjazd rozdzielczości kamera vs. wejście modelu daje 'kpu: check img format err!' — użyj sensor.set_windowing() albo img.resize(). Podgląd w IDE jest zawsze rozmazany (kompresja przez wolny serial) — oceniaj obraz na ekranie płytki, nie w IDE. Źródło: https://wiki.sipeed.com/soft/maixpy/en/others/maixpy_faq.html

8. Brak USB-storage = wszystko po serialu: nie licz na dysk USB jak w ESP32/RP2040. Frame-rate spada, gdy IDE podłączone (serial to wąskie gardło podglądu). Nie da się trzymać otwartego IDE i terminala jednocześnie na tym samym porcie. Źródło: https://wiki.sipeed.com/soft/maixpy/en/others/maixpy_faq.html

9. SD bywa kapryśna: musi być MBR (nie GPT) + FAT32 + tryb SPI. Jak nie montuje: sprawdź os.listdir('/'), przekonwertuj GPT->MBR (np. DiskGenius), przetestuj SDCard.remount(). To częsta przyczyna 'OSError: ENOENT' gdy kod czyta z /sd. Źródło: https://wiki.sipeed.com/soft/maixpy/en/others/maixpy_faq.html

10. MaixPy uruchamia tylko boot.py (main.py NIE startuje samo), a /sd/boot.py ma priorytet nad /flash/boot.py — swój program wołaj jawnie z boot.py (import main / exec(open(...))). Bez tego 'wgrałem main.py i nic się nie dzieje'. Źródło: https://github.com/sipeed/MaixPy/issues/207 oraz https://wiki.sipeed.com/soft/maixpy/en/get_started/get_started_fs.html


## Repozytoria wzorcowe

REPO DO WZIĘCIA ZA WZÓR

1) sipeed/MaixPy_scripts — https://github.com/sipeed/MaixPy_scripts
   Oficjalny zbiór przykładów, POKAZOWY podział na domeny funkcjonalne (dokładnie w duchu 'organizuj per-feature, nie per-typ'): katalogi `application/` (złożone aplikacje), `basic/` (podstawy MicroPythona), `board/` (konfiguracja sprzętu Sipeed), `hardware/` (API peryferiów: I2C, PWM, Timer, GPIO), `machine_vision/` (wizja + AI/KPU), `modules/` (moduły zewnętrzne, Grove, sp-mod), `multimedia/`, `network/`. Najlepszy wzorzec, jak rozłożyć katalogi projektu z wieloma czujnikami i wizją.

2) micropython-IMU/micropython-mpu9x50 — https://github.com/micropython-IMU/micropython-mpu9x50
   Wzorcowy przykład architektury sterowników czujników: BAZOWA klasa w `imu.py` (wspólny I2C, rejestry, skalowanie), a MPU6050/MPU9150/MPU9250 to PODklasy. To dokładnie model 'base class + per-sensor subclass', który łatwo rozbudowywać — port na MaixPy to głównie podmiana konstrukcji magistrali na machine.I2C(I2C.I2C0, ...). Uzupełniająco kanoniczny sterownik HC-SR04: rsc1975/micropython-hcsr04 (https://github.com/rsc1975/micropython-hcsr04) — czysta klasa HCSR04 z distance_cm()/distance_mm() i obsługą timeoutów.

3) robert-hh/K210-Stuff — https://github.com/robert-hh/K210-Stuff
   Narzędzia i modyfikacje konkretnie pod MaixPy K210 od doświadczonego kontrybutora MicroPythona: `upysh.py` (mini-powłoka na płytce: ls/cat/rm), `pye.py` (edytor tekstu na K210), plus łatki C (file_io.c, moduos.c) pokazujące realia platformy. Dobre źródło idiomów 'jak żyć na K210' i gotowych, małych modułów.

Pomocniczo:
- elloza/awesome-k210 — https://github.com/elloza/awesome-k210 (kuratorowana lista sprzętu/projektów/zasobów K210 — punkt startowy do szukania kolejnych wzorców).
- loboris/MicroPython_K210_LoBo — https://github.com/loboris/MicroPython_K210_LoBo (alternatywny, niezależny firmware K210 z bogatszym zestawem sterowników i lepszym VFS/frozen modules; wart obejrzenia jako wzorzec organizacji sterowników, choć to inny firmware niż MaixPy-v1).
- sipeed/MaixPy-v1 — https://github.com/sipeed/MaixPy-v1 (źródła firmware: układ `projects/maixpy_k210`, `components/`, mechanizm frozen modules — wzór jak zamrażać własne moduły w firmware).


## Konwencje nazewnicze

KONWENCJE NAZEWNICZE (jak robi to społeczność MicroPython/CircuitPython)

Baza to PEP 8 — te same reguły, których używa micropython-lib i Adafruit CircuitPython:
- PLIKI/MODUŁY: snake_case, krótkie, rzeczownikowe: `mpu6050.py`, `hcsr04.py`, `state_machine.py`, `servo.py`, `camera.py`. Nazwa modułu = nazwa domeny, nie typu. Adafruit dokłada prefiks biblioteki (`adafruit_mpu6050.py`) — w prywatnym projekcie prefiks zbędny, wystarczy `mpu6050.py`.
- KLASY: PascalCase / CapWords, zwykle nazwa układu: `MPU6050`, `HCSR04`, `Servo`, `ServoBank`, `FlightFSM`, `Detector`. Akronimy zapisuje się w całości wielkimi (HCSR04, PID), zgodnie z praktyką sterowników.
- METODY/FUNKCJE/ZMIENNE: snake_case: `read()`, `distance_cm()`, `steer_towards()`, `find_target()`, `mem_free`. Odczyt czujnika: albo metoda `read()`, albo @property z nazwą wielkości (`acceleration`, `temperature`) — Adafruit zaleca te same nazwy właściwości w różnych sterownikach, żeby były wymienne.
- STAŁE: UPPER_SNAKE_CASE, najlepiej zebrane w `config.py`: `I2C_ADDR = 0x68`, `TRIG_PIN = 20`, `DROP_CM = 40`, `SERVO_MIN_DUTY = 2.5`. Rejestry układu też jako stałe: `PWR_MGMT_1 = 0x6B`, `WHO_AM_I = 0x75`.
- PRYWATNE: pojedynczy podkreślnik z przodu: `self._i2c`, `self._read_words()` — sygnał 'wewnętrzne'.
- PAKIETY/KATALOGI: snake_case, liczba mnoga dla zbiorów: `drivers/`, `vision/`, `control/`, `util/`.

Idiom MicroPython specyficzny dla mikrokontrolera: moduły standardowe mają prefiks `u` (`utime`, `uos`, `ustruct`, `ujson`) — importuj wersje `u*` (są lżejsze), np. `import ustruct`, `import utime`. Trzymaj się jednej konwencji w całym projekcie.

Kruczek platformowy do nazw plików: na `/flash` (SPIFFS) nazwy plików mają ograniczoną długość i brak podkatalogów — trzymaj nazwy krótkie (`mpu6050.py`, nie `inertial_measurement_unit_driver.py`), a pełne, wielopoziomowe drzewo `lib/...` umieszczaj na `/sd` (FAT32), gdzie długie nazwy i katalogi działają bez problemu.


## Źródła

- https://wiki.sipeed.com/soft/maixpy/en/get_started/get_started_fs.html
- https://wiki.sipeed.com/soft/maixpy/en/get_started/get_started_upload_script.html
- https://wiki.sipeed.com/soft/maixpy/en/course/others/mem.html
- https://wiki.sipeed.com/soft/maixpy/en/others/maixpy_faq.html
- https://github.com/sipeed/MaixPy_scripts
- https://github.com/sipeed/MaixPy-v1
- https://github.com/robert-hh/K210-Stuff
- https://github.com/loboris/MicroPython_K210_LoBo
- https://github.com/micropython-IMU/micropython-mpu9x50
- https://github.com/micropython-IMU/micropython-mpu9x50/blob/master/imu.py
- https://github.com/roman-wolfensperger/MPU6050
- https://github.com/rsc1975/micropython-hcsr04
- https://github.com/rsc1975/micropython-hcsr04/blob/master/hcsr04.py
- https://github.com/sipeed/MaixPy/issues/207
- https://github.com/elloza/awesome-k210
- https://docs.circuitpython.org/en/stable/docs/design_guide.html
- https://wiki.sipeed.com/soft/maixpy/en/api_reference/machine/pwm.html
- https://wiki.sipeed.com/soft/maixpy/en/api_reference/machine/timer.html
- https://wiki.sipeed.com/soft/maixpy/en/api_reference/standard/utime.html
- https://wiki.sipeed.com/soft/maixpy/en/api_reference/Maix/gpio.html
- https://www.edgemicrotech.com/maixpy-4-maixduino-pan-tilt-servo-control-pwm-micropython/
- https://github.com/BetaRavener/uPyLoader