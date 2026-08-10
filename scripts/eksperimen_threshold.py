"""Eksperimen kalibrasi threshold semantic search. Hasil: docs/eksperimen_threshold.md."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.food_matcher.matcher import FoodMatcher

matcher = FoodMatcher(threshold=0.0)  # 0.0 -> tampilkan semua skor mentah

KASUS_UJI = [
    ("ayam goreng", "VALID"), ("nasi yang digoreng", "VALID"),
    ("ayam yang dibakar", "VALID"), ("es teh manis", "VALID"), ("pisang", "VALID"),
    ("sushi salmon roll", "ASING"), ("pizza pepperoni", "ASING"), ("hamburger keju", "ASING"),
    ("mobil sport merah", "BUKAN MAKANAN"), ("laptop gaming", "BUKAN MAKANAN"),
]


def main() -> None:
    print(f"{'query':<24}{'skor':>7}  {'match':<18}  harapan")
    print("-" * 70)
    valid, asing = [], []
    for query, kategori in KASUS_UJI:
        h = matcher.cari(query)
        nama = h.makanan.nama if h.makanan else "-"
        print(f"{query:<24}{h.skor:>7.3f}  {nama:<18}  {kategori}")
        (valid if kategori == "VALID" else asing).append(h.skor)
    print("-" * 70)
    print(f"VALID terendah {min(valid):.3f} | ASING tertinggi {max(asing):.3f} "
          f"| threshold tengah {(min(valid) + max(asing)) / 2:.3f}")


if __name__ == "__main__":
    main()
