"""
Unit test rule engine.

Nilai harapan dihitung MANUAL (tangan) dari rumus brief, bukan disalin dari
output program. Ini penting: kalau rumus di kode salah, tes harus gagal.
"""

import pytest

from app.core.models import Aktivitas, Gender, Goal, Profile
from app.rule_engine.calculator import (
    hitung_bmr,
    hitung_target,
    hitung_target_kalori,
    hitung_tdee,
)

# Toleransi pembulatan 0.1 kkal/gram.
TOL = 0.1


@pytest.fixture
def pria_sedang() -> Profile:
    # Pria, 25 th, 175 cm, 70 kg, aktivitas sedang.
    return Profile(
        gender=Gender.PRIA,
        umur=25,
        tinggi=175,
        berat=70,
        aktivitas=Aktivitas.SEDANG,
    )


@pytest.fixture
def wanita_ringan() -> Profile:
    # Wanita, 30 th, 160 cm, 60 kg, aktivitas ringan.
    return Profile(
        gender=Gender.WANITA,
        umur=30,
        tinggi=160,
        berat=60,
        aktivitas=Aktivitas.RINGAN,
    )


# ---------------------------------------------------------------- BMR

def test_bmr_pria(pria_sedang):
    # 10*70 + 6.25*175 - 5*25 + 5 = 700 + 1093.75 - 125 + 5 = 1673.75
    assert hitung_bmr(pria_sedang) == pytest.approx(1673.75, abs=TOL)


def test_bmr_wanita(wanita_ringan):
    # 10*60 + 6.25*160 - 5*30 - 161 = 600 + 1000 - 150 - 161 = 1289
    assert hitung_bmr(wanita_ringan) == pytest.approx(1289.0, abs=TOL)


def test_bmr_pria_vs_wanita_selisih_166():
    # Dengan angka identik, BMR pria - wanita selalu = 5 - (-161) = 166.
    p = Profile(Gender.PRIA, 25, 170, 65, Aktivitas.SEDANG)
    w = Profile(Gender.WANITA, 25, 170, 65, Aktivitas.SEDANG)
    assert hitung_bmr(p) - hitung_bmr(w) == pytest.approx(166.0, abs=TOL)


# ---------------------------------------------------------------- TDEE

def test_tdee_sedang(pria_sedang):
    # 1673.75 * 1.55 = 2594.3125
    assert hitung_tdee(pria_sedang) == pytest.approx(2594.3125, abs=TOL)


def test_tdee_ringan(wanita_ringan):
    # 1289 * 1.375 = 1772.375
    assert hitung_tdee(wanita_ringan) == pytest.approx(1772.375, abs=TOL)


def test_faktor_aktivitas_berbeda():
    # Aktivitas lebih tinggi -> TDEE lebih tinggi.
    ringan = Profile(Gender.PRIA, 25, 175, 70, Aktivitas.RINGAN)
    berat = Profile(Gender.PRIA, 25, 175, 70, Aktivitas.BERAT)
    assert hitung_tdee(berat) > hitung_tdee(ringan)


def test_empat_tingkat_aktivitas_menaik():
    urut = [Aktivitas.SANGAT_RINGAN, Aktivitas.RINGAN,
            Aktivitas.SEDANG, Aktivitas.BERAT]
    tdee = [hitung_tdee(Profile(Gender.PRIA, 25, 175, 70, a)) for a in urut]
    assert tdee == sorted(tdee)
    assert len(set(tdee)) == 4


@pytest.mark.parametrize("aktivitas,faktor", [
    (Aktivitas.SANGAT_RINGAN, 1.2),
    (Aktivitas.RINGAN, 1.375),
    (Aktivitas.SEDANG, 1.55),
    (Aktivitas.BERAT, 1.725),
])
def test_faktor_aktivitas_sesuai_mifflin(aktivitas, faktor):
    p = Profile(Gender.PRIA, 25, 175, 70, aktivitas)
    assert hitung_tdee(p) == pytest.approx(hitung_bmr(p) * faktor, abs=TOL)


# ---------------------------------------------------------------- Target kalori

def test_target_cutting_defisit_500():
    assert hitung_target_kalori(2594.3125, Goal.CUTTING) == pytest.approx(
        2094.3125, abs=TOL
    )


def test_target_bulking_surplus_350():
    assert hitung_target_kalori(1772.375, Goal.BULKING) == pytest.approx(
        2122.375, abs=TOL
    )


