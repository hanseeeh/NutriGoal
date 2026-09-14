"""Bangun kamus_slang.csv dari Kamus Alay (Salsabila et al. 2018).
Dedup slang->formal (formal tersering), buang key rawan. Jalankan:
python scripts\\build_kamus_slang.py
Sumber: github.com/nasalsabila/kamus-alay (colloquial-indonesian-lexicon)."""

import collections
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data/raw/kamus_alay.csv"
OUT = ROOT / "data/processed/kamus_slang.csv"

MIN_PANJANG = 3                       # key <=2 huruf ("yg","gw") ambigu -> buang
KEY_VALID = re.compile(r"^[a-z]+$")   # huruf saja (buang "ala2", "kata2nyaaa")
BLOCKLIST = {"pala", "walik"}         # tabrakan merusak nama makanan (pala=biji pala)


def main() -> None:
    if not SRC.exists():
        raise SystemExit(f"File mentah tak ada: {SRC}. Unduh dulu (lihat scripts/README.md).")
    rows = list(csv.DictReader(open(SRC, encoding="utf-8")))
    pasangan = collections.Counter()
    for r in rows:
        s = (r.get("slang") or "").strip().lower()
        f = (r.get("formal") or "").strip().lower()
        if s and f and s != f:
            pasangan[(s, f)] += 1

    terbaik: dict[str, str] = {}       # slang -> formal tersering
    for (s, f), _ in pasangan.most_common():
        if s in terbaik:
            continue
        if len(s) < MIN_PANJANG or not KEY_VALID.match(s) or s in BLOCKLIST:
            continue
        terbaik[s] = f

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as fo:
        w = csv.writer(fo)
        w.writerow(["slang", "formal"])
        w.writerows(sorted(terbaik.items()))

    print(f"Kamus Alay {len(rows)} baris -> kamus_slang.csv: {len(terbaik)} slang unik")


if __name__ == "__main__":
    main()
