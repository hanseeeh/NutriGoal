"""Unit test Food Matcher: normalizer, loader, dan percabangan matcher.

Matcher diuji lewat fixture `matcher` (embedder palsu, lihat conftest.py) -> cepat
& tanpa unduh model. Kualitas semantic search model asli diuji terpisah di
test_semantic_real.py."""

import pytest

from app.core.models import StatusMatch
from app.food_matcher.loader import muat_makanan
from jalur_uji import PATH_CSV_DUMMY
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


# ==================================================================
# Baris tanpa gizi & pencocokan per kata
# ==================================================================

def test_baris_nol_gizi_tidak_pernah_jadi_jawaban(matcher_asli):
    # `rendang simple` tercatat 0 kkal 0 gram di semua makro: itu impor gagal,
    # bukan makanan. Masih ada di berkas, tapi tak boleh keluar sebagai hasil.
    from app.food_matcher.matcher import _bergizi
    assert any(not _bergizi(m) for m in matcher_asli.daftar_makanan)
    for m in matcher_asli._pool:
        assert _bergizi(m)
    for nama in ("rendang simple", "rendang"):
        h = matcher_asli.cari(nama)
        if h.status == StatusMatch.KETEMU:
            assert h.makanan.kalori > 0


@pytest.mark.parametrize("query,harus_ada", [
    ("buah durian", "durian"),
    ("durian", "durian"),
    ("daging sapi", "sapi"),
])
def test_cocok_kata_menemukan_nama_format_tkpi(matcher_asli, query, harus_ada):
    # "buah durian" pernah dijawab "buah kelor" 38 kkal karena pencarian
    # semantik terpaku pada kata "buah"; padahal "durian, segar" ada di DB
    h = matcher_asli.cari(query)
    assert h.status in (StatusMatch.KETEMU, StatusMatch.AMBIGU)
    teks = h.makanan.nama if h.makanan else " ".join(h.opsi)
    assert harus_ada in normalisasi(teks)


def test_cocok_kata_tidak_mengarang_saat_kata_tak_ada(matcher_asli):
    assert matcher_asli._cocok_kata("batu bata semen") == []


def test_cocok_kata_hasil_seri_ditanyakan_bukan_ditebak(matcher_asli):
    h = matcher_asli.cari("daging sapi")
    if h.status == StatusMatch.AMBIGU:
        assert len(h.opsi) >= 2
        assert h.klarifikasi


# ==================================================================
# Tidak ada pencatatan diam-diam
# ==================================================================

def test_hanya_cocok_persis_yang_langsung_dipercaya(matcher_asli):
    # satu-satunya jalan ke skor penuh adalah nama yang ditulis persis
    h = matcher_asli.cari("nasi goreng")
    assert h.status == StatusMatch.KETEMU
    assert h.skor == 1.0


@pytest.mark.parametrize("query", [
    "ayam kecap",
    "alpukat",
    "bakso sapi",
    "tempe orek",
])
def test_nama_tak_persis_tidak_pernah_dicatat_tanpa_bertanya(matcher_asli, query):
    """Nama di basis data sering menambah kata yang mengubah makanannya:
    `ayam kecap` jadi `semur ayam kecap`, `alpukat` jadi `jus alpukat` 300 kkal,
    `bakso sapi` jadi `sop bakso sapi`. Dulu semuanya dicatat begitu saja."""
    from app.orchestrator.session import KONFIRMASI_SKOR
    h = matcher_asli.cari(query)
    if h.status == StatusMatch.KETEMU:
        assert h.skor < KONFIRMASI_SKOR, "mestinya dikonfirmasi dulu, bukan dicatat"
    else:
        assert h.status in (StatusMatch.AMBIGU, StatusMatch.TIDAK_KETEMU)


def test_pencarian_semantik_menawarkan_bukan_memutuskan(matcher_asli):
    # skor cosine tak bisa memisahkan makanan benar dari makanan keliru:
    # `ayam kecap` -> `ayam bacem` justru 0,985, cocok persis pun cuma 1,000
    h = matcher_asli._tawarkan_semantik("pecel lele")
    assert h.status != StatusMatch.KETEMU or h.skor < 1.0


def test_kata_tambahan_dibatasi(matcher_asli):
    # produk bermerek lolos lewat pencocokan token: 'suki rasa ayam kecap',
    # 'es krim diamond durian', 'bakso sapi homemade ||frozen food'
    from app.food_matcher.matcher import MAKS_KATA_TAMBAHAN, _token
    for query in ("ayam kecap", "durian", "bakso sapi"):
        kata = set(_token(query))
        for m in matcher_asli._cocok_kata(query):
            assert len(set(_token(m.nama)) - kata) <= MAKS_KATA_TAMBAHAN


def test_bukan_pangan_tetap_ditolak_bukan_ditawarkan(matcher_asli):
    for query in ("meja kayu jati", "sepeda motor"):
        assert matcher_asli.cari(query).status == StatusMatch.TIDAK_KETEMU


