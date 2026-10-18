# MET (Metabolic Equivalent of Task), Compendium of Physical Activities 2011
# (Compendium berbahasa Inggris, jadi butuh jembatan istilah Indonesia).

from __future__ import annotations
import csv
import difflib
from pathlib import Path
from app.core.models import Olahraga
from app.food_matcher.loader import muat_olahraga

# Ambang kemiripan untuk lapisan fuzzy (toleransi typo).
# 0.85 dipilih supaya "joggning"~"jogging" (0.93) lolos, tapi pasangan yang
# kebetulan mirip seperti "senang"~"renang" (0.83) tetap ditolak.
AMBANG_FUZZY = 0.85
PANJANG_MIN_FUZZY = 4          # kata pendek terlalu ambigu untuk difuzzykan

PATH_ALIAS = Path(__file__).resolve().parents[2] / "data" / "processed" / "olahraga_alias.csv"

def _muat_alias(path: Path | str = PATH_ALIAS) -> dict[str, str]:
    path = Path(path)
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as f:
        return {r["alias"].strip().lower(): r["kode"].strip()
                for r in csv.DictReader(f) if r.get("alias")}

INDEKS_ID = _muat_alias()

def hitung_kalori_olahraga(berat_kg: float, met: float, jam: float) -> float:
    return met * berat_kg * jam

class OlahragaMatcher:
    def __init__(self, path_csv: Path | str | None = None) -> None:
        self._daftar = muat_olahraga(path_csv) if path_csv else muat_olahraga()
        self._by_kode = {o.kode: o for o in self._daftar}
        self._alias = {k: v for k, v in INDEKS_ID.items() if v in self._by_kode}
        self._alias_keys = sorted(self._alias, key=len, reverse=True)  # frasa panjang menang
        self._alias_1kata = [k for k in self._alias if " " not in k]   # untuk fuzzy per kata

    @property
    def daftar(self) -> list[Olahraga]:
        return self._daftar

    def cari(self, nama_mentah: str) -> Olahraga | None:
        q = " ".join(str(nama_mentah).lower().split())
        if not q:
            return None
        for kata in self._alias_keys:
            if kata in q:
                return self._by_kode[self._alias[kata]]
        for o in sorted(self._daftar, key=lambda o: len(o.deskripsi)):
            if o.deskripsi and o.deskripsi in q or (len(q) > 3 and q in o.deskripsi):
                return o
        kode = self._fuzzy(q)                      # lapisan terakhir: toleransi typo
        return self._by_kode[kode] if kode else None

    def _fuzzy(self, q: str) -> str | None:
        """Cocokkan mendekati bila pencocokan persis gagal ("joggning" -> "jogging").

        Dicoba dua tahap: seluruh frasa dulu (menangkap typo pada alias multi-kata
        seperti "angkat bebam"), lalu per kata terhadap alias satu kata.
        """
        cocok = difflib.get_close_matches(q, self._alias_keys, n=1, cutoff=AMBANG_FUZZY)
        if cocok:
            return self._alias[cocok[0]]
        for kata in q.split():
            if len(kata) < PANJANG_MIN_FUZZY:
                continue
            cocok = difflib.get_close_matches(kata, self._alias_1kata, n=1,
                                              cutoff=AMBANG_FUZZY)
            if cocok:
                return self._alias[cocok[0]]
        return None