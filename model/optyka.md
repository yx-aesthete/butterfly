# Optyka OV2640 — dobor obiektywu i "zoom" na ostatnim etapie

Notatka techniczna do doboru obiektywu M12 pod detekcje sylwetek z kapsuly.

## Sensor (fakty z datasheet OV2640)

- Format optyczny: **1/4"**, aktywne pole **3.59 mm x 2.68 mm** (1632x1220 px, 2.2 um).
- Obiektyw stockowy Sipeed/OV2640: **~2.8 mm**, ~65 st. HFOV (warianty 2.8-3.6 mm).
- Wyjscie robocze: **QVGA 320x240** (pełne FOV, 4:3), wejscie sieci **224x224**.
- Efektywny pixel QVGA: 3.59 mm / 320 = **11.2 um/px**.

## Wzor na wielkosc sylwetki

Dla czlowieka ~1.7 m, ujecie skosne 45 st. (slant = wysokosc/sin45):

```
h_px_QVGA ~= f_mm * 107 / wysokosc_m
```

| Obiektyw | 15 m | 30 m | HFOV | Zasieg gruntu @30 m |
|----------|------|------|------|---------------------|
| 2.8 mm (stock) | ~20 px | ~10 px | 65 st. | ~38 m |
| **6 mm** | **~43 px** | **~21 px** | **33 st.** | **~18 m** |
| 8 mm | ~57 px | ~29 px | 25 st. | ~13 m |
| 12 mm | ~86 px | ~43 px | 17 st. | ~9 m |

HFOV z ogniskowej: `HFOV = 2*atan(1.795 / f_mm)`; zasieg gruntu (nadir): `2 * h * tan(HFOV/2)`.

## Decyzja: obiektyw 6 mm M12

- **~2x zasiegu**: czlowiek z 30 m wyglada jak dzis z 15 m — dokladnie o to chodzilo.
- Zostaje **~18 m** pola widzenia na gruncie przy 30 m — wystarcza do fazy akwizycji.
- Wymagania montazowe do sprawdzenia przy zakupie:
  - gwint **M12 x 0.5**,
  - obiektyw **pokrywa 1/4"** (kazdy M12 dla wiekszych sensorow pokryje 1/4"),
  - **flange/BFL** musi zmiescic sie w mocowaniu Maix Bit (stock BFL ~3.1 mm; obiektywy 6 mm typu Arducam LN003 maja BFL ~7.3 mm — moze wymagac przekladki/wyzszego mocowania, do weryfikacji fizycznej),
  - ostrosc ustawiana recznie (brak AF na K210).
- Kompromis: wezsze FOV -> trzeba grubsza celowac wczesniej (rozwiazuje to faza akwizycji + IMU).

## Drugi (darmowy) zoom: VGA + windowing w fazie koncowej

`set_windowing((224,224))` to CROP natywnych pikseli:

- na **QVGA** crop 224 z 320 = tylko **~1.4x** (maly zysk),
- na **VGA** crop 224 z 640 = **~2.86x** (duzy zysk, natywne piksele).

Wniosek: w fazie koncowej przelaczyc `sensor.set_framesize(sensor.VGA)` + `set_windowing((224,224))` — dostajemy ~2.86x "optyczny" crop bez obiektywu i bez dodatkowego kosztu sieci (nadal 224 na wejscie). Obiektyw 6 mm i VGA-windowing **sumuja sie** (6 mm * 2.86 ~= zasieg jak ~17 mm w akwizycji QVGA), przy nizszym FPS na VGA.

## Zastosowanie w treningu i locie

- Dane: buckety skali dobrane tak, by sylwetki wygladaly jak z ~15 m (near 45-90 px @224).
- Lot: faza akwizycji QVGA pelne FOV -> faza koncowa VGA+windowing (+ obiektyw 6 mm), patrz `model_dataset2_preview.py`.
