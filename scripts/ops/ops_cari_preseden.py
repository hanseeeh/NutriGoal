"""Cari preseden label di data latih untuk ujaran yang ragu saat dianotasi.

Label himpunan uji harus mengikuti aturan yang sama dengan data latih. Kalau
berbeda, yang terukur bukan kesalahan model melainkan ketidakkonsistenan
anotator.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LATIH = ROOT / "data/nlu/dataset.jsonl"


def muat(jalur: Path) -> list[dict]:
    if not jalur.exists():
        raise SystemExit(f"File tak ada: {jalur}")
    return [json.loads(l) for l in
            jalur.read_text(encoding="utf-8").splitlines() if l.strip()]


def main() -> None:
    p = argparse.ArgumentParser(
        description="Cari kalimat latih yang memuat kata tertentu.")
    p.add_argument("kata", nargs="+", help="kata yang dicari")
    p.add_argument("--semua", action="store_true",
                   help="ikutkan varian augmentasi")
    a = p.parse_args()

    cari = " ".join(a.kata).lower()
    baris = [r for r in muat(LATIH) if a.semua or not r.get("aug")]
    hit = [r for r in baris if cari in r["text"].lower()]

    if not hit:
        print(f"Tidak ada kalimat latih yang memuat {cari!r}.")
        print("Pertimbangkan fallback, atau coba kata lain.")
        return

    jumlah = Counter(r["intent"] for r in hit)
    print(f"{len(hit)} kalimat latih memuat {cari!r}:\n")
    for r in sorted(hit, key=lambda r: r["intent"]):
        print(f"  {r['intent']:<16} {r['text']}")
    print(f"\nSebaran: " + ", ".join(
        f"{k} ({n})" for k, n in jumlah.most_common()))
    if len(jumlah) == 1:
        print("Hanya satu label. Ikuti itu.")
    else:
        print("Lebih dari satu label: lihat kalimat yang paling mirip.")


if __name__ == "__main__":
    main()
