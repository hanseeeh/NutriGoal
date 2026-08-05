"""Estimasi waktu & progress berat (rule-based). Dasar: 1 kg lemak ~ 7700 kkal."""

from __future__ import annotations

from app.core.models import EstimasiWaktu, Goal, Progress
from app.rule_engine.calculator import DEFISIT_CUTTING, SURPLUS_BULKING

KKAL_PER_KG = 7700


def estimasi_waktu(berat: float, target_berat: float, goal: Goal) -> EstimasiWaktu:
    """Perkiraan lama mencapai target: laju/minggu = (perubahan harian x 7) / 7700."""
    selisih = abs(berat - target_berat)
    kalori_harian = DEFISIT_CUTTING if goal == Goal.CUTTING else SURPLUS_BULKING
    laju = (kalori_harian * 7) / KKAL_PER_KG

    if selisih == 0 or laju == 0:
        return EstimasiWaktu(selisih, round(laju, 2), 0.0, 0)
    minggu = selisih / laju
    return EstimasiWaktu(round(selisih, 1), round(laju, 2), round(minggu, 1), round(minggu * 7))


def estimasi_berat_sekarang(berat_awal: float, akumulasi_selisih_kkal: float) -> float:
    """Selisih kkal positif = defisit (berat turun), negatif = surplus (naik)."""
    return berat_awal - akumulasi_selisih_kkal / KKAL_PER_KG


def hitung_progress(berat_awal: float, target_berat: float,
                    akumulasi_selisih_kkal: float) -> Progress:
    sekarang = estimasi_berat_sekarang(berat_awal, akumulasi_selisih_kkal)
    total = abs(berat_awal - target_berat)
    persen = 100.0 if total == 0 else max(0.0, min(100.0, abs(berat_awal - sekarang) / total * 100))
    return Progress(
        berat_awal=round(berat_awal, 1),
        berat_estimasi_sekarang=round(sekarang, 2),
        target_berat=round(target_berat, 1),
        persen=round(persen, 1),
        sisa_kg=round(abs(sekarang - target_berat), 2),
    )