"""Unit test penjaga pada jalur pelaporan makanan.

Di jalur ini hanya batas atas yang boleh bereaksi. Batas bawah tidak relevan
saat hari masih berjalan: pengguna yang baru makan sekali memang belum
memenuhi BMR, dan menegurnya sebagai defisit ekstrem itu keliru.
"""

import pytest

from app.core.models import Aktivitas, Gender, Goal, ProfilPengguna
from app.food_matcher.matcher import FoodMatcher
from app.orchestrator.session import Sesi

SEMUA_GOAL = ["cutting", "stay", "bulking"]


def _sesi(goal: Goal) -> Sesi:
    s = Sesi(FoodMatcher(), pakai_llm=False)
    s.set_profil(ProfilPengguna(nama="Budi", gender=Gender.PRIA, umur=25,
                                tinggi=175, berat=70, target_berat=65,
                                aktivitas=Aktivitas.SEDANG, goal=goal))
    return s


@pytest.mark.parametrize("goal", SEMUA_GOAL)
def test_surplus_ekstrem_diperingatkan_untuk_semua_tujuan(goal):
    s = _sesi(Goal(goal))
    s.total_kalori_hari_ini = s.target.tdee + 900 + 500
    balasan = s.pesan("makan nasi goreng").lower()
    assert "batas aman" in balasan or "melebihi" in balasan, balasan


@pytest.mark.parametrize("goal", SEMUA_GOAL)
def test_makan_pertama_tidak_dituduh_defisit_ekstrem(goal):
    s = _sesi(Goal(goal))
    balasan = s.pesan("makan nasi goreng").lower()
    assert "di bawah bmr" not in balasan, balasan
    assert "ekstrem" not in balasan, balasan


@pytest.mark.parametrize("goal", SEMUA_GOAL)
def test_asupan_wajar_tidak_diperingatkan(goal):
    s = _sesi(Goal(goal))
    s.total_kalori_hari_ini = s.target.tdee
    balasan = s.pesan("makan nasi goreng").lower()
    assert "batas aman" not in balasan, balasan
