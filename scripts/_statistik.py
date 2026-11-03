"""Selang kepercayaan untuk proporsi, dipakai bersama semua skrip evaluasi.

Angka tunggal seperti "akurasi 1,000" menyesatkan kalau n kecil: 55 dari 55
dan 550 dari 550 menghasilkan angka yang sama padahal bukti di belakangnya
jauh berbeda. Selang Wilson dipilih karena tetap sahih saat proporsinya
menyentuh 0 atau 1, keadaan yang justru sering muncul di sini.
"""

from __future__ import annotations

import math


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return 0.0, 0.0
    p, d = k / n, 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - m), min(1.0, c + m)


def selang(k: int, n: int) -> str:
    lo, hi = wilson(k, n)
    return f"95% CI [{lo * 100:.1f}% - {hi * 100:.1f}%]"


def tumpang_tindih(k1: int, n1: int, k2: int, n2: int) -> bool:
    a, b = wilson(k1, n1), wilson(k2, n2)
    return a[0] <= b[1] and b[0] <= a[1]
