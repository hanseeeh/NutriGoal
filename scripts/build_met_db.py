import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SQL = ROOT / "data/raw/compendium_2011.sql"
OUT = ROOT / "data/processed/met.csv"

# category_id -> nama kategori (Indonesia).
KATEGORI_ID = {
    1: "bersepeda", 2: "latihan kebugaran", 3: "menari", 4: "memancing berburu",
    5: "aktivitas rumah", 6: "perbaikan rumah", 7: "tidak aktif", 8: "halaman kebun",
    9: "lain-lain", 10: "bermain musik", 11: "pekerjaan", 12: "lari",
    13: "perawatan diri", 14: "aktivitas seksual", 15: "olahraga", 16: "transportasi",
    17: "jalan kaki", 18: "aktivitas air", 19: "musim dingin", 20: "keagamaan",
    21: "relawan",
}

# ('01003',14.00,1,'Bicycling, mountain, uphill, vigorous')
BARIS_RE = re.compile(r"\('(\d+)',([\d.]+|NULL),(\d+),'((?:[^'\\]|\\.)*)'\)")

def main() -> None:
    if not SQL.exists():
        raise SystemExit(f"File mentah tak ada: {SQL}. Unduh dulu (lihat scripts/README.md).")
    teks = SQL.read_text(encoding="utf-8", errors="replace")
    rows, seen = [], set()
    for kode, met, kat, deskripsi in BARIS_RE.findall(teks):
        if met == "NULL":
            continue
        nilai = float(met)
        if nilai <= 0 or kode in seen:
            continue
        seen.add(kode)
        rows.append({
            "kode": kode,
            "met": nilai,
            "kategori": KATEGORI_ID.get(int(kat), "lain-lain"),
            "deskripsi": deskripsi.replace("\\'", "'").strip().lower(),
        })

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["kode", "met", "kategori", "deskripsi"])
        w.writeheader()
        w.writerows(rows)

    print(f"Compendium 2011 -> met.csv: {len(rows)} aktivitas")


if __name__ == "__main__":
    main()
