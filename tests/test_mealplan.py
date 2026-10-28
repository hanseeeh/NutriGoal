"""Unit test meal plan seimbang + kategorisasi makanan."""

import pytest

from app.core.models import Aktivitas, Gender, Goal, Profile
from app.planner.categorizer import kategori_makanan
from app.food_matcher.loader import muat_makanan
from app.planner.mealplan import susun_mealplan
from app.rule_engine.calculator import hitung_target


@pytest.fixture(scope="module")
def db():
    return muat_makanan()


def _target(goal=Goal.CUTTING):
    return hitung_target(Profile(Gender.PRIA, 25, 175, 70, Aktivitas.SEDANG), goal)


# ---------------------------------------------------------------- Kategorisasi
@pytest.mark.parametrize("nama,kel", [
    ("pisang ambon, segar", "buah"),
    ("bayam, segar", "sayur"),
    ("tempe kedelai murni", "protein_nabati"),
    ("dada ayam", "protein_hewani"),
    ("nasi putih", "pokok"),
    ("garam dapur", "lain"),
])
def test_kategori(nama, kel):
    assert kategori_makanan(nama) == kel


# ---------------------------------------------------------------- Meal plan
def test_mealplan_struktur(db):
    mp = susun_mealplan(db, _target())
    assert mp is not None
    assert len(mp.slots) == 5
    utama = [s for s in mp.slots if len(s.items) == 3]
    snack = [s for s in mp.slots if len(s.items) == 1]
    assert len(utama) == 3 and len(snack) == 2
    for s in utama:                                  # makan utama seimbang
        kats = {it.kategori for it in s.items}
        assert "pokok" in kats and "sayur" in kats
        assert any(k.startswith("protein") for k in kats)
    for s in snack:                                  # snack = buah
        assert s.items[0].kategori == "buah"


def test_mealplan_hormati_alergi(db):
    mp = susun_mealplan(db, _target(), alergi=["telur"])
    semua = " ".join(it.nama for s in mp.slots for it in s.items)
    assert "telur" not in semua


def test_mealplan_total_masuk_akal(db):
    t = _target()
    mp = susun_mealplan(db, t)
    assert 0.7 * t.target_kalori <= mp.total_kalori <= 1.1 * t.target_kalori


def test_mealplan_data_kurang_none():
    # data dummy tak punya kategori lengkap -> tak bisa disusun
    from app.core.models import Makanan
    dummy = [Makanan("nasi putih", 180, 3, 0.3, 40, [], "tkpi")]
    assert susun_mealplan(dummy, _target()) is None


# ---------------------------------------------------------------- Selalu template
URUTAN_SLOT = ["Sarapan", "Snack pagi", "Makan siang", "Snack sore", "Makan malam"]


def test_templat_mealplan_menampilkan_semua_slot_berurutan(db):
    from app.llm import templates as T
    teks = T.mealplan(susun_mealplan(db, _target()))
    posisi = [teks.find(n) for n in URUTAN_SLOT]
    assert all(p >= 0 for p in posisi), "ada slot yang tidak muncul"
    assert posisi == sorted(posisi), "urutan slot berubah"


def test_templat_mealplan_mencantumkan_gram_dan_kalori_tiap_item(db):
    from app.llm import templates as T
    mp = susun_mealplan(db, _target())
    teks = T.mealplan(mp)
    for s in mp.slots:
        for it in s.items:
            assert f"{it.nama} {it.gram:.0f} g ({it.kalori:.0f} kkal)" in teks


def test_mealplan_tidak_pernah_lewat_llm(db):
    """LLM pernah menyajikan menu dengan makan siang dan malam hilang sama
    sekali. Penjagaan grounding hanya menolak angka yang dikarang, bukan data
    yang dibuang, jadi omisi lolos."""
    from app.food_matcher.matcher import FoodMatcher
    from app.llm import templates as T
    from app.orchestrator.session import Sesi
    from app.core.models import ProfilPengguna

    class EmbedderPalsu:
        nama_model = None

        def embed(self, teks):
            return [[0.0] * 8 for _ in teks]

        def embed_satu(self, teks):
            return [0.0] * 8

    s = Sesi(matcher=FoodMatcher(embedder=EmbedderPalsu()), pakai_llm=True)
    s.set_profil(ProfilPengguna(nama="Budi", gender=Gender.PRIA, umur=25,
                                tinggi=175, berat=70, target_berat=65,
                                aktivitas=Aktivitas.SEDANG))

    def jangan_dipanggil(*a, **k):
        raise AssertionError("menu tidak boleh diserahkan ke LLM")

    import app.llm.responder as R
    asli = R.balas_mealplan
    R.balas_mealplan = jangan_dipanggil
    try:
        teks = s._pesan_mealplan()
    finally:
        R.balas_mealplan = asli

    for nama in URUTAN_SLOT:
        assert nama in teks