# ---------------------------------------------------------------- Cocok sebagian
def test_nama_lebih_panjang_dari_basis_data_jadi_perkiraan():
    """Pengguna menulis lebih rinci daripada isi basis data: 'ayam goreng bawang
    putih' dulu dijawab tidak ditemukan padahal 'ayam goreng' jelas ada."""
    from app.food_matcher.matcher import FoodMatcher
    fm = FoodMatcher()
    h = fm.cari("ayam goreng bawang putih")
    assert h.makanan is not None and h.makanan.nama == "ayam goreng"
    assert h.perkiraan is True


def test_perkiraan_pilih_frasa_terpanjang_dari_awal():
    from app.food_matcher.matcher import FoodMatcher
    fm = FoodMatcher()
    assert fm.cari("nasi putih hangat").makanan.nama == "nasi putih"
    assert fm.cari("nasi goreng spesial").makanan.nama == "nasi goreng"


def test_cocok_persis_tidak_ditandai_perkiraan():
    from app.food_matcher.matcher import FoodMatcher
    fm = FoodMatcher()
    h = fm.cari("nasi")
    assert h.makanan.nama == "nasi" and h.perkiraan is False


def test_kata_umum_banyak_padanan_ditawarkan_semua():
    """'cookie' punya 8 padanan di basis data, tapi jalur semantik hanya
    menyodorkan satu untuk dikonfirmasi."""
    from app.core.models import StatusMatch
    from app.food_matcher.matcher import FoodMatcher
    h = FoodMatcher().cari("cookie")
    assert h.status is StatusMatch.AMBIGU
    assert len(h.opsi) >= 3
    assert all("cookie" in n for n in h.opsi)


def test_bentuk_jamak_dianggap_sama():
    from app.food_matcher.matcher import FoodMatcher
    fm = FoodMatcher()
    assert set(fm.cari("cookie").opsi) == set(fm.cari("cookies").opsi)


def test_nama_persis_tidak_jadi_ambigu():
    """Pencocokan awalan tidak boleh mengganggu nama yang sudah pas."""
    from app.core.models import StatusMatch
    from app.food_matcher.matcher import FoodMatcher
    fm = FoodMatcher()
    for nama in ("nasi", "ayam bakar", "nasi goreng", "tempe", "rendang",
                 "sate ayam", "roti putih", "telur dadar"):
        assert fm.cari(nama).status is StatusMatch.KETEMU, nama


# ---------------------------------------------------------------- Slang vs data
def test_slang_tidak_menimpa_nama_asli():
    """'indomie' dipetakan ke 'mie goreng' di tabel slang, padahal ada 10 entri
    indomie di basis data: jawabannya jadi makanan yang tidak dimakan."""
    from app.core.models import StatusMatch
    from app.food_matcher.matcher import FoodMatcher
    h = FoodMatcher().cari("indomie")
    assert h.status is StatusMatch.AMBIGU
    assert all("indomie" in n for n in h.opsi)
    assert len(h.opsi) >= 3


def test_slang_tetap_bekerja_bila_tak_menimpa():
    from app.food_matcher.matcher import FoodMatcher
    fm = FoodMatcher()
    for slang, baku in (("nasgor", "nasi goreng"), ("naspad", "nasi padang"),
                        ("naskun", "nasi kuning"), ("esteh", "teh manis")):
        assert fm.cari(slang).makanan.nama == baku, slang


def test_nama_asli_menang_atas_slang():
    from app.food_matcher.matcher import FoodMatcher
    fm = FoodMatcher()
    assert fm.cari("indomie goreng").makanan.nama == "indomie goreng"
    assert fm.cari("ayam geprek").makanan.nama == "ayam geprek"
    assert fm.cari("es teh manis").makanan.nama == "es teh manis"


def test_nama_basis_data_tidak_ditulis_ulang_slang():
    """Indeks token dibangun lewat normalisasi berslang, sehingga nama kanonik
    'indomie goreng' tersimpan sebagai 'mie goreng goreng'."""
    from app.food_matcher.matcher import FoodMatcher
    fm = FoodMatcher()
    pool = {m.nama: tok for m, tok in fm._token_pool}
    assert "indomie" in pool["indomie goreng"]


def test_ejaan_lain_kalah_dari_data_tapi_menang_dari_tebakan():
    """'telor dadar' sempat dijawab 'semur telor dadar' — tebakan dari ejaan
    apa adanya — padahal 'telur dadar' ada persis. Cocok persis pada ejaan baku
    mengalahkan tebakan, tapi data apa adanya tetap menang lebih dulu."""
    from app.core.models import StatusMatch
    from app.food_matcher.matcher import FoodMatcher
    fm = FoodMatcher()
    for salah, benar in (("telor dadar", "telur dadar"),
                         ("telor rebus", "telur rebus")):
        h = fm.cari(salah)
        assert h.status is StatusMatch.KETEMU, salah
        assert h.makanan.nama == benar, (salah, h.makanan.nama)

    tetap = fm.cari("indomie")
    assert tetap.status is StatusMatch.AMBIGU
    assert all("indomie" in n for n in tetap.opsi)
