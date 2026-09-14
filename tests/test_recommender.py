"""Unit test recommender: rekomendasi sehat sesuai goal & bebas alergen."""

import pytest

from app.core.models import Goal, Makanan
from app.food_matcher.loader import PATH_CSV_DUMMY, muat_makanan
from app.planner.recommender import rekomendasikan


def test_rekomendasi_hindari_alergen():
    makanan = muat_makanan(PATH_CSV_DUMMY)
    rek = rekomendasikan(makanan, Goal.CUTTING, alergi=["telur", "ikan"], jumlah=10)
    nama = [r.makanan.nama for r in rek]
    # tidak boleh ada makanan beralergen telur/ikan
    assert "telur dadar" not in nama
    assert "ikan lele goreng" not in nama
    assert "nasi goreng" not in nama  # mengandung telur


def test_rekomendasi_cutting_utamakan_protein():
    makanan = muat_makanan(PATH_CSV_DUMMY)
    rek = rekomendasikan(makanan, Goal.CUTTING, alergi=[], jumlah=3)
    assert len(rek) == 3
    # yang teratas harus makanan berprotein tinggi (mis. ayam/ikan)
    assert rek[0].makanan.protein_g >= 15


def test_rekomendasi_bulking_utamakan_kalori():
    makanan = muat_makanan(PATH_CSV_DUMMY)
    rek = rekomendasikan(makanan, Goal.BULKING, alergi=[], jumlah=3)
    # bulking -> item teratas berkalori tinggi
    assert rek[0].makanan.kalori >= 190


def test_rekomendasi_kosong_kalau_semua_teralergi():
    # makanan sempit yang semua beralergen -> hasil kosong
    data = [
        Makanan("telur dadar", 154, 10, 11, 1, alergen=["telur"]),
        Makanan("susu sapi", 61, 3, 3, 5, alergen=["susu"]),
    ]
    rek = rekomendasikan(data, Goal.CUTTING, alergi=["telur", "susu"])
    assert rek == []
