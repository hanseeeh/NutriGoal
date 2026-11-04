"""Unit test estimasi waktu & progress berat. Nilai harapan dihitung manual
dari rumus (1 kg lemak = 7700 kkal)."""

import pytest

from app.core.models import Goal
from app.rule_engine.progress import (
    KKAL_PER_KG,
    estimasi_berat_sekarang,
    estimasi_waktu,
    hitung_progress,
)

TOL = 0.1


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


def test_estimasi_waktu_stay_tanpa_tenggat():
    """Menjaga berat tidak punya tenggat, jadi laju dan durasinya nol dan
    tidak ada pembagian dengan nol."""
    est = estimasi_waktu(berat=70, target_berat=70, goal=Goal.STAY)
    assert est.laju_kg_per_minggu == 0.0
    assert est.minggu == 0.0
    assert est.hari == 0


def test_estimasi_waktu_stay_meski_berat_beda():
    est = estimasi_waktu(berat=70, target_berat=68, goal=Goal.STAY)
    assert est.minggu == 0.0