# ---------------------------------------------------------------- Target lengkap + makro

def test_target_lengkap_cutting(pria_sedang):
    t = hitung_target(pria_sedang, Goal.CUTTING)

    assert t.bmr == pytest.approx(1673.75, abs=TOL)
    assert t.tdee == pytest.approx(2594.3125, abs=TOL)
    assert t.target_kalori == pytest.approx(2094.3125, abs=TOL)
    # Protein cutting = 2.0 g/kg * 70 = 140 g
    assert t.protein_g == pytest.approx(140.0, abs=TOL)
    # Lemak = 0.25 * 2094.3125 / 9 = 58.18 g
    assert t.lemak_g == pytest.approx(58.18, abs=TOL)
    # Karbo = (2094.3125 - 140*4 - 58.175*9) / 4 = 252.68 g
    assert t.karbo_g == pytest.approx(252.68, abs=TOL)
    assert t.goal == Goal.CUTTING


def test_target_lengkap_bulking(wanita_ringan):
    t = hitung_target(wanita_ringan, Goal.BULKING)

    assert t.bmr == pytest.approx(1289.0, abs=TOL)
    assert t.tdee == pytest.approx(1772.375, abs=TOL)
    assert t.target_kalori == pytest.approx(2122.375, abs=TOL)
    # Protein bulking = 1.8 g/kg * 60 = 108 g
    assert t.protein_g == pytest.approx(108.0, abs=TOL)
    # Lemak = 0.25 * 2122.375 / 9 = 58.95 g
    assert t.lemak_g == pytest.approx(58.95, abs=TOL)
    # Karbo = (2122.375 - 108*4 - 58.954*9) / 4 = 289.95 g
    assert t.karbo_g == pytest.approx(289.95, abs=TOL)
    assert t.goal == Goal.BULKING


def test_makro_konsisten_dengan_total_kalori(pria_sedang):
    """
    Jumlah kalori dari makro (protein*4 + lemak*9 + karbo*4) harus mendekati
    target_kalori. Ini uji integritas: tidak ada kalori yang 'bocor'.
    """
    t = hitung_target(pria_sedang, Goal.CUTTING)
    total_makro = t.protein_g * 4 + t.lemak_g * 9 + t.karbo_g * 4
    assert total_makro == pytest.approx(t.target_kalori, abs=2.0)


def test_protein_cutting_lebih_tinggi_dari_bulking():
    # Cutting 2.0 g/kg > bulking 1.8 g/kg untuk berat yang sama.
    p = Profile(Gender.PRIA, 25, 175, 70, Aktivitas.SEDANG)
    cutting = hitung_target(p, Goal.CUTTING)
    bulking = hitung_target(p, Goal.BULKING)
    assert cutting.protein_g > bulking.protein_g


# ---------------------------------------------------------------- Validasi input

@pytest.mark.parametrize(
    "umur,tinggi,berat",
    [
        (0, 175, 70),      # umur nol
        (200, 175, 70),    # umur mustahil
        (25, -5, 70),      # tinggi negatif
        (25, 175, 0),      # berat nol
    ],
)
def test_profile_tolak_angka_mustahil(umur, tinggi, berat):
    with pytest.raises(ValueError):
        Profile(Gender.PRIA, umur, tinggi, berat, Aktivitas.SEDANG)


def test_target_stay_sama_dengan_tdee():
    assert hitung_target_kalori(2594.3125, Goal.STAY) == pytest.approx(
        2594.3125, abs=TOL
    )


def test_target_lengkap_stay(pria_sedang):
    t = hitung_target(pria_sedang, Goal.STAY)

    assert t.tdee == pytest.approx(2594.3125, abs=TOL)
    assert t.target_kalori == pytest.approx(t.tdee, abs=TOL)
    # Protein stay = 1.6 g/kg * 70 = 112 g
    assert t.protein_g == pytest.approx(112.0, abs=TOL)
    assert t.goal == Goal.STAY


def test_target_stay_di_antara_cutting_dan_bulking(pria_sedang):
    cut = hitung_target(pria_sedang, Goal.CUTTING).target_kalori
    stay = hitung_target(pria_sedang, Goal.STAY).target_kalori
    bulk = hitung_target(pria_sedang, Goal.BULKING).target_kalori
    assert cut < stay < bulk
