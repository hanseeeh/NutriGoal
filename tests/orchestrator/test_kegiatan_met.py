"""Unit test jangkauan Compendium lewat kamus istilah, pemisahan olahraga dari
kegiatan harian, dan menu penutup sisa jatah."""

import pytest

from app.core.models import Aktivitas, Gender, ProfilPengguna
from app.food_matcher.matcher import FoodMatcher
from app.orchestrator.session import Sesi
from app.rule_engine.exercise import OlahragaMatcher

OLAHRAGA = ["lari cepat", "jalan santai", "renang", "sepeda statis", "memanah",
            "anggar", "berkuda", "panjat tebing", "boling", "biliar",
            "angkat beban", "naik tangga", "selancar", "ski", "menari"]

KEGIATAN = ["baca buku", "nyetrika", "nyapu", "ngepel", "berkebun", "memasak",
            "potong rumput", "tidur", "main gitar", "bermain piano"]


@pytest.fixture(scope="module")
def olahraga() -> OlahragaMatcher:
    return OlahragaMatcher()


@pytest.mark.parametrize("nama", OLAHRAGA)
def test_olahraga_terjangkau_dan_dikenali_olahraga(olahraga, nama):
    o = olahraga.cari(nama)
    assert o is not None, nama
    assert olahraga.olahraga_betulan(o), (nama, o.kategori)


@pytest.mark.parametrize("nama", KEGIATAN)
def test_kegiatan_terjangkau_tapi_bukan_olahraga(olahraga, nama):
    """Baris Compendium di luar kategori olahraga dulu tidak terjangkau sama
    sekali karena tabel alias hanya memuat 52 kode dari 820."""
    o = olahraga.cari(nama)
    assert o is not None, nama
    assert not olahraga.olahraga_betulan(o), (nama, o.kategori)


def test_kamus_istilah_menjangkau_lebih_banyak_kode(olahraga):
    lewat_alias = len(set(olahraga._alias.values()))
    terjangkau = {olahraga.cari(n).kode for n in OLAHRAGA + KEGIATAN}
    assert len(terjangkau - set(olahraga._alias.values())) > 0
    assert lewat_alias < len(olahraga.daftar)


# ---------------------------------------------------------------- Lewat sesi
@pytest.fixture(scope="module")
def matcher_asli() -> FoodMatcher:
    return FoodMatcher()


def _sesi(matcher_asli) -> Sesi:
    s = Sesi(matcher_asli, pakai_llm=False)
    s.set_profil(ProfilPengguna(nama="Budi", gender=Gender.PRIA, umur=25,
                                tinggi=175, berat=80, target_berat=72,
                                aktivitas=Aktivitas.SEDANG))
    return s


def test_kegiatan_tidak_memotong_jatah_kalori(matcher_asli):
    """Kegiatan sehari-hari sudah ikut terhitung lewat faktor aktivitas di
    TDEE, jadi memotongnya lagi berarti menghitung dua kali."""
    s = _sesi(matcher_asli)
    balasan = s.pesan("aku tidur 8 jam")
    assert "bukan olahraga" in balasan
    assert s._olahraga_hari == []
    assert s.total_olahraga_hari_ini == 0.0


def test_olahraga_tetap_memotong_jatah_kalori(matcher_asli):
    s = _sesi(matcher_asli)
    s.pesan("aku abis badminton 1 jam")
    assert [n for n, _, _ in s._olahraga_hari] == ["badminton"]
    assert s.total_olahraga_hari_ini > 0


def test_durasi_bertahan_lewat_pertanyaan_varian(matcher_asli):
    """Durasi sempat hilang saat intensitas ditanyakan, sehingga 4,5 jam
    tercatat 30 menit."""
    s = _sesi(matcher_asli)
    s.pesan("nanti olahraga voli sekitar 4 setengah jam")
    s.pesan("voli kompetitif")
    assert [(n, j) for n, j, _ in s._olahraga_hari] == [("voli kompetitif", 4.5)]


