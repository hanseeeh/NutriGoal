"""Perhitungan gizi (rule-based). Semua angka lahir di sini, bukan di LLM."""

from __future__ import annotations

from app.core.models import FAKTOR_AKTIVITAS, Gender, Goal, NutritionTarget, Profile

DEFISIT_CUTTING = 500        # kkal dikurangi dari TDEE
SURPLUS_BULKING = 350        # kkal ditambah ke TDEE
PROTEIN_CUTTING = 2.0        # g/kg berat badan
PROTEIN_BULKING = 1.8        # g/kg berat badan
PERSEN_LEMAK = 0.25          # 25% kalori target dari lemak
KKAL_PER_G_LEMAK = 9
KKAL_PER_G_KARBO = 4
KKAL_PER_G_PROTEIN = 4


def hitung_bmr(profile: Profile) -> float:
    """BMR Mifflin-St Jeor."""
    dasar = 10 * profile.berat + 6.25 * profile.tinggi - 5 * profile.umur
    return dasar + 5 if profile.gender == Gender.PRIA else dasar - 161


def hitung_tdee(profile: Profile) -> float:
    return hitung_bmr(profile) * FAKTOR_AKTIVITAS[profile.aktivitas]


def hitung_target_kalori(tdee: float, goal: Goal) -> float:
    return tdee - DEFISIT_CUTTING if goal == Goal.CUTTING else tdee + SURPLUS_BULKING


def hitung_target(profile: Profile, goal: Goal) -> NutritionTarget:
    """Profile + Goal -> target kalori & makro. Urutan makro: protein, lemak, karbo (sisa)."""
    bmr = hitung_bmr(profile)
    tdee = hitung_tdee(profile)
    target = hitung_target_kalori(tdee, goal)

    protein_g = (PROTEIN_CUTTING if goal == Goal.CUTTING else PROTEIN_BULKING) * profile.berat
    lemak_g = (PERSEN_LEMAK * target) / KKAL_PER_G_LEMAK
    sisa = target - protein_g * KKAL_PER_G_PROTEIN - lemak_g * KKAL_PER_G_LEMAK
    karbo_g = sisa / KKAL_PER_G_KARBO

    return NutritionTarget(
        bmr=round(bmr, 1), tdee=round(tdee, 1), target_kalori=round(target, 1),
        protein_g=round(protein_g, 1), lemak_g=round(lemak_g, 1),
        karbo_g=round(karbo_g, 1), goal=goal,
    )
