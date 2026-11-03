"""Unit test pilihan siap-klik: tiap pertanyaan yang jawabannya daftar tertutup
menyertakan pilihannya, mengosongkannya di giliran berikutnya, dan tiap pilihan
benar-benar diterima saat dikirim balik."""

import pytest

from app.core.models import Aktivitas, Gender, ProfilPengguna
from app.food_matcher.matcher import FoodMatcher
from app.orchestrator.session import Sesi


@pytest.fixture(scope="module")
def matcher_asli() -> FoodMatcher:
    return FoodMatcher()


def _sesi(matcher_asli) -> Sesi:
    s = Sesi(matcher_asli, pakai_llm=False)
    s.set_profil(ProfilPengguna(nama="Budi", gender=Gender.PRIA, umur=25,
                                tinggi=175, berat=80, target_berat=72,
                                aktivitas=Aktivitas.SEDANG))
    return s


def test_makanan_ambigu_menyertakan_pilihan(matcher_asli):
    s = _sesi(matcher_asli)
    balasan = s.pesan("aku makan telur")
    assert s.opsi_balasan
    for opsi in s.opsi_balasan:
        assert opsi in balasan


def test_tiap_pilihan_makanan_diterima_saat_dikirim_balik(matcher_asli):
    pilihan = _sesi(matcher_asli)
    pilihan.pesan("aku makan telur")
    for opsi in pilihan.opsi_balasan:
        s = _sesi(matcher_asli)
        s.pesan("aku makan telur")
        s.pesan(opsi)
        assert [n for n, _ in s._catatan_hari] == [opsi]


def test_varian_olahraga_menyertakan_pilihan(matcher_asli):
    s = _sesi(matcher_asli)
    s.pesan("aku lari 30 menit")
    assert s.opsi_balasan
    for opsi in s.opsi_balasan:
        lain = _sesi(matcher_asli)
        lain.pesan("aku lari 30 menit")
        lain.pesan(opsi)
        assert [n for n, _, _ in lain._olahraga_hari] == [opsi]


def test_waktu_makan_jadi_pilihan_saat_catat_menu(matcher_asli):
    s = _sesi(matcher_asli)
    s.pesan("minta menu semua")
    s.pesan("catat aja")
    assert s.opsi_balasan == [sl.nama for sl in s._mealplan.slots]
    s.pesan(s.opsi_balasan[1])
    assert s._catatan_hari


def test_waktu_makan_jadi_pilihan_saat_ganti(matcher_asli):
    s = _sesi(matcher_asli)
    s.pesan("minta menu")
    s.pesan("ganti sayurnya")
    assert len(s.opsi_balasan) >= 2
    assert len(s.opsi_balasan) == len(set(s.opsi_balasan))
    nama_slot = {sl.nama for sl in s._mealplan.slots}
    assert set(s.opsi_balasan) <= nama_slot


def test_balasan_biasa_tanpa_pilihan(matcher_asli):
    s = _sesi(matcher_asli)
    s.pesan("aku makan nasi goreng")
    assert s.opsi_balasan == []


def test_pilihan_dikosongkan_di_giliran_berikutnya(matcher_asli):
    s = _sesi(matcher_asli)
    s.pesan("aku makan telur")
    assert s.opsi_balasan
    s.pesan("telur rebus")
    assert s.opsi_balasan == []


# ---------------------------------------------------------------- Nama berkoma
NAMA_BERKOMA = ["aku makan bayam", "makan sawi",
                "aku makan ayam goreng kentucky dan paha"]


@pytest.mark.parametrize("awal", NAMA_BERKOMA)
def test_pilihan_bernama_koma_tidak_mengulang_pertanyaan(matcher_asli, awal):
    """Nama di basis data memuat koma, dan koma juga pemisah antar makanan,
    jadi jawaban seperti 'ayam goreng kentucky, paha' dulu dipecah jadi dua
    makanan ambigu dan pertanyaannya terulang tanpa henti."""
    s = _sesi(matcher_asli)
    s.pesan(awal)
    assert s.opsi_balasan
    pilih = s.opsi_balasan[0]
    balasan = s.pesan(pilih)
    assert "maksudmu" not in balasan
    assert "yang mana" not in balasan
    assert [n for n, _ in s._catatan_hari] == [pilih]


@pytest.mark.parametrize("awal", NAMA_BERKOMA)
def test_tiap_pilihan_bernama_koma_bisa_dipilih(matcher_asli, awal):
    pilihan = _sesi(matcher_asli)
    pilihan.pesan(awal)
    for opsi in pilihan.opsi_balasan:
        s = _sesi(matcher_asli)
        s.pesan(awal)
        s.pesan(opsi)
        assert [n for n, _ in s._catatan_hari] == [opsi], opsi


def test_konfirmasi_menawarkan_nama_yang_disarankan(matcher_asli):
    s = _sesi(matcher_asli)
    balasan = s.pesan("makan sawi")
    assert "maksudmu" in balasan
    assert s.opsi_balasan == ["sawi, segar"]
