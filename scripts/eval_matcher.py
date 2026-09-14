"""Evaluasi Food Matcher (semantic search): akurasi deteksi + relevansi top-1.

- Query makanan valid (slang/typo/parafrase) -> HARUS ketemu & relevan.
- Query non-makanan/asing -> HARUS ditolak (< ambang 0,88).
Jalankan: python scripts\\eval_matcher.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.models import StatusMatch
from app.food_matcher.matcher import FoodMatcher

# (query, harus_ketemu, kata_kunci_relevansi)
VALID = [
    ("nasgor", "goreng"), ("ayam goreng", "goreng"), ("ayam bakar", "ayam"),
    ("bakso", "bakso"), ("mie ayam", "mie"), ("sate ayam", "sate"),
    ("soto ayam", "soto"), ("rendang", "rendang"), ("gado gado", "gado"),
    ("tempe goreng", "tempe"), ("tahu goreng", "tahu"), ("es teh manis", "teh"),
]
ASING = ["sushi salmon roll", "pizza pepperoni", "hamburger keju",
         "mobil sport merah", "laptop gaming", "meja kayu jati"]


def main() -> None:
    m = FoodMatcher()
    benar_deteksi = 0
    total = len(VALID) + len(ASING)
    ketemu_valid, relevan = 0, 0

    print("=== Query VALID (harus ketemu & relevan) ===")
    print(f"{'query':<18}{'match':<28}{'skor':>6}  relevan")
    for q, kunci in VALID:
        h = m.cari(q)
        ketemu = h.status in (StatusMatch.KETEMU, StatusMatch.KOMPOSIT)
        nama = h.makanan.nama if h.makanan else (h.query if ketemu else "-")
        rel = ketemu and kunci in nama
        benar_deteksi += ketemu           # valid: benar bila ketemu
        ketemu_valid += ketemu
        relevan += rel
        skor = h.skor if h.skor is not None else 0.0
        print(f"{q:<18}{nama[:27]:<28}{skor:>6.3f}  {'ya' if rel else 'TIDAK'}")

    print("\n=== Query ASING/non-makanan (harus ditolak) ===")
    for q in ASING:
        h = m.cari(q)
        ditolak = h.status == StatusMatch.TIDAK_KETEMU
        benar_deteksi += ditolak          # asing: benar bila ditolak
        skor = h.skor if h.skor is not None else 0.0
        print(f"{q:<24}{'DITOLAK' if ditolak else 'lolos (salah)':<16}{skor:>6.3f}")

    print("\n=== RINGKASAN ===")
    print(f"Akurasi deteksi (ketemu/tolak benar) : {benar_deteksi}/{total} = {benar_deteksi/total*100:.1f}%")
    if ketemu_valid:
        print(f"Relevansi top-1 (dari yg ketemu)     : {relevan}/{ketemu_valid} = {relevan/ketemu_valid*100:.1f}%")
    print("Ambang (threshold): 0,88")


if __name__ == "__main__":
    main()
