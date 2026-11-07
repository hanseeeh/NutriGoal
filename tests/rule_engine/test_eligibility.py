"""Unit test batas cakupan: hanya dewasa sehat dihitung; sisanya rujuk dokter."""

from datetime import date

import pytest

from app.core.models import Aktivitas, Gender, ProfilPengguna
from app.rule_engine.eligibility import hitung_bmi, hitung_umur, periksa_kelayakan


@pytest.mark.parametrize("lahir,kini,umur", [
    ((2000, 6, 15), (2026, 6, 15), 26),
    ((2000, 6, 15), (2026, 6, 14), 25),
    ((2000, 6, 15), (2026, 6, 16), 26),
    ((2000, 1, 1), (2026, 12, 31), 26),
    ((2000, 12, 31), (2026, 1, 1), 25),
    ((2008, 11, 7), (2026, 11, 7), 18),
    ((2008, 11, 8), (2026, 11, 7), 17),
    ((2004, 2, 29), (2026, 2, 28), 21),
    ((2004, 2, 29), (2026, 3, 1), 22),
])
def test_hitung_umur(lahir, kini, umur):
    assert hitung_umur(date(*lahir), date(*kini)) == umur


def test_umur_ikut_bertambah_seiring_waktu():
    lahir = date(1966, 5, 10)
    assert hitung_umur(lahir, date(2026, 5, 9)) == 59
    assert hitung_umur(lahir, date(2026, 5, 10)) == 60
    assert periksa_kelayakan(hitung_umur(lahir, date(2026, 5, 9))).layak is True
    assert periksa_kelayakan(hitung_umur(lahir, date(2026, 5, 10))).layak is False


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


@pytest.mark.parametrize("umur,layak,kategori", [
    (25, True, "umur_layak"),
    (18, True, "umur_layak"),
    (59, True, "umur_layak"),
    (17, False, "anak_remaja"),
    (60, False, "lansia"),
])
def test_periksa_kelayakan_umur_saja(umur, layak, kategori):
    h = periksa_kelayakan(umur)
    assert h.layak is layak
    assert h.kategori == kategori
    assert h.bmi is None


def test_umur_saja_tidak_menyimpulkan_bmi():
    kurus = periksa_kelayakan(25)
    lengkap = periksa_kelayakan(25, 50, 175)
    assert kurus.layak is True
    assert lengkap.layak is False
    assert lengkap.kategori == "underweight"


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


@pytest.mark.parametrize("umur", [17, 60, 75])
def test_semua_pintu_tertutup_untuk_umur_terlarang(sesi, umur):
    sesi.set_profil(ProfilPengguna(nama="Uji", gender=Gender.PRIA, umur=umur,
                                   tinggi=170, berat=65, target_berat=62,
                                   aktivitas=Aktivitas.SEDANG))
    assert sesi.perlu_dokter is True
    assert sesi.target is None
    assert "dokter" in sesi.sambutan()[0].lower()
    assert "dokter" in sesi.sambutan_cepat()[0].lower()
    assert "dokter" in sesi.saran_makanan().lower()
    for teks in ("gua abis makan nasi goreng 1 porsi", "tadi lari 30 menit",
                 "berapa kalori nasi padang", "buatkan meal plan dong",
                 "cek progress gua", "makan apa untuk sisa kaloriku"):
        assert "dokter" in sesi.pesan(teks).lower(), teks


@pytest.mark.parametrize("umur", [18, 30, 59])
def test_umur_perbatasan_tetap_dilayani(sesi, umur):
    sesi.set_profil(ProfilPengguna(nama="Uji", gender=Gender.PRIA, umur=umur,
                                   tinggi=170, berat=65, target_berat=62,
                                   aktivitas=Aktivitas.SEDANG))
    assert sesi.perlu_dokter is False
    assert sesi.target is not None
    assert "dokter" not in sesi.sambutan()[0].lower()


def test_overweight_tetap_dihitung(sesi):
    sesi.set_profil(ProfilPengguna(gender=Gender.PRIA, umur=30, tinggi=175, berat=80,
                                   target_berat=72, aktivitas=Aktivitas.SEDANG))
    assert sesi.perlu_dokter is False
    assert sesi.target is not None
