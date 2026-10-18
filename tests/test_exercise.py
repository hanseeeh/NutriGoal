"""Unit test fitur olahraga (MET): rumus, matcher, NLU, dan net di orkestrator."""

import pytest

from app.core.models import Aktivitas, Gender, Intent, ProfilPengguna
from app.nlu.entity import cari_durasi_jam, ekstrak_olahraga
from app.nlu.intent import klasifikasi_intent
from app.nlu.nlu import analisis
from app.rule_engine.exercise import OlahragaMatcher, hitung_kalori_olahraga


# ---------------------------------------------------------------- Rumus MET
def test_hitung_kalori_olahraga():
    # MET x berat x jam = 7.0 x 70 x 1 = 490
    assert hitung_kalori_olahraga(70, 7.0, 1.0) == pytest.approx(490.0)
    assert hitung_kalori_olahraga(60, 8.0, 0.5) == pytest.approx(240.0)


# ---------------------------------------------------------------- Matcher olahraga
@pytest.fixture(scope="module")
def matcher_olahraga() -> OlahragaMatcher:
    return OlahragaMatcher()


def test_matcher_indeks_id(matcher_olahraga):
    # "lari" -> kode 12030 (running 5 mph) = 8.3 MET
    assert matcher_olahraga.cari("lari").met == pytest.approx(8.3)
    assert matcher_olahraga.cari("lari").kode == "12030"


def test_matcher_frasa_panjang_menang(matcher_olahraga):
    # "lari cepat" (11.0) harus menang atas "lari" (8.3)
    assert matcher_olahraga.cari("lari cepat").met == pytest.approx(11.0)


def test_matcher_beladiri(matcher_olahraga):
    assert matcher_olahraga.cari("silat").met == pytest.approx(10.3)


def test_matcher_tidak_ketemu(matcher_olahraga):
    assert matcher_olahraga.cari("asdf zxcv qwer") is None


# ---------------------------------------------------------------- NLU olahraga
@pytest.mark.parametrize("teks", [
    "gua abis lari 30 menit",
    "tadi olahraga gym 1 jam",
    "barusan renang setengah jam",
    "habis futsal tadi sore",
])
def test_intent_lapor_olahraga(teks):
    assert klasifikasi_intent(teks) == Intent.LAPOR_OLAHRAGA


@pytest.mark.parametrize("teks,jam", [
    ("30 menit", 0.5),
    ("1 jam", 1.0),
    ("1 jam 30 menit", 1.5),
    ("sejam", 1.0),
    ("setengah jam", 0.5),
    ("90 menit", 1.5),
])
def test_cari_durasi(teks, jam):
    assert cari_durasi_jam(teks) == pytest.approx(jam)


def test_ekstrak_olahraga_buang_pemicu():
    assert ekstrak_olahraga("gua abis lari 30 menit") == "lari"
    assert ekstrak_olahraga("tadi olahraga gym 1 jam") == "gym"


def test_analisis_lapor_olahraga():
    hasil = analisis("gua abis lari 30 menit")
    assert hasil.intent == Intent.LAPOR_OLAHRAGA
    assert hasil.entities.olahraga == "lari"
    assert hasil.entities.durasi_jam == pytest.approx(0.5)


# ---------------------------------------------------------------- Orkestrator: net
def _profil() -> ProfilPengguna:
    return ProfilPengguna(nama="Budi", gender=Gender.PRIA, umur=25, tinggi=175,
                          berat=70, target_berat=65, aktivitas=Aktivitas.SEDANG)


def test_catat_olahraga_kurangi_net(sesi):
    sesi.set_profil(_profil())
    sesi.catat_makanan("ayam bakar")
    info = sesi.catat_olahraga("lari", 0.5)
    assert info["status"] == "ok"
    assert info["kalori"] == pytest.approx(290.5, abs=0.1)
    assert sesi.total_olahraga_hari_ini == pytest.approx(290.5, abs=0.1)
    assert sesi.net_kalori_hari_ini == pytest.approx(220.0 - 290.5, abs=0.1)


def test_catat_olahraga_tidak_ketemu(sesi):
    sesi.set_profil(_profil())
    assert sesi.catat_olahraga("asdf zxcv qwer", 1.0)["status"] == "tidak_ketemu"


def test_catat_olahraga_tanpa_berat(sesi):
    sesi.profil = ProfilPengguna(nama="X")
    assert sesi.catat_olahraga("lari", 1.0)["status"] == "tanpa_berat"


def test_tutup_hari_pakai_net(sesi):
    sesi.set_profil(_profil())
    sesi.total_kalori_hari_ini = 2000.0
    sesi.total_olahraga_hari_ini = 500.0
    sesi.tutup_hari()
    assert sesi.akumulasi_selisih_kkal == pytest.approx(2594.3 - 1500.0, abs=0.5)
    assert sesi.total_olahraga_hari_ini == 0.0  # reset


def test_peringatan_net_di_bawah_bmr(sesi):
    sesi.set_profil(_profil())                 # bmr ~1674
    sesi.catat_makanan("ayam bakar")           # +220, net rendah
    balasan = sesi.pesan("gua abis lari 30 menit")   # bakar 343 -> net negatif
    assert "berlebihan" in balasan.lower()      # peringatan skenario 2


def test_lapor_olahraga_normal_end_to_end(sesi):
    sesi.set_profil(_profil())
    sesi.total_kalori_hari_ini = 2500.0        # sudah kelebihan (skenario 1)
    balasan = sesi.pesan("gua abis lari 1 jam")      # 8.3 x 70 x 1 = 581
    assert "581" in balasan                     # kalori terbakar disebut


# --- Lapisan fuzzy: toleransi typo pada nama olahraga ---

@pytest.mark.parametrize("typo, kode_benar", [
    ("joggning", "jogging"),      # huruf tertukar di tengah
    ("joging", "jogging"),        # huruf hilang
    ("brenang", "berenang"),      # huruf hilang
    ("sepedah", "sepeda"),        # huruf tambahan
    ("angkat bebam", "angkat beban"),   # typo pada alias multi-kata
])
def test_fuzzy_memperbaiki_typo(typo, kode_benar):
    m = OlahragaMatcher()
    assert m.cari(typo) is not None
    assert m.cari(typo).kode == m.cari(kode_benar).kode


@pytest.mark.parametrize("bukan_olahraga", ["senang", "makan", "tidur"])
def test_fuzzy_tidak_asal_cocok(bukan_olahraga):
    """Ambang 0.85 menjaga kata mirip tapi bukan olahraga tetap ditolak."""
    assert OlahragaMatcher().cari(bukan_olahraga) is None
