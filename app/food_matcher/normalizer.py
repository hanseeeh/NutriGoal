"""Normalisasi teks makanan: samakan pemisah, slang jadi baku, buang kata pembuka."""

from __future__ import annotations

import csv
import re
from pathlib import Path

PATH_KAMUS_SLANG = Path(__file__).resolve().parents[2] / "data" / "processed" / "kamus_slang.csv"

SLANG_MAKANAN: dict[str, str] = {
    "nasgor": "nasi goreng",
    "naspad": "nasi padang",
    "migoreng": "mie goreng",
    "naskun": "nasi kuning",
    "es teh": "teh manis", "esteh": "teh manis",
    "indomie": "mie goreng",
    "telor": "telur",
    "geprek": "ayam goreng",
}

STOPWORD_AWALAN = {"makan", "makanan", "menu", "porsi", "seporsi", "sepiring",
                   "buah", "butir", "batang", "lembar", "potong"}


def _muat_slang_umum(path: Path = PATH_KAMUS_SLANG) -> dict[str, str]:
    """Baca kamus slang umum (slang -> formal). Kosong bila file tak ada."""
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as f:
        return {r["slang"]: r["formal"] for r in csv.DictReader(f) if r.get("slang")}


SLANG_UMUM = _muat_slang_umum()


PEMISAH = re.compile(r"[-‐-―_/]+")


def normalisasi(teks: str, pakai_slang: bool = True) -> str:
    """Samakan pemisah jadi spasi, ganti slang, buang kata pembuka."""
    if not teks:
        return ""
    hasil = re.sub(r"\s+", " ", PEMISAH.sub(" ", teks.lower()).strip())
    if pakai_slang:
        for slang, baku in sorted(SLANG_MAKANAN.items(), key=lambda x: -len(x[0])):
            hasil = re.sub(rf"\b{re.escape(slang)}\b", baku, hasil)
    kata = [SLANG_UMUM.get(w, w) if pakai_slang else w for w in hasil.split()]
    while kata and kata[0] in STOPWORD_AWALAN:
        kata.pop(0)
    return " ".join(kata).strip()
