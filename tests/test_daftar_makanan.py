"""Unit test laporan makanan berbentuk daftar, pesan tanpa nama makanan, dan
tawaran menambah data makanan."""

import pytest

from app.core.models import Aktivitas, Gender, ProfilPengguna
from app.food_matcher.matcher import FoodMatcher
from app.llm import templates as T
from app.nlu.entity import pisah_takaran
from app.orchestrator.session import Sesi

DAFTAR = "gua abis makan\n1. nasi 148 gram\n2. telur rebus 2 biji\n3. bayam 100 gram"


@pytest.fixture(scope="module")
def matcher_asli() -> FoodMatcher:
    return FoodMatcher()


def _sesi(matcher_asli) -> Sesi:
    s = Sesi(matcher_asli, pakai_llm=False)
    s.set_profil(ProfilPengguna(nama="Budi", gender=Gender.PRIA, umur=25,
                                tinggi=175, berat=80, target_berat=72,
                                aktivitas=Aktivitas.SEDANG))
    return s


def test_daftar_bernomor_dipecah_per_makanan():
    """Seluruh daftar dulu dibaca sebagai satu nama, jadi hanya satu makanan
    yang tercatat dan takarannya ikut tertukar."""
    assert pisah_takaran(DAFTAR) == [("nasi", 148.0, "gram"),
                                     ("telur rebus", 2.0, "biji"),
                                     ("bayam", 100.0, "gram")]


def test_daftar_berpoin_dipecah_per_makanan():
    assert pisah_takaran("- nasi 100 gram\n- tempe 2 potong") == [
        ("nasi", 100.0, "gram"), ("tempe", 2.0, "potong")]


def test_gram_pada_daftar_dipakai_bukan_porsi_model(matcher_asli):
    """Porsi dari model sempat menang atas takaran yang tertulis, sehingga
    nasi 148 gram tercatat 2 kkal."""
    s = _sesi(matcher_asli)
    s.pesan(DAFTAR)
    tercatat = dict(s._catatan_hari)
    assert tercatat["nasi"] == pytest.approx(266, abs=2)


def test_telur_per_biji_sama_dengan_per_butir(matcher_asli):
    from app.food_matcher.porsi import gram_takaran
    assert gram_takaran(2, "biji", "telur rebus", 100.0) == pytest.approx(
        gram_takaran(2, "butir", "telur rebus", 100.0))


@pytest.mark.parametrize("teks", ["aku makan", "gua abis makan", "makan",
                                  "tadi aku makan nih"])
def test_pesan_tanpa_nama_makanan_ditanya_bukan_ditambahkan(matcher_asli, teks):
    """Kalimat tanpa nama makanan dulu dipakai utuh sebagai nama, lalu
    ditawarkan masuk basis data; 'aku makan' sempat tersimpan 1 kkal."""
    s = _sesi(matcher_asli)
    balasan = s.pesan(teks)
    assert "Makanannya apa" in balasan
    assert s._tambah_makanan is None
    assert s._makanan_baru == []


def test_tawaran_tambah_data_berupa_pilihan(matcher_asli):
    s = _sesi(matcher_asli)
    balasan = s.pesan("aku makan kebab turki")
    assert "Mau aku tambahkan" in balasan
    assert s.opsi_balasan == list(T.JAWAB_TAMBAH)


def test_tawaran_tambah_disetujui_lalu_ditanya_kalori(matcher_asli):
    s = _sesi(matcher_asli)
    s.pesan("aku makan kebab turki")
    balasan = s.pesan(T.JAWAB_TAMBAH[0])
    assert "berapa kkal" in balasan
    assert s._makanan_baru == []
    s.pesan("350")
    assert s._makanan_baru == [("kebab turki", 350.0)]


def test_tawaran_tambah_ditolak_tidak_menyimpan(matcher_asli):
    s = _sesi(matcher_asli)
    s.pesan("aku makan shawarma beirut")
    balasan = s.pesan(T.JAWAB_TAMBAH[1])
    assert "tidak jadi" in balasan
    assert s._makanan_baru == []
    assert s._catatan_hari == []


def test_angka_langsung_tetap_diterima(matcher_asli):
    s = _sesi(matcher_asli)
    s.pesan("aku makan falafel iskandar")
    s.pesan("350")
    assert s._makanan_baru == [("falafel iskandar", 350.0)]


# ---------------------------------------------------------------- Khusus akun
def test_makanan_tambahan_hanya_di_akun_sendiri(matcher_asli):
    """Makanan tambahan dulu disuntikkan ke pencocok bersama, sehingga data
    yang ditulis satu orang ikut terbaca semua pengguna lain."""
    a, b = _sesi(matcher_asli), _sesi(matcher_asli)
    a.pesan("aku makan kebab turki")
    a.pesan(T.JAWAB_TAMBAH[0])
    a.pesan("300")
    assert "300 kkal dicatat" in a.pesan("aku makan kebab turki")
    assert "Mau aku tambahkan" in b.pesan("aku makan kebab turki")
    assert b._makanan_pribadi == {}


def test_makanan_tambahan_tidak_mengubah_pencocok_bersama(matcher_asli):
    s = _sesi(matcher_asli)
    sebelum = len(matcher_asli.daftar_makanan)
    s.pesan("aku makan shawarma beirut")
    s.pesan(T.JAWAB_TAMBAH[0])
    s.pesan("250")
    assert len(matcher_asli.daftar_makanan) == sebelum


@pytest.mark.parametrize("teks", ["tambah database makanan",
                                  "gimana cara nambah database",
                                  "mau nambahin data makanan baru"])
def test_tanya_cara_tambah_database_dijelaskan(matcher_asli, teks):
    balasan = _sesi(matcher_asli).pesan(teks)
    assert "belum ada di databaseku" in balasan
    assert "cuma berlaku di akunmu" in balasan
