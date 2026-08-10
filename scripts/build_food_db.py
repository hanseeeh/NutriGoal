"""Bangun food_db.csv dari TKPI (PDF) + dataset masakan (JSON). Semua per 100 g,
divalidasi cek energi Atwater. Jalankan: python scripts\\build_food_db.py"""

import csv
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pypdf import PdfReader

PDF = Path("data/raw/TKPI_2017.pdf")
JSON_RESEP = Path("data/raw/data_updated_sampai_1400.json")
OUT = Path("data/processed/food_db.csv")

NUM_RE = re.compile(r"^\d+(?:[.,]\d+)?$")


def _num(x) -> float:
    try:
        return float(str(x).replace(",", ".")) if x not in (None, "") else 0.0
    except (ValueError, TypeError):
        return 0.0


def _valid_energi(kalori, protein, lemak, karbo) -> bool:
    if kalori <= 0:
        return False
    return abs(protein * 4 + lemak * 9 + karbo * 4 - kalori) <= max(30, 0.25 * kalori)


# ---- Sumber 1: TKPI (PDF) -> bahan ----
SUMBER_TAHUN_RE = re.compile(r"[A-Z]{2,}-?\s*(?:19|20)\d{2}\b")
SUMBER_RE = re.compile(r"^[A-Z][A-Z0-9]*-?\d*$")


def _parse_baris_tkpi(isi: str):
    isi = isi.replace("\n", " ")
    m = SUMBER_TAHUN_RE.search(isi)  # kode sumber bertahun = pembatas nama|angka
    if m:
        nama, sisa = isi[:m.start()].strip(), isi[m.end():]
    else:
        tok = isi.split()
        idx = next((i for i, t in enumerate(tok) if NUM_RE.match(t)), None)
        if idx is None or idx < 1:
            return None
        nama_tok = tok[:idx]
        if nama_tok and SUMBER_RE.match(nama_tok[-1]):
            nama_tok = nama_tok[:-1]
        nama, sisa = " ".join(nama_tok), " ".join(tok[idx:])

    nama = re.sub(r"\s+,", ",", re.sub(r"\s+", " ", nama).strip().strip(",").strip())
    angka = [t for t in sisa.split() if NUM_RE.match(t)]
    if not nama or len(angka) < 5:
        return None
    e, p, l, k = (_num(angka[i]) for i in (1, 2, 3, 4))  # AIR, ENERGI, PROTEIN, LEMAK, KH
    if not _valid_energi(e, p, l, k):
        return None
    return {"nama": nama.lower(), "kalori": e, "protein_g": p, "lemak_g": l,
            "karbo_g": k, "alergen": "", "sumber": "tkpi"}


def ekstrak_tkpi() -> list[dict]:
    teks = "\n".join((p.extract_text() or "") for p in PdfReader(str(PDF)).pages)
    hasil, seen = [], set()
    for m in re.finditer(r"[A-Z]{2}\d{3}\s+(.+?)(?=[A-Z]{2}\d{3}\s|\Z)", teks, re.DOTALL):
        row = _parse_baris_tkpi(m.group(1))
        if row and row["nama"] not in seen:
            seen.add(row["nama"])
            hasil.append(row)
    return hasil


# ---- Sumber 2: JSON resep -> masakan jadi ----
ALERGEN_KATA = {
    "telur": "telur", "susu": "susu", "keju": "susu", "mentega": "susu",
    "udang": "udang", "kepiting": "udang", "cumi": "udang", "kerang": "udang",
    "kacang": "kacang", "ikan": "ikan", "teri": "ikan", "tuna": "ikan",
    "tahu": "kedelai", "tempe": "kedelai", "kedelai": "kedelai", "kecap": "kedelai",
    "terigu": "gluten", "gandum": "gluten", "roti": "gluten",
}


def _alergen(komposisi) -> str:
    tags = {tag for c in komposisi for kata, tag in ALERGEN_KATA.items()
            if kata in str(c.get("name_of_material", "")).lower()}
    return ";".join(sorted(tags))


def ekstrak_resep() -> list[dict]:
    data = json.load(open(JSON_RESEP, encoding="utf-8"))["data"]
    hasil, seen = [], set()
    for item in data:
        nama = re.sub(r"^\d+\s*[\).]\s*", "", str(item.get("title", "")).strip())
        nama = re.sub(r"\s+", " ", nama).strip().lower()
        komposisi = item.get("composition", []) or []
        berat = sum(_num(c.get("weight_in_grams")) for c in komposisi)
        if not nama or berat <= 0 or nama in seen:
            continue
        f = 100.0 / berat  # total -> per 100 g
        e, p, l, k = (_num(item.get(x)) * f for x in
                      ("total_calories", "total_protein", "total_fat", "total_carbohydrate"))
        if not _valid_energi(e, p, l, k):
            continue
        seen.add(nama)
        hasil.append({"nama": nama, "kalori": round(e, 1), "protein_g": round(p, 1),
                      "lemak_g": round(l, 1), "karbo_g": round(k, 1),
                      "alergen": _alergen(komposisi), "sumber": "masakan"})
    return hasil


def main() -> None:
    tkpi, masakan = ekstrak_tkpi(), ekstrak_resep()
    gabung = {r["nama"]: r for r in tkpi + masakan}  # nama sama -> masakan menang

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["nama", "kalori", "protein_g", "lemak_g", "karbo_g", "alergen", "sumber"])
        for r in gabung.values():
            w.writerow([r["nama"], r["kalori"], r["protein_g"], r["lemak_g"],
                        r["karbo_g"], r["alergen"], r["sumber"]])

    n_t = sum(1 for r in gabung.values() if r["sumber"] == "tkpi")
    print(f"TKPI {len(tkpi)} + Masakan {len(masakan)} -> food_db.csv: {len(gabung)} "
          f"(tkpi {n_t} + masakan {len(gabung) - n_t})")


if __name__ == "__main__":
    main()