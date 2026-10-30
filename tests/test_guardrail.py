"""
Unit test guardrail dua arah (cutting & bulking).

Menguji: batas aman diterima, batas ekstrem ditolak, dan rentang aman
yang dikembalikan benar.
"""

import pytest

from app.core.models import Aktivitas, Gender, Goal, Profile
from app.rule_engine.guardrail import periksa_asupan

TOL = 0.1


@pytest.fixture
def pria_sedang() -> Profile:
    # BMR = 1673.75 ; TDEE = 2594.3125
    return Profile(Gender.PRIA, 25, 175, 70, Aktivitas.SEDANG)


@pytest.fixture
def wanita_ringan() -> Profile:
    # BMR = 1289 ; TDEE = 1772.375 ; batas bulking = 2672.375
    return Profile(Gender.WANITA, 30, 160, 60, Aktivitas.RINGAN)


# ---------------------------------------------------------------- Cutting

def test_cutting_di_bawah_bmr_ditolak(pria_sedang):
    # 1500 < BMR 1673.75 -> defisit ekstrem, harus ditolak.
    hasil = periksa_asupan(pria_sedang, Goal.CUTTING, 1500)
    assert hasil.aman is False
    assert hasil.batas_bawah == pytest.approx(1673.75, abs=TOL)


def test_cutting_tepat_di_bmr_aman(pria_sedang):
    # Tepat di BMR (bukan di bawah) -> masih aman. Guardrail membandingkan
    # terhadap BMR yang sudah dibulatkan (1673.8), jadi pakai nilai itu.
    hasil = periksa_asupan(pria_sedang, Goal.CUTTING, 1673.8)
    assert hasil.aman is True


def test_cutting_normal_aman(pria_sedang):
    # 2000 kkal, di antara BMR dan TDEE -> aman.
    hasil = periksa_asupan(pria_sedang, Goal.CUTTING, 2000)
    assert hasil.aman is True


# ---------------------------------------------------------------- Bulking

def test_bulking_surplus_ekstrem_ditolak(wanita_ringan):
    # 3000 > TDEE+900 (2672.375) -> surplus ekstrem, harus ditolak.
    hasil = periksa_asupan(wanita_ringan, Goal.BULKING, 3000)
    assert hasil.aman is False
    assert hasil.batas_atas == pytest.approx(2672.375, abs=TOL)


def test_bulking_tepat_di_batas_aman(wanita_ringan):
    # Tepat di TDEE+900 (bukan di atas) -> masih aman.
    hasil = periksa_asupan(wanita_ringan, Goal.BULKING, 2672.375)
    assert hasil.aman is True


def test_bulking_normal_aman(wanita_ringan):
    # 2100 kkal, sedikit di atas TDEE tapi jauh dari batas -> aman.
    hasil = periksa_asupan(wanita_ringan, Goal.BULKING, 2100)
    assert hasil.aman is True


# ---------------------------------------------------------------- Isi pesan

def test_alasan_selalu_terisi(pria_sedang):
    # LLM butuh 'alasan' untuk merangkai kalimat -> tidak boleh kosong.
    aman = periksa_asupan(pria_sedang, Goal.CUTTING, 2000)
    ditolak = periksa_asupan(pria_sedang, Goal.CUTTING, 1000)
    assert aman.alasan.strip() != ""
    assert ditolak.alasan.strip() != ""


def test_cutting_surplus_ekstrem_juga_ditegur(pria_sedang):
    hasil = periksa_asupan(pria_sedang, Goal.CUTTING, 4346)
    assert hasil.aman is False
    assert "ekstrem" in hasil.alasan.lower()


def test_bulking_di_bawah_bmr_juga_ditegur(wanita_ringan):
    hasil = periksa_asupan(wanita_ringan, Goal.BULKING, 900)
    assert hasil.aman is False
    assert "bmr" in hasil.alasan.lower()
