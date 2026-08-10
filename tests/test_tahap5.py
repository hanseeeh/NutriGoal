"""
Unit test fitur Tahap 5A: alergen, estimasi waktu, progress, recommender.
Nilai harapan dihitung manual dari rumus (1 kg = 7700 kkal).
"""

import pytest

from app.core.models import Goal, Makanan
from app.food_matcher.loader import muat_makanan
from app.food_matcher.loader import PATH_CSV_DUMMY
from app.food_matcher.recommender import rekomendasikan
from app.rule_engine.progress import (
    KKAL_PER_KG,
    estimasi_berat_sekarang,
    estimasi_waktu,
    hitung_progress,
)

TOL = 0.1


# ---------------------------------------------------------------- Alergen di data

def test_loader_baca_alergen():
    makanan = {m.nama: m for m in muat_makanan(PATH_CSV_DUMMY)}
    assert "telur" in makanan["nasi goreng"].alergen
    assert "gluten" in makanan["roti tawar"].alergen
    assert makanan["nasi putih"].alergen == []          # tanpa alergen


# ---------------------------------------------------------------- Estimasi waktu

def test_estimasi_waktu_cutting():
    # turun 5 kg, defisit 500/hari -> laju = 500*7/7700 = 0.4545 kg/mgg
    # durasi = 5 / 0.4545 = 11.0 minggu
    est = estimasi_waktu(berat=70, target_berat=65, goal=Goal.CUTTING)
    assert est.selisih_kg == pytest.approx(5.0, abs=TOL)
    assert est.laju_kg_per_minggu == pytest.approx(0.45, abs=0.02)
    assert est.minggu == pytest.approx(11.0, abs=0.2)


def test_estimasi_waktu_bulking():
    # naik 4 kg, surplus 350/hari -> laju = 350*7/7700 = 0.318 kg/mgg
    est = estimasi_waktu(berat=60, target_berat=64, goal=Goal.BULKING)
    assert est.selisih_kg == pytest.approx(4.0, abs=TOL)
    assert est.laju_kg_per_minggu == pytest.approx(0.32, abs=0.02)


def test_estimasi_waktu_sudah_di_target():
    est = estimasi_waktu(berat=70, target_berat=70, goal=Goal.CUTTING)
    assert est.minggu == 0.0


# ---------------------------------------------------------------- Progress

def test_estimasi_berat_turun():
    # akumulasi defisit 7700 kkal = turun tepat 1 kg
    assert estimasi_berat_sekarang(70, KKAL_PER_KG) == pytest.approx(69.0, abs=TOL)


def test_progress_setengah_jalan():
    # target turun 70->65 (5 kg). defisit total 2.5 kg setara = 2.5*7700 kkal.
    prog = hitung_progress(70, 65, 2.5 * KKAL_PER_KG)
    assert prog.berat_estimasi_sekarang == pytest.approx(67.5, abs=TOL)
    assert prog.persen == pytest.approx(50.0, abs=TOL)
    assert prog.sisa_kg == pytest.approx(2.5, abs=TOL)


def test_progress_dibatasi_100():
    # defisit berlebih -> persen tidak melebihi 100
    prog = hitung_progress(70, 65, 10 * KKAL_PER_KG)
    assert prog.persen == 100.0


# ---------------------------------------------------------------- Recommender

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
    teratas = rek[0].makanan
    assert teratas.protein_g >= 15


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
