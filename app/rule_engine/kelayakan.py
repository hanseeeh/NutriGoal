# Kelayakan (Eligibility) Pengguna
# Rujuk dokter untuk pengguna di bawah 18 tahun, lansia, underweight, atau obesitas.

from __future__ import annotations
from dataclasses import dataclass

UMUR_DEWASA_MIN = 18     
UMUR_LANSIA = 60         
BMI_MIN = 18.5           
BMI_OBESITAS = 30.0      

@dataclass
class HasilKelayakan:
    layak: bool
    kategori: str = ""
    alasan: str = ""
    bmi: float | None = None


def hitung_bmi(berat_kg: float, tinggi_cm: float) -> float:
    m = tinggi_cm / 100.0
    return berat_kg / (m * m) if m > 0 else 0.0


def periksa_kelayakan(umur: int, berat_kg: float, tinggi_cm: float) -> HasilKelayakan:
    if umur < UMUR_DEWASA_MIN:
        return HasilKelayakan(False, "anak_remaja", "usia di bawah 18 tahun (masih dalam masa pertumbuhan)")

    if umur >= UMUR_LANSIA:
        return HasilKelayakan(False, "lansia", "usia 60 tahun ke atas (lansia)")

    bmi = hitung_bmi(berat_kg, tinggi_cm)
    if bmi < BMI_MIN:
        return HasilKelayakan(False, "underweight","berat badan tergolong kurang (underweight)", bmi=round(bmi, 1))
    
    if bmi >= BMI_OBESITAS:
        return HasilKelayakan(False, "obesitas", "berat badan tergolong obesitas", bmi=round(bmi, 1))
    
    return HasilKelayakan(True, "dewasa_sehat", "dewasa dengan berat dalam rentang sehat",
                          bmi=round(bmi, 1))