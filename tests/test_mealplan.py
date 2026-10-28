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
