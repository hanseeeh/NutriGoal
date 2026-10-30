from __future__ import annotations

import csv
from pathlib import Path

PATH_SATUAN = (Path(__file__).resolve().parents[2] / "data" / "processed"
               / "porsi_satuan.csv")

SATUAN_GRAM = ("gram", "gr", "g")
SATUAN_PORSI = ("porsi",)


def _muat(path: Path | str = PATH_SATUAN) -> dict[str, list[tuple[str, float]]]:
    path = Path(path)
    if not path.exists():
        return {}
    tabel: dict[str, list[tuple[str, float]]] = {}
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            satuan = (r.get("satuan") or "").strip().lower()
            if not satuan:
                continue
            pola = (r.get("pola") or "").strip().lower()
            tabel.setdefault(satuan, []).append((pola, float(r["gram"])))
    for satuan in tabel:
        tabel[satuan].sort(key=lambda p: len(p[0]), reverse=True)
    return tabel


TABEL = _muat()


def satuan_dikenal() -> tuple[str, ...]:
    return tuple(TABEL) + SATUAN_GRAM + SATUAN_PORSI


def gram_satuan(satuan: str, nama: str) -> float | None:
    baris = TABEL.get(str(satuan).strip().lower())
    if not baris:
        return None
    rendah = str(nama).lower()
    for pola, gram in baris:
        if pola and pola in rendah:
            return gram
    for pola, gram in baris:
        if not pola:
            return gram
    return None


def gram_takaran(jumlah: float, satuan: str | None, nama: str,
                 porsi_gram: float) -> float:
    if satuan is None:
        return jumlah * porsi_gram
    rendah = satuan.strip().lower()
    if rendah in SATUAN_GRAM:
        return jumlah
    if rendah in SATUAN_PORSI:
        return jumlah * porsi_gram
    gram = gram_satuan(rendah, nama)
    return jumlah * gram if gram is not None else jumlah * porsi_gram
