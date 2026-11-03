"""Unit test takaran rumah tangga: satuan yang disebut pengguna diubah ke gram
sebelum kalorinya dihitung."""

import csv

import pytest

from app.core.models import Aktivitas, Gender, ProfilPengguna
from app.food_matcher.matcher import FoodMatcher
from app.food_matcher.porsi import (PATH_SATUAN, TABEL, gram_satuan,
                                    gram_takaran, satuan_dikenal)
from app.nlu.entity import KATA_PORSI, SATUAN_ALIAS
from app.orchestrator.session import Sesi


@pytest.fixture(scope="module")
def matcher_asli() -> FoodMatcher:
    return FoodMatcher()


def _sesi(matcher_asli) -> Sesi:
    s = Sesi(matcher_asli, pakai_llm=False)
    s.set_profil(ProfilPengguna(nama="Uji", gender=Gender.PRIA, umur=25, tinggi=175,
                                berat=70, target_berat=65, aktivitas=Aktivitas.SEDANG))
    return s


# ---------------------------------------------------------------- Tabel takaran
def test_tabel_terbaca():
    assert TABEL
    assert "lembar" in TABEL and "butir" in TABEL and "potong" in TABEL


def test_setiap_satuan_di_nlu_punya_gram():
    """Satuan yang dikenali NLU tapi tidak ada di tabel akan jatuh ke porsi_gram
    bawaan, jadi takarannya diam-diam salah."""
    dikenal = satuan_dikenal()
    tanpa_gram = [k for k in KATA_PORSI
                  if SATUAN_ALIAS.get(k, k) not in dikenal]
    assert tanpa_gram == []


def test_gram_wajar():
    with open(PATH_SATUAN, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            gram = float(r["gram"])
            assert 1.0 <= gram <= 500.0, r


def test_pola_lebih_khusus_menang():
    assert gram_satuan("potong", "tempe kedelai") == 25.0
    assert gram_satuan("potong", "ayam goreng") == 50.0
    assert gram_satuan("potong", "makanan tak dikenal") == 50.0


def test_satuan_tak_dikenal_pakai_porsi_bawaan():
    assert gram_takaran(2, "gayung", "nasi", 150.0) == 300.0
    assert gram_takaran(2, None, "nasi", 150.0) == 300.0


def test_gram_eksplisit_tidak_dikali():
    assert gram_takaran(250, "gram", "nasi", 100.0) == 250.0
    assert gram_takaran(250, "g", "nasi", 100.0) == 250.0


def test_porsi_memakai_porsi_gram_makanan():
    assert gram_takaran(1, "porsi", "sate ayam", 120.0) == 120.0
    assert gram_takaran(2, "porsi", "sate ayam", 120.0) == 240.0


def test_tusuk_sate_sejalan_dengan_porsi_kurasi():
    """Entri kurasi menyebut satu porsi sate ayam 120 g, kira-kira sepuluh
    tusuk; kalau tabel satuan tidak sejalan, dua jalur memberi angka berbeda
    untuk makanan yang sama."""
    assert gram_takaran(10, "tusuk", "sate ayam", 120.0) == pytest.approx(120.0)


# ---------------------------------------------------------------- Ujung ke ujung
def test_roti_per_lembar_bukan_per_100_gram(matcher_asli):
    """Dua lembar roti dulu dihitung 2 x 100 g, sehingga 496 kkal untuk roti
    yang sebenarnya sekitar 124 kkal."""
    s = _sesi(matcher_asli)
    s.pesan("makan roti putih 2 lembar")
    nama, kalori = s._catatan_hari[-1]
    assert nama == "roti putih"
    assert kalori == pytest.approx(124, abs=15)


def test_nasi_per_piring(matcher_asli):
    s = _sesi(matcher_asli)
    s.pesan("makan nasi 1 piring")
    assert s._catatan_hari[-1][1] == pytest.approx(360, abs=30)


def test_berat_eksplisit_dihormati(matcher_asli):
    s = _sesi(matcher_asli)
    s.pesan("makan nasi 250 gram")
    assert s._catatan_hari[-1][1] == pytest.approx(450, abs=30)


def test_tanpa_satuan_tetap_satu_porsi(matcher_asli):
    s = _sesi(matcher_asli)
    s.pesan("makan nasi goreng")
    assert s._catatan_hari[-1][1] > 0


def test_satuan_ikut_saat_klarifikasi(matcher_asli):
    """Satuan harus diingat bersama jumlahnya; kalau hilang saat bertanya,
    jawabannya tercatat sebagai porsi penuh."""
    s = _sesi(matcher_asli)
    s._klarifikasi_makanan = (True, 2.0, "lembar", [])
    s.pesan("roti putih")
    assert s._catatan_hari[-1][1] == pytest.approx(124, abs=15)


def test_multi_makanan_bawa_satuan_masing_masing(matcher_asli):
    s = _sesi(matcher_asli)
    s.pesan("makan roti putih 2 lembar dan nasi 1 piring")
    tercatat = dict(s._catatan_hari)
    assert tercatat["roti putih"] == pytest.approx(124, abs=15)
    assert tercatat["nasi"] == pytest.approx(360, abs=30)
