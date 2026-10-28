"""Unit test batas cakupan: hanya dewasa sehat dihitung; sisanya rujuk dokter."""

import pytest

from app.core.models import Aktivitas, Gender, ProfilPengguna
from app.rule_engine.eligibility import hitung_bmi, periksa_kelayakan


def test_hitung_bmi():
    assert hitung_bmi(70, 175) == pytest.approx(22.86, abs=0.05)


@pytest.mark.parametrize("umur,berat,tinggi,layak,kategori", [
    (25, 70, 175, True, "dewasa_sehat"),
    (30, 80, 175, True, "dewasa_sehat"),    # overweight BMI 26,1 -> TETAP dilayani
    (15, 55, 165, False, "anak_remaja"),
    (65, 70, 170, False, "lansia"),
    (25, 50, 175, False, "underweight"),    # BMI 16,3
    (30, 95, 170, False, "obesitas"),       # BMI 32,9
])
def test_periksa_kelayakan(umur, berat, tinggi, layak, kategori):
    h = periksa_kelayakan(umur, berat, tinggi)
    assert h.layak is layak
    assert h.kategori == kategori


def test_anak_remaja_rujuk_dokter(sesi):
    sesi.set_profil(ProfilPengguna(nama="Adi", gender=Gender.PRIA, umur=15, tinggi=165,
                                   berat=55, target_berat=52, aktivitas=Aktivitas.SEDANG))
    assert sesi.perlu_dokter is True
    assert sesi.target is None
    assert "dokter" in sesi.sambutan()[0].lower()
    assert "dokter" in sesi.pesan("gua abis makan nasi").lower()


def test_obesitas_rujuk_dokter(sesi):
    sesi.set_profil(ProfilPengguna(gender=Gender.PRIA, umur=30, tinggi=170, berat=95,
                                   target_berat=80, aktivitas=Aktivitas.SEDANG))
    assert sesi.perlu_dokter is True
    assert sesi.target is None


def test_overweight_tetap_dihitung(sesi):
    sesi.set_profil(ProfilPengguna(gender=Gender.PRIA, umur=30, tinggi=175, berat=80,
                                   target_berat=72, aktivitas=Aktivitas.SEDANG))
    assert sesi.perlu_dokter is False
    assert sesi.target is not None
