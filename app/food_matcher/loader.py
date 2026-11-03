from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
from app.core.models import Makanan, Olahraga

DIR_DATA = Path(__file__).resolve().parents[2] / "data" / "processed"
PATH_CSV_DEFAULT = DIR_DATA / "food_db.csv"
PATH_CSV_DUMMY = DIR_DATA / "food_dummy.csv"
PATH_MET_DEFAULT = DIR_DATA / "met.csv"
KOLOM_WAJIB = ["nama", "kalori", "protein_g", "lemak_g", "karbo_g"]

def _parse_alergen(nilai) -> list[str]:
    if pd.isna(nilai) or not str(nilai).strip():
        return []
    return [t.strip().lower() for t in re.split(r"[;,]", str(nilai)) if t.strip()]

PORSI_BAKU = 100.0
_TOKEN_NAMA = re.compile(r"[a-z0-9]+")

def _gizi(m: Makanan) -> tuple[float, float, float, float]:
    return (m.kalori, m.protein_g, m.lemak_g, m.karbo_g)

def _token_nama(nama: str) -> frozenset[str]:
    return frozenset(_TOKEN_NAMA.findall(nama.lower()))

def _samakan_porsi(daftar: list[Makanan]) -> list[Makanan]:
    rujukan: dict[tuple, list[Makanan]] = {}
    for m in daftar:
        if m.porsi_gram != PORSI_BAKU:
            rujukan.setdefault(_gizi(m), []).append(m)
    if not rujukan:
        return daftar
    for m in daftar:
        if m.porsi_gram != PORSI_BAKU:
            continue
        kata = _token_nama(m.nama)
        for acuan in rujukan.get(_gizi(m), ()):
            lain = _token_nama(acuan.nama)
            if kata <= lain or lain <= kata:
                m.porsi_gram = acuan.porsi_gram
                break
    return daftar

def muat_makanan(path_csv: Path | str = PATH_CSV_DEFAULT) -> list[Makanan]:
    df = pd.read_csv(path_csv)
    kurang = [k for k in KOLOM_WAJIB if k not in df.columns]
    if kurang:
        raise ValueError(f"Kolom wajib hilang di CSV: {kurang}")
    ada_alergen = "alergen" in df.columns
    ada_sumber = "sumber" in df.columns
    ada_porsi = "porsi_gram" in df.columns
    ada_kategori = "kategori" in df.columns
    ada_bentuk = "bentuk" in df.columns
    return _samakan_porsi([
        Makanan(
            nama=str(row["nama"]).strip().lower(),
            kalori=float(row["kalori"]), protein_g=float(row["protein_g"]),
            lemak_g=float(row["lemak_g"]), karbo_g=float(row["karbo_g"]),
            alergen=_parse_alergen(row["alergen"]) if ada_alergen else [],
            sumber=str(row["sumber"]).strip().lower() if ada_sumber else "",
            porsi_gram=float(row["porsi_gram"]) if ada_porsi and str(row["porsi_gram"]).strip() else 100.0,
            kategori=str(row["kategori"]).strip().lower() if ada_kategori else "",
            bentuk=str(row["bentuk"]).strip().lower() if ada_bentuk else "",
        )
        for _, row in df.iterrows()
    ])

def muat_olahraga(path_csv: Path | str = PATH_MET_DEFAULT) -> list[Olahraga]:
    df = pd.read_csv(path_csv, dtype={"kode": str})
    kurang = [k for k in ("kode", "met") if k not in df.columns]
    if kurang:
        raise ValueError(f"Kolom wajib hilang di CSV MET: {kurang}")
    ada_kat = "kategori" in df.columns
    ada_desk = "deskripsi" in df.columns
    return [
        Olahraga(
            kode=str(row["kode"]).strip(),
            met=float(row["met"]),
            kategori=str(row["kategori"]).strip().lower() if ada_kat else "",
            deskripsi=str(row["deskripsi"]).strip().lower() if ada_desk else "",
        )
        for _, row in df.iterrows()
    ]
