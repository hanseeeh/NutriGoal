"""Pemeriksaan hasil recat.py — mencari kemungkinan salah kategori dan
menyiapkan sampel untuk dinilai ahli gizi.

Tiga pekerjaan:
  1. Menyorot entri dengan frasa RAWAN (mudah tertukar akibat kata kunci),
     mis. "kacang panjang", "susu kedelai", "air kelapa" — lalu mencetak
     kategori asal dan kategori barunya untuk dinilai manusia.
  2. Mengambil 30 entri acak dari SETIAP kategori (termasuk yang tak diubah)
     dengan seed tetap, ditulis ke sampel_periksa.csv.
  3. Mencetak 30 kata tersering pada entri yang MASIH "lain", untuk melihat
     apakah ada kelompok yang layak dijadikan kategori baru.

Jalankan: python scripts\\audit.py   (setelah recat.py)
"""

from __future__ import annotations

import csv
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REVIEW_DIR = ROOT / "data/review"          # artefak pemeriksaan, bukan data produksi
SRC = REVIEW_DIR / "food_db_recat.csv"
OUT_SAMPEL = REVIEW_DIR / "sampel_periksa.csv"

SEED = 42          # tetap, supaya hasil bisa diulang & dilaporkan di skripsi
N_SAMPEL = 30

# Frasa yang secara historis sering tertukar oleh pencocokan kata kunci.
FRASA_RAWAN = [
    "kacang panjang", "susu kedelai", "daun bawang", "air kelapa",
    "santan kelapa", "telur asin", "buah merah", "kembang kol",
    "jantung pisang", "nasi goreng", "daun kecipir", "teh hijau",
    "kacang goyang", "es krim", "bumbu rawon", "keripik melinjo",
]


def muat() -> list[dict]:
    if not SRC.exists():
        raise SystemExit(f"File tak ada: {SRC}. Jalankan scripts/recat.py dulu.")
    return list(csv.DictReader(open(SRC, encoding="utf-8")))


def cek_frasa_rawan(rows: list[dict]) -> None:
    print("=" * 72)
    print("1. ENTRI DENGAN FRASA RAWAN  (nilai sendiri apakah kategorinya tepat)")
    print("=" * 72)
    for frasa in FRASA_RAWAN:
        rx = re.compile(r"\b" + re.escape(frasa) + r"\b")
        hit = [r for r in rows if rx.search(r["nama"].lower())]
        if not hit:
            continue
        print(f"\n[{frasa}]  {len(hit)} entri")
        for r in hit[:8]:
            tanda = "->" if r["kategori"] != r["kategori_asal"] else "  "
            print(f"   {tanda} {r['nama'][:46]:<48} "
                  f"{r['kategori_asal']:<16} -> {r['kategori']}")
        if len(hit) > 8:
            print(f"      ... dan {len(hit) - 8} entri lain")


def sampel_per_kategori(rows: list[dict]) -> None:
    per_kat: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        per_kat[r["kategori"]].append(r)

    rnd = random.Random(SEED)
    baris = []
    for kat in sorted(per_kat):
        isi = per_kat[kat]
        ambil = rnd.sample(isi, min(N_SAMPEL, len(isi)))
        for r in ambil:
            baris.append({
                "kategori": kat, "bentuk": r.get("bentuk", ""), "nama": r["nama"],
                "kategori_asal": r["kategori_asal"], "sumber": r["sumber"],
                "benar": "", "kategori_seharusnya": "", "catatan": "",
            })

    with open(OUT_SAMPEL, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["kategori", "bentuk", "nama",
                                          "kategori_asal", "sumber", "benar",
                                          "kategori_seharusnya", "catatan"])
        w.writeheader()
        w.writerows(baris)

    print("\n" + "=" * 72)
    print(f"2. SAMPEL PEMERIKSAAN  (seed={SEED}, maks {N_SAMPEL}/kategori)")
    print("=" * 72)
    for kat in sorted(per_kat):
        n = min(N_SAMPEL, len(per_kat[kat]))
        print(f"   {kat:<20} {n:>3} sampel  (dari {len(per_kat[kat])} entri)")
    print(f"\n   -> ditulis ke {OUT_SAMPEL.name} ({len(baris)} baris)")


def kata_tersering_lain(rows: list[dict]) -> None:
    lain = [r for r in rows if r["kategori"] == "lain"]
    w = Counter()
    for r in lain:
        for t in re.findall(r"[a-z]+", r["nama"].lower()):
            if len(t) > 2:                      # buang token sangat pendek
                w[t] += 1

    print("\n" + "=" * 72)
    print(f"3. 30 KATA TERSERING PADA ENTRI YANG MASIH 'lain'  ({len(lain)} entri)")
    print("=" * 72)
    for i, (t, c) in enumerate(w.most_common(30), 1):
        print(f"   {i:>2}. {t:<18} {c}")


def main() -> None:
    rows = muat()
    cek_frasa_rawan(rows)
    sampel_per_kategori(rows)
    kata_tersering_lain(rows)


if __name__ == "__main__":
    main()
