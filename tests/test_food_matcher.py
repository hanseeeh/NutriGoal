"""
Unit test Food Matcher (Tahap 2).

Strategi:
  - Normalizer & loader diuji murni (tanpa model, cepat).
  - Logika percabangan matcher (komposit / ambigu / ketemu / tolak) diuji
    dengan EMBEDDER PALSU yang deterministik -> cepat & tidak butuh internet.
  - Kualitas semantic search MODEL ASLI diuji terpisah (test_semantic_asli.py),
    hanya jalan bila diminta, karena mengunduh model ±470MB.
"""

import math
import os

import pytest

from app.core.models import StatusMatch
from app.food_matcher.embedder import Embedder
from app.food_matcher.loader import PATH_CSV_DUMMY, muat_kamus_komposit, muat_makanan
from app.food_matcher.matcher import FoodMatcher, hitung_gizi_porsi
from app.food_matcher.normalizer import normalisasi

ALPHABET = "abcdefghijklmnopqrstuvwxyz "


class FakeEmbedder(Embedder):
    """
    Embedder deterministik berbasis 'bag of characters'.

    Teks identik -> vektor identik -> similarity 1.0. Teks dengan huruf yang
    tak muncul di makanan mana pun -> similarity mendekati 0. Cukup untuk
    menguji logika threshold & percabangan tanpa model berat.
    """

    def __init__(self) -> None:  # sengaja tidak panggil super (tanpa model)
        pass

    def embed(self, teks: list[str]) -> list[list[float]]:
        return [self._vec(t) for t in teks]

    @staticmethod
    def _vec(t: str) -> list[float]:
        v = [0.0] * len(ALPHABET)
        for ch in t.lower():
            i = ALPHABET.find(ch)
            if i >= 0:
                v[i] += 1.0
        norm = math.sqrt(sum(x * x for x in v)) or 1.0
        return [x / norm for x in v]


@pytest.fixture
def matcher() -> FoodMatcher:
    # data dummy kecil + embedder palsu -> cepat, terkontrol, tanpa unduh model.
    return FoodMatcher(path_csv=PATH_CSV_DUMMY, embedder=FakeEmbedder(), threshold=0.5)


# ---------------------------------------------------------------- Normalizer

def test_normalisasi_slang_nasgor():
    assert normalisasi("nasgor") == "nasi goreng"


def test_normalisasi_kalimat_informal():
    # "gua tadi makan NASGOR" -> buang pembuka, bakukan slang.
    assert normalisasi("makan nasgor") == "nasi goreng"


def test_normalisasi_rapikan_spasi_dan_kapital():
    assert normalisasi("  Ayam   Goreng ") == "ayam goreng"


def test_normalisasi_teks_kosong():
    assert normalisasi("") == ""


def test_normalisasi_slang_umum_kamus_alay():
    # slang umum dari Kamus Alay ikut dibakukan
    assert normalisasi("ayam pedes") == "ayam pedas"
    assert normalisasi("teh seger") == "teh segar"


def test_normalisasi_kata_makanan_tidak_berubah():
    # kata makanan tak boleh ketimpa slang umum
    for w in ["ayam", "goreng", "nasi", "ikan", "tahu", "tempe", "sate", "bakso"]:
        assert normalisasi(w) == w


# ---------------------------------------------------------------- Loader

def test_loader_baca_semua_makanan():
    makanan = muat_makanan()
    assert len(makanan) >= 25
    # nama harus lowercase & gizi bertipe float
    m = makanan[0]
    assert m.nama == m.nama.lower()
    assert isinstance(m.kalori, float)


def test_loader_kamus_buang_keterangan():
    kamus = muat_kamus_komposit()
    assert "_keterangan" not in kamus
    assert "nasi padang" in kamus


# ---------------------------------------------------------------- Matcher: KETEMU

def test_matcher_ketemu_persis(matcher):
    hasil = matcher.cari("nasi goreng")
    assert hasil.status == StatusMatch.KETEMU
    assert hasil.makanan.nama == "nasi goreng"
    assert hasil.skor == pytest.approx(1.0, abs=0.01)


def test_matcher_slang_masuk_ke_ketemu(matcher):
    # "nasgor" -> dinormalisasi -> "nasi goreng" -> ketemu.
    hasil = matcher.cari("nasgor")
    assert hasil.status == StatusMatch.KETEMU
    assert hasil.makanan.nama == "nasi goreng"


# ---------------------------------------------------------------- Matcher: KOMPOSIT

def test_matcher_komposit_dipecah(matcher):
    hasil = matcher.cari("nasi padang")
    assert hasil.status == StatusMatch.KOMPOSIT
    nama_komponen = [k.makanan.nama for k in hasil.komponen]
    assert "nasi putih" in nama_komponen
    assert "rendang daging" in nama_komponen
    # setiap komponen punya porsi gram > 0
    assert all(k.gram > 0 for k in hasil.komponen)


def test_matcher_komposit_dicek_sebelum_semantic(matcher):
    # "nasi padang" ada di kamus -> harus KOMPOSIT, bukan KETEMU tunggal.
    assert matcher.cari("nasi padang").status == StatusMatch.KOMPOSIT


# ---------------------------------------------------------------- Matcher: AMBIGU

def test_matcher_ambigu_minta_klarifikasi(matcher):
    hasil = matcher.cari("nasi ayam")
    assert hasil.status == StatusMatch.AMBIGU
    assert hasil.klarifikasi
    assert "ayam goreng" in hasil.opsi
    assert "ayam bakar" in hasil.opsi


# ---------------------------------------------------------------- Matcher: TIDAK_KETEMU

def test_matcher_tolak_di_bawah_threshold(matcher):
    # teks penuh huruf langka (x/z/q/w) -> tak mirip makanan mana pun.
    hasil = matcher.cari("zxqw zxqw")
    assert hasil.status == StatusMatch.TIDAK_KETEMU


def test_matcher_teks_kosong_tidak_ketemu(matcher):
    assert matcher.cari("   ").status == StatusMatch.TIDAK_KETEMU


# ---------------------------------------------------------------- Hitung porsi

def test_hitung_gizi_porsi_setengah():
    from app.core.models import Makanan

    nasi = Makanan("nasi putih", kalori=130, protein_g=2.7, lemak_g=0.3, karbo_g=28.0)
    gizi = hitung_gizi_porsi(nasi, 200)  # 2x porsi 100g
    assert gizi["kalori"] == pytest.approx(260.0, abs=0.1)
    assert gizi["karbo_g"] == pytest.approx(56.0, abs=0.1)
