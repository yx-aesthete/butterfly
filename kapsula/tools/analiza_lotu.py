"""Analiza nagranego lotu: DLA KAZDEJ WYSOKOSCI — procent klatek z detekcja.

Wejscie: katalog /sd/lotNN skopiowany na dysk (meta.csv + k*.jpg).
Wyjscie: tabela wysokosc -> liczba klatek, detekcje, %, mediana wielkosci
bboxa w pikselach; oraz wskazanie wysokosci granicznej.

Zrodlo wysokosci — dwa warianty:
  1. domyslnie kolumna alt_nom_m z meta.csv (profil schodkowy z rejestratora),
  2. --wysokosci plik.csv  -> "t_s;alt_m" z logu drona (Airdata / CsvView),
     wtedy wysokosc jest interpolowana po czasie i nadpisuje nominalna.
     Wymaga wspolnego t=0 — synchronizuj po pierwszej detekcji startu
     (faza 0 -> 1 w meta.csv) i po starcie drona w jego logu.

Uzycie:
    python3 analiza_lotu.py /sciezka/lot00
    python3 analiza_lotu.py /sciezka/lot00 --wysokosci dron.csv --prog 0.35
"""
from __future__ import annotations

import argparse
import csv
import statistics
from dataclasses import dataclass
from pathlib import Path

FAZY = {"0": "ZIEMIA", "1": "PRZENOSZENIE", "2": "OPADANIE"}


@dataclass(frozen=True)
class Klatka:
    numer: int
    t_s: float
    alt_m: float
    faza: str
    det: bool
    conf: float | None
    bbox_px: int | None


def _f(v: str | None) -> float | None:
    """Tolerancyjna konwersja — ostatnia linia urwana przez zanik zasilania
    daje brakujace pola (None) i to jest NORMALNY przypadek, nie blad."""
    if v is None:
        return None
    v = v.strip()
    if not v:
        return None
    try:
        return float(v)
    except ValueError:
        return None


def wczytaj_meta(kat: Path) -> list[Klatka]:
    plik = kat / "meta.csv"
    if not plik.exists():
        raise SystemExit(f"brak {plik} — czy to katalog lotu?")
    out: list[Klatka] = []
    with plik.open(newline="", encoding="utf-8", errors="replace") as f:
        for row in csv.DictReader(f, delimiter=";"):
            try:
                numer = int(row["klatka"])
            except (KeyError, TypeError, ValueError):
                continue                     # urwany ogon po utracie zasilania
            conf = _f(row.get("conf", ""))
            w, h = _f(row.get("w", "")), _f(row.get("h", ""))
            det_raw = (row.get("det") or "").strip()
            out.append(Klatka(
                numer=numer,
                t_s=(_f(row.get("t_ms", "")) or 0.0) / 1000.0,
                alt_m=_f(row.get("alt_nom_m", "")) or 0.0,
                faza=FAZY.get((row.get("faza") or "").strip(), "?"),
                det=det_raw == "1",
                conf=conf,
                bbox_px=int(max(w, h)) if w and h else None,
            ))
    return out


def wczytaj_wysokosci(plik: Path) -> list[tuple[float, float]]:
    pary: list[tuple[float, float]] = []
    with plik.open(newline="", encoding="utf-8", errors="replace") as f:
        for row in csv.reader(f, delimiter=";"):
            if len(row) < 2:
                continue
            t, a = _f(row[0]), _f(row[1])
            if t is not None and a is not None:
                pary.append((t, a))
    return sorted(pary)


def interpoluj(pary: list[tuple[float, float]], t: float) -> float:
    if not pary:
        return 0.0
    if t <= pary[0][0]:
        return pary[0][1]
    if t >= pary[-1][0]:
        return pary[-1][1]
    for (t0, a0), (t1, a1) in zip(pary, pary[1:]):
        if t0 <= t <= t1:
            k = 0.0 if t1 == t0 else (t - t0) / (t1 - t0)
            return a0 + k * (a1 - a0)
    return pary[-1][1]


