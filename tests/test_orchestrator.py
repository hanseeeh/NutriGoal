"""
Unit test orkestrator sesi (Tahap 5A).

Pakai mode pakai_llm=False (deterministik) + FakeEmbedder -> cepat, tanpa API,
tanpa unduh model. Fokus: alur state & angka, bukan gaya bahasa LLM.
"""

import pytest

from app.core.models import Aktivitas, Gender, Goal, ProfilPengguna
from app.food_matcher.matcher import FoodMatcher
from app.orchestrator.session import Sesi
from app.food_matcher.loader import PATH_CSV_DUMMY
from tests.test_food_matcher import FakeEmbedder


@pytest.fixture
def matcher() -> FoodMatcher:
    return FoodMatcher(path_csv=PATH_CSV_DUMMY, embedder=FakeEmbedder(), threshold=0.5)


@pytest.fixture
def sesi(matcher) -> Sesi:
    return Sesi(matcher, pakai_llm=False)


def _profil_cutting() -> ProfilPengguna:
    # pria 25, 175, 70 -> target 65 (cutting), aktivitas sedang
    return ProfilPengguna(
        nama="Budi", gender=Gender.PRIA, umur=25, tinggi=175, berat=70,
        target_berat=65, aktivitas=Aktivitas.SEDANG, alergi=["telur"],
    )


# ---------------------------------------------------------------- Profil & target

def test_set_profil_hitung_target(sesi):
    sesi.set_profil(_profil_cutting())
    assert sesi.goal == Goal.CUTTING          # target < berat -> cutting
    assert sesi.target is not None
    assert sesi.target.target_kalori == pytest.approx(2094.3, abs=0.5)


def test_goal_bulking_dari_target_naik(sesi):
    p = ProfilPengguna(gender=Gender.PRIA, umur=25, tinggi=175, berat=60,
                       target_berat=68, aktivitas=Aktivitas.SEDANG)
    sesi.set_profil(p)
    assert sesi.goal == Goal.BULKING


# ---------------------------------------------------------------- Sambutan Kondisi A

def test_sambutan_tiga_pesan(sesi):
    sesi.set_profil(_profil_cutting())
    pesan = sesi.sambutan()
    assert len(pesan) == 3
    assert "2094" in pesan[0]                 # target kalori disebut
    assert "laporkan makanan" in pesan[2].lower()


def test_rekomendasi_hormati_alergi(sesi):
    sesi.set_profil(_profil_cutting())         # alergi telur
    rek = sesi._pesan_rekomendasi().lower()
    assert "telur" not in rek                   # menu beralergen telur tak muncul


# ---------------------------------------------------------------- Catat makanan

def test_catat_makanan_akumulasi(sesi):
    sesi.set_profil(_profil_cutting())
    info = sesi.catat_makanan("ayam bakar", porsi=1)
    assert info["status"] == "ok"
    assert info["kalori"] == pytest.approx(220.0, abs=0.1)   # 220 kkal/100g x 1
    assert sesi.total_kalori_hari_ini == pytest.approx(220.0, abs=0.1)
    assert info["sisa"] == pytest.approx(2094.3 - 220.0, abs=0.5)


def test_catat_makanan_tidak_ketemu(sesi):
    sesi.set_profil(_profil_cutting())
    info = sesi.catat_makanan("zxqw zxqw")
    assert info["status"] == "tidak_ketemu"


# ---------------------------------------------------------------- Progress harian

def test_tutup_hari_progress(sesi):
    sesi.set_profil(_profil_cutting())          # tdee ~2594, target ~2094
    # makan sedikit hari ini -> defisit besar
    sesi.catat_makanan("ayam bakar")            # 220 kkal
    pesan = sesi.tutup_hari()
    # selisih hari = tdee - 220 ~ 2374 kkal defisit -> ada progress > 0
    assert "%" in pesan or "progress" in pesan.lower()
    assert sesi.akumulasi_selisih_kkal > 0      # defisit positif
    assert sesi.hari == 2                        # hari maju
    assert sesi.total_kalori_hari_ini == 0.0     # reset


# ---------------------------------------------------------------- Routing pesan

def test_pesan_motivasi_tanpa_llm(sesi):
    sesi.set_profil(_profil_cutting())
    balasan = sesi.pesan("bang gua lagi males banget")
    assert isinstance(balasan, str) and len(balasan) > 0


def test_pesan_lapor_makanan(sesi):
    sesi.set_profil(_profil_cutting())
    balasan = sesi.pesan("gua abis makan ayam bakar")
    assert "220" in balasan                      # kalori muncul di balasan template
