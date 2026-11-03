"""Gangguan ringan pada kalimat uji, untuk mengukur ketahanan NLU.

Test set internal disusun dari template, jadi ejaannya rapi dan tidak
mewakili cara orang benar-benar mengetik. Akurasi di atasnya cenderung
menyentuh batas atas dan kehilangan daya beda. Modul ini membuat varian
kalimat yang sama dengan satu jenis gangguan, supaya penurunan akurasinya
bisa dilaporkan sebagai angka, bukan sebagai pengakuan bahwa test setnya
mudah.

Setiap gangguan dipilih yang tidak mengubah maksud kalimat, sehingga label
intent-nya tetap sah. Semua memakai benih tetap agar hasilnya terulang.
"""

from __future__ import annotations

import random
import re

BENIH = 42

SINGKATAN = {
    "aku": "gw", "saya": "gw", "kamu": "lu", "tidak": "gk", "nggak": "gk",
    "berapa": "brp", "kalori": "kal", "sudah": "udh", "belum": "blm",
    "dengan": "dgn", "yang": "yg", "untuk": "utk", "bagaimana": "gmn",
    "gimana": "gmn", "sekarang": "skrg", "banget": "bgt", "makan": "mkn",
    "minum": "mnm", "olahraga": "or", "badan": "bdn", "berat": "brt",
}

PENGISI = ("dong", "nih", "ya", "sih", "deh")


def _rng(teks: str) -> random.Random:
    return random.Random(f"{BENIH}:{teks}")


def salah_ketik(teks: str) -> str:
    kata = teks.split()
    panjang = [i for i, k in enumerate(kata) if len(k) >= 5]
    if not panjang:
        return teks
    r = _rng(teks)
    i = r.choice(panjang)
    huruf = list(kata[i])
    j = r.randrange(len(huruf) - 1)
    huruf[j], huruf[j + 1] = huruf[j + 1], huruf[j]
    kata[i] = "".join(huruf)
    return " ".join(kata)


def spasi_hilang(teks: str) -> str:
    kata = teks.split()
    if len(kata) < 2:
        return teks
    i = _rng(teks).randrange(len(kata) - 1)
    kata[i : i + 2] = [kata[i] + kata[i + 1]]
    return " ".join(kata)


def huruf_besar(teks: str) -> str:
    return teks.upper()


def kata_pengisi(teks: str) -> str:
    return f"{teks} {_rng(teks).choice(PENGISI)}"


def singkatan(teks: str) -> str:
    def ganti(m: re.Match) -> str:
        return SINGKATAN.get(m.group(0).lower(), m.group(0))

    return re.sub(r"[A-Za-z]+", ganti, teks)


GANGGUAN: dict[str, callable] = {
    "salah ketik": salah_ketik,
    "spasi hilang": spasi_hilang,
    "huruf besar": huruf_besar,
    "kata pengisi": kata_pengisi,
    "singkatan": singkatan,
}