def kubelkuj(klatki: list[Klatka], krok: float) -> dict[float, list[Klatka]]:
    kub: dict[float, list[Klatka]] = {}
    for k in klatki:
        kub.setdefault(round(k.alt_m / krok) * krok, []).append(k)
    return dict(sorted(kub.items()))


def raport(klatki: list[Klatka], krok: float, prog_ok: float) -> None:
    if not klatki:
        raise SystemExit("meta.csv puste")
    print(f"klatek: {len(klatki)}   czas: {klatki[-1].t_s:.0f} s   "
          f"detekcji: {sum(k.det for k in klatki)}")
    print()
    print(f"{'alt [m]':>8} {'klatek':>7} {'detekcji':>9} {'%':>6} "
          f"{'bbox px':>8} {'conf':>6}  ocena")
    print("-" * 60)
    granica: float | None = None
    for alt, grupa in kubelkuj(klatki, krok).items():
        det = [k for k in grupa if k.det]
        proc = 100.0 * len(det) / len(grupa)
        bb = [k.bbox_px for k in det if k.bbox_px]
        cf = [k.conf for k in det if k.conf is not None]
        ocena = "WIDZI" if proc >= prog_ok * 100 else (
            "slabo" if proc > 5 else "NIE WIDZI")
        if proc < prog_ok * 100 and granica is None and alt > 0:
            granica = alt
        print(f"{alt:8.0f} {len(grupa):7d} {len(det):9d} {proc:6.1f} "
              f"{(statistics.median(bb) if bb else 0):8.0f} "
              f"{(statistics.mean(cf) if cf else 0):6.2f}  {ocena}")
    print()
    if granica is not None:
        print(f"WYSOKOSC GRANICZNA: detekcja spada ponizej {prog_ok:.0%} "
              f"przy ~{granica:.0f} m")
    else:
        print(f"detekcja trzymala sie powyzej {prog_ok:.0%} na kazdym "
              "zmierzonym stopniu — testuj wyzej")


def sprawdz_klatki(kat: Path, klatki: list[Klatka]) -> None:
    """Ile plikow .jpg faktycznie doleciało na karte (kontrola zapisu)."""
    pliki = sorted(kat.glob("k*.jpg"))
    rozmiary = [p.stat().st_size for p in pliki]
    brakujace = len(klatki) - len(pliki)
    print()
    print(f"plikow jpg: {len(pliki)}   w meta.csv: {len(klatki)}   "
          f"roznica: {brakujace}")
    if rozmiary:
        print(f"rozmiar klatki: sr {statistics.mean(rozmiary)/1024:.1f} KB, "
              f"min {min(rozmiary)/1024:.1f} KB, "
              f"max {max(rozmiary)/1024:.1f} KB, "
              f"lacznie {sum(rozmiary)/1024/1024:.1f} MB")
    puste = [p.name for p in pliki if p.stat().st_size == 0]
    if puste:
        print(f"UWAGA {len(puste)} plikow ma 0 B (przerwany zapis): "
              f"{puste[:5]}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("katalog", type=Path)
    ap.add_argument("--wysokosci", type=Path,
                    help="CSV 't_s;alt_m' z logu drona — nadpisuje profil")
    ap.add_argument("--krok", type=float, default=5.0,
                    help="szerokosc kubelka wysokosci w metrach")
    ap.add_argument("--prog", type=float, default=0.5,
                    help="jaki udzial klatek z detekcja uznajemy za 'widzi'")
    a = ap.parse_args()

    klatki = wczytaj_meta(a.katalog)
    if a.wysokosci:
        pary = wczytaj_wysokosci(a.wysokosci)
        klatki = [Klatka(k.numer, k.t_s, interpoluj(pary, k.t_s), k.faza,
                         k.det, k.conf, k.bbox_px) for k in klatki]
    raport(klatki, a.krok, a.prog)
    sprawdz_klatki(a.katalog, klatki)


if __name__ == "__main__":
    main()
