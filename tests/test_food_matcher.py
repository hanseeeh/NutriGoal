"""Unit test Food Matcher: normalizer, loader, dan percabangan matcher.

Matcher diuji lewat fixture `matcher` (embedder palsu, lihat conftest.py) -> cepat
& tanpa unduh model. Kualitas semantic search model asli diuji terpisah di
test_semantic_asli.py."""

import pytest

from app.core.models import StatusMatch
from app.food_matcher.loader import PATH_CSV_DUMMY, muat_makanan
from app.food_matcher.matcher import hitung_gizi_porsi
from app.food_matcher.normalizer import normalisasi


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


# ---------------------------------------------------------------- Disambiguasi
def test_cari_varian_umum_diutamakan():
    from app.core.models import Makanan
    from app.food_matcher.matcher import cari_varian
    lst = [Makanan("sate ubi", 100, 1, 1, 1, [], "tkpi"),
           Makanan("sate ayam", 225, 20, 13, 6, [], "umum"),
           Makanan("sate kambing", 240, 22, 16, 2, [], "umum"),
           Makanan("nasi goreng", 186, 4, 6, 28, [], "umum")]
    v = cari_varian(lst, "sate")
    assert v[:2] == ["sate ayam", "sate kambing"]     # varian umum dulu
    assert "nasi goreng" not in v                      # beda kategori


def test_cari_varian_query_spesifik_kosong():
    from app.core.models import Makanan
    from app.food_matcher.matcher import cari_varian
    lst = [Makanan("sate ayam madura enak", 225, 20, 13, 6, [], "umum")]
    assert cari_varian(lst, "sate ayam madura enak") == []   # query > 2 kata


# ---------------------------------------------------------------- Loader

def test_loader_baca_semua_makanan():
    makanan = muat_makanan()
    assert len(makanan) >= 25
    # nama harus lowercase & gizi bertipe float
    m = makanan[0]
    assert m.nama == m.nama.lower()
    assert isinstance(m.kalori, float)


def test_loader_baca_alergen():
    makanan = {m.nama: m for m in muat_makanan(PATH_CSV_DUMMY)}
    assert "telur" in makanan["nasi goreng"].alergen
    assert "gluten" in makanan["roti tawar"].alergen
    assert makanan["nasi putih"].alergen == []          # tanpa alergen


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


# ---------------------------------------------------------------- Matcher: AMBIGU

def test_matcher_ambigu_minta_klarifikasi(matcher):
    # "ayam" punya banyak varian di DB -> minta klarifikasi (disambiguasi)
    hasil = matcher.cari("ayam")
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



# ================================================================== Pemisah
# Nama berulang lazim dalam bahasa Indonesia (gado-gado, cumi-cumi). Blok ini
# memakai basis data ASLI karena tabrakan namanya hanya ada di sana, tapi
# tetap dengan embedder palsu supaya cepat: yang diuji jalur cocok-tepat.

@pytest.fixture(scope="module")
def matcher_asli():
    from tests.conftest import FakeEmbedder
    from app.food_matcher.matcher import FoodMatcher
    return FoodMatcher(embedder=FakeEmbedder(), threshold=0.99)


@pytest.mark.parametrize("bertanda,tanpa", [
    ("gado-gado", "gado gado"),
    ("mie-goreng", "mie goreng"),
    ("soto-ayam", "soto ayam"),
    ("cumi-cumi", "cumi cumi"),
])
def test_tanda_hubung_dan_spasi_makanan_yang_sama(matcher_asli, bertanda, tanpa):
    # "gado-gado" bertanda hubung justru ejaan baku; sebelumnya ia dianggap
    # makanan lain dan menghasilkan 42 kkal, bukan 260 kkal
    a, b = matcher_asli.cari(bertanda), matcher_asli.cari(tanpa)
    assert a.status == StatusMatch.KETEMU
    assert b.status == StatusMatch.KETEMU
    assert a.makanan.nama == b.makanan.nama
    assert a.makanan.kalori == b.makanan.kalori


def test_entri_kurasi_menang_saat_nama_bertabrakan(matcher_asli):
    # gado-gado ada dua: kurasi 130 kkal/100g dan resep 42 kkal/100g
    h = matcher_asli.cari("gado-gado")
    assert h.makanan.sumber == "umum"
    assert h.makanan.kalori > 100


def test_normalisasi_menyamakan_pemisah():
    assert normalisasi("Gado-Gado") == normalisasi("gado gado")
    assert normalisasi("cumi–cumi") == "cumi cumi"
    assert normalisasi("mie_goreng") == "mie goreng"


def test_bukan_makanan_tetap_ditolak(matcher_asli):
    assert matcher_asli.cari("meja-kayu-jati").status == StatusMatch.TIDAK_KETEMU
