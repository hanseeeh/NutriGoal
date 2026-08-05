"""Normalisasi teks makanan: slang -> baku, buang kata pembuka."""

from __future__ import annotations

import re

SLANG: dict[str, str] = {
    "nasgor": "nasi goreng",
    "naspad": "nasi padang",
    "migoreng": "mie goreng",
    "naskun": "nasi kuning", 
    "es teh": "teh manis",  "esteh": "teh manis",
    "indomie": "mie goreng", 
    "geprek": "ayam goreng",
}

STOPWORD_AWALAN = {"makan", "makanan", "menu", "porsi", "seporsi", "sepiring"}

def normalisasi(teks: str) -> str:
    """Lowercase -> rapikan spasi -> ganti slang -> buang kata pembuka."""
    if not teks:
        return ""
    hasil = re.sub(r"\s+", " ", teks.lower().strip())
    for slang, baku in sorted(SLANG.items(), key=lambda x: -len(x[0])):
        hasil = re.sub(rf"\b{re.escape(slang)}\b", baku, hasil)
    kata = hasil.split()
    while kata and kata[0] in STOPWORD_AWALAN:
        kata.pop(0)
    return " ".join(kata).strip()