@pytest.mark.parametrize("teks", ["voli kompetitif 4 jam setengah loh",
                                  "voli kompetitif 4 setengah jam"])
def test_durasi_empat_setengah_jam_dibaca_utuh(matcher_asli, teks):
    s = _sesi(matcher_asli)
    s.pesan(teks)
    assert s._olahraga_hari[0][1] == pytest.approx(4.5)


# ---------------------------------------------------------------- Menu sisa
def test_menu_sisa_mengejar_sisa_jatah(matcher_asli):
    s = _sesi(matcher_asli)
    s.pesan("aku makan nasi goreng")
    sisa = s._sisa_jatah()
    balasan = s.pesan("makanan apa aja buat nutup sisa kaloriku")
    assert f"{sisa:.0f} kkal" in balasan
    assert "Karbohidrat" in balasan


def test_menu_sisa_menolak_saat_jatah_habis(matcher_asli):
    s = _sesi(matcher_asli)
    s.total_kalori_hari_ini = s.target.target_kalori + 200
    balasan = s.pesan("makanan apa buat memenuhi sisanya")
    assert "sudah terpakai semua" in balasan


def test_minta_menu_biasa_tetap_sehari_penuh(matcher_asli):
    s = _sesi(matcher_asli)
    balasan = s.pesan("minta menu")
    assert "sarapan" in balasan.lower()


# ---------------------------------------------------------------- Nama olahraga
def test_nama_olahraga_tidak_diambil_dari_kata_pembuka(matcher_asli):
    """Pengenal entitas sempat mengembalikan kata "olahraga" sendirian sebagai
    nama, sehingga yang dicari di tabel MET adalah kata itu dan selalu gagal."""
    s = _sesi(matcher_asli)
    s.pesan("gua olahraga tenis 30menit")
    assert [n for n, _, _ in s._olahraga_hari] == ["tenis"]


@pytest.mark.parametrize("teks,nama", [
    ("tennis ada?", "tennis"),
    ("badminton ada ga?", "badminton"),
    ("ada arung jeram gak?", "arung jeram"),
])
def test_tanya_ketersediaan_dijawab_bukan_dicatat(matcher_asli, teks, nama):
    """Pertanyaan sempat dibaca sebagai laporan, sehingga 'tennis ada' tercatat
    sebagai nama olahraga."""
    s = _sesi(matcher_asli)
    balasan = s.pesan(teks)
    assert f"{nama} juga menarik" in balasan
    assert s._olahraga_hari == []


def test_arung_jeram_terjangkau(olahraga):
    assert olahraga.cari("arung jeram") is not None


def test_varian_tidak_menawarkan_label_kembar(olahraga):
    """Dua kode bisa jatuh ke label yang sama, mis. 'tenis biasa, tenis biasa',
    yang tidak bisa dipilih."""
    for nama in ("tenis", "voli", "sepeda", "lari", "renang", "basket"):
        opsi = olahraga.varian(nama)
        assert len(opsi) == len(set(opsi)), (nama, opsi)


@pytest.mark.parametrize("teks", ["skip", "skip aja", "skip dulu", "ga dulu deh"])
def test_kata_penolakan_bukan_laporan_olahraga(matcher_asli, teks):
    """'skip' adalah penolakan, tapi juga nama olahraga lompat tali, sehingga
    menolak sesuatu sempat dibaca sebagai melaporkan olahraga."""
    s = _sesi(matcher_asli)
    balasan = s.pesan(teks)
    assert "Berapa lama" not in balasan
    assert s._olahraga_hari == []


def test_skipping_tetap_dibaca_olahraga(matcher_asli):
    s = _sesi(matcher_asli)
    s.pesan("aku skipping 30 menit")
    assert [n for n, _, _ in s._olahraga_hari] == ["skipping"]
