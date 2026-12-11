# Własny model dla kapsuły (K210 / Maix Bit) – Trening Lokalny (MacBook M2 Max) lub Colab

Gotowy model VOC **nie działa** optymalnie na ujęciach z lotu ptaka. Poniższa procedura pozwala wytrenować własny model YOLOv2 (MobileNet) dopasowany do Kendryte K210 i MaixPy IDE.

---

## OPCJA A: Trening lokalny na MacBooku M2 Max (ZALECANA)

Twój zbiór danych (1462 obrazów + XML w formacie Pascal VOC) znajduje się już w `model/dataset/train`.

### Krok 1: Przygotowanie danych i kotwic k-means
```bash
cd model
python3 1_przygotuj_dataset.py
```
*Co robi:* Skaluje obrazy do 224×224, aktualizuje punkty ramek XML, dzieli zbiór na train (85%) / validation (15%), wylicza własne kotwice k-means (dla siatki 7×7) oraz generuje `config.json` i `kotwice.txt`.

### Krok 2: Lokalny trening na MacBooku
```bash
python3 2_trenuj_lokalnie.py
```
*Co robi:* Tworzy venv (`venv_m2`, Python 3.11) przez `uv`, instaluje TensorFlow, klonuje repozytorium `aXeleRate` (`legacy-yolov2`), aplikuje łatki (optymalizator legacy Keras + rotacja ±180° dla widoku z góry) i uruchamia trening. Wyniki lądują w katalogu `wyniki/`.

### Krok 3: Konwersja do `.kmodel`
```bash
python3 3_konwertuj_kmodel.py
```
*Co robi:* Pobiera kompilator K210 `ncc` (v0.2.0), przygotowuje próbki kalibracyjne i przy użyciu kontenera Docker (linux/amd64) kompiluje `.tflite` do `model.kmodel`. Następnie automatycznie generuje gotowy skrypt `model_lot.py` dla płytki.

### Krok 4: Wgranie na płytkę Maix Bit
```bash
python3 2_wgraj_model.py model.kmodel --sd
```
Kopiuje `model.kmodel` oraz `model_lot.py` bezpośrednio na kartę SD (z wstawionymi kotwicami i wywołaniem `kpu.set_outputs()`).

---

## OPCJA B: Trening w Google Colab (alternatywa w chmurze)

1. Pobranie / spakowanie danych z Roboflow:
   ```bash
   python3 1_pobierz_roboflow.py "URL_ROBOFLOW" TWOJ_API_KEY
   zip -r dataset.zip dataset config.json
   ```
2. Otwórz `trening_colab.ipynb` w Google Colab (GPU T4) i uruchom wszystkie komórki.
3. Pobierz `model.kmodel` z Dysku Google i wgraj na kartę SD:
   ```bash
   python3 2_wgraj_model.py ~/Downloads/model.kmodel --sd
   ```

---

## Ważne uwagi dla K210:
1. **Model musi być YOLOv2 (`legacy-yolov2`)** – MaixPy v1 nie obsługuje `kpu.run_yolo3()`.
2. **Kotwice w komórkach siatki 7×7** – Wartości kotwic muszą mieścić się w zakresie 0–7 (dla wejścia 224×224).
3. **Funkcja `kpu.set_outputs()` dla kmodel V4** – Wymagana przy odczycie z karty SD. Skrypt `2_wgraj_model.py` dodaje ją automatycznie w `model_lot.py`.
4. **Optymalizacja dla OV2640 (Wieloskalowość i daleki zasięg):**
   Zbiór treningowy jest automatycznie augmentowany w `1_przygotuj_dataset.py`, by model radził sobie ze "słabą rozdzielczością" dalekich obiektów.
   Aby w pełni to wykorzystać w MaixPy, możesz w locie przełączać tryb kamery zależnie od sytuacji:
   - *Domyślnie (Daleki zasięg):* Bierzemy obraz VGA 640x480 i K210 skaluje go do 224x224 (pole widzenia szerokie, obiekty bardzo małe i pikselowate, ale model to przetrawi).
     `sensor.set_framesize(sensor.VGA)` i `sensor.set_windowing(None)`
   - *Z bliska (Lub po wykryciu obiektu w centrum):* Cyfrowy "zoom" 2.8x wycinający środek matrycy (bezstratnie). Obiekt jest duży, więc jest łatwy do rozpoznania.
     `sensor.set_framesize(sensor.VGA)` i `sensor.set_windowing((224, 224))`

---

## Pipeline dataset2 (SAR Person, QVGA + obiektyw 6 mm)

Osobny pipeline dla zbioru `dataset2.voc` (UAV-SAR, klasa `Person`). Szczegóły optyki: [`optyka.md`](optyka.md).

1. **Dane:** `venv_dataset2/bin/python 1_przygotuj_dataset2.py`
   Buckety skali (near 45–90 px / mid 25–45 / far 10–20 @224, z preferencją realnych klatek `15m*` dla near),
   degradacja OV2640 (downscale, blur, szum, kwantyzacja RGB565, jitter ekspozycji), hard negatives,
   kotwice k-means → `config_dataset2.json` + `kotwice_dataset2.txt`.
2. **Trening + sweep:** `venv_dataset2/bin/python sweep_dataset2.py`
   Krótkie biegi 4 kombinacji `object_scale`/`no_object_scale` × LR, potem pełny trening zwycięzcy
   (60 epok, zamrożony backbone do `conv_pw_6`, early-stop po mAP). Wyniki: `wyniki_dataset2/`.
3. **Ewaluacja:** `venv_dataset2/bin/python sprawdz_detekcje_dataset2.py`
   Per-bucket mAP (near/mid/far), overlaye + porównanie sim-to-real (czysty vs RGB565).
   Bramka przed konwersją: **near ≥ 0.35 i global ≥ 0.2**.
4. **Konwersja:** `python3 3_konwertuj_kmodel_dataset2.py` (Docker + ncc) → `model_dataset2.kmodel`.
5. **Na płytkę:** `model_dataset2_preview.py` — maszyna faz sterowana wysokością:
   bloby (>20 m) → CNN QVGA (5–20 m) → VGA+windowing(224) + błąd środka dla serw (<5 m).
