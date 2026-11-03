"""Unit test recommender: rekomendasi sehat sesuai goal & bebas alergen."""

import pytest

from app.core.models import Goal, Makanan
from app.food_matcher.loader import muat_makanan
from jalur_uji import PATH_CSV_DUMMY
from app.planner.mealplan import PILIHAN_UMUM, _bersih
from app.planner.recommender import rekomendasikan


def test_rekomendasi_hindari_alergen():
    makanan = muat_makanan(PATH_CSV_DUMMY)
    rek = rekomendasikan(makanan, Goal.CUTTING, alergi=["telur", "ikan"], jumlah=10)
    nama = [r.makanan.nama for r in rek]
    # tidak boleh ada makanan beralergen telur/ikan
    assert "telur dadar" not in nama
    assert "ikan lele goreng" not in nama
    assert "nasi goreng" not in nama  # mengandung telur


def _bahan(nama, kalori, protein, kategori):
    return Makanan(nama, kalori, protein, 5.0, 10.0, alergen=[],
                   sumber="tkpi", kategori=kategori)


# meniru isi food_db asli: bahan sehari-hari bercampur satwa dilindungi,
# daging tak lazim, dan sisa OCR -- ketiganya tak boleh ikut direkomendasikan
DATA_CAMPUR = [
    _bahan("udang, segar", 91, 21, "protein_hewani"),
    _bahan("ikan kakap, segar", 92, 20, "protein_hewani"),
    _bahan("daging sapi, segar", 207, 18, "protein_hewani"),
    _bahan("kacang tanah rebus dg kulit", 360, 14, "protein_nabati"),
    _bahan("kangkung", 28, 3, "sayur"),
    _bahan("apel", 52, 0.3, "buah"),
    _bahan("telur penyu, segar", 144, 13, "protein_hewani"),
    _bahan("telur burung maleo, segar", 185, 13, "protein_hewani"),
    _bahan("babi, daging, kurus, segar", 376, 14, "protein_hewani"),
    _bahan("kuda, daging, segar", 118, 18, "protein_hewani"),
    _bahan("ayam, dideh/darah, segar", 75, 14, "protein_hewani"),
    _bahan("kacang tanah sangan kzgpi- l990", 525, 23, "protein_nabati"),
]


def test_rekomendasi_cutting_utamakan_protein():
    rek = rekomendasikan(DATA_CAMPUR, Goal.CUTTING, alergi=[], jumlah=3)
    assert len(rek) == 3
    # yang teratas harus makanan berprotein tinggi (mis. ayam/ikan)
    assert rek[0].makanan.protein_g >= 15


def test_rekomendasi_bulking_utamakan_kalori():
    rek = rekomendasikan(DATA_CAMPUR, Goal.BULKING, alergi=[], jumlah=3)
    # bulking -> item teratas berkalori tinggi
    assert rek[0].makanan.kalori >= 190


@pytest.mark.parametrize("goal", [Goal.CUTTING, Goal.BULKING])
def test_rekomendasi_tolak_bahan_tak_pantas(goal):
    nama = [r.makanan.nama for r in rekomendasikan(DATA_CAMPUR, goal, jumlah=12)]
    # satwa dilindungi undang-undang
    assert not any("penyu" in n or "maleo" in n for n in nama)
    # daging yang tak lazim jadi menu umum di Indonesia
    assert not any("babi" in n or "kuda" in n for n in nama)
    # bagian hewan yang tak pantas ditawarkan sebagai menu
    assert not any("dideh" in n or "darah" in n for n in nama)
    # sisa OCR dari ekstraksi PDF TKPI
    assert not any(any(c.isdigit() for c in n) for n in nama)
    assert nama, "daftar kurasi tidak boleh habis tersaring"


def test_kurasi_tidak_memuat_nama_yang_tak_ada_di_basis_data():
    # daftar kurasi pernah memuat nama yang tak pernah cocok (mis. "daging sapi"
    # sedangkan TKPI menamainya lain), sehingga kolam pilihan menyempit diam-diam
    tkpi = [m for m in muat_makanan() if m.sumber == "tkpi"]
    ada = {_bersih(m.nama) for m in tkpi}
    mati = [n for grup in PILIHAN_UMUM.values() for n in grup if n not in ada]
    assert mati == []


def test_rekomendasi_kosong_kalau_semua_teralergi():
    # makanan sempit yang semua beralergen -> hasil kosong
    data = [
        Makanan("telur dadar", 154, 10, 11, 1, alergen=["telur"]),
        Makanan("susu sapi", 61, 3, 3, 5, alergen=["susu"]),
    ]
    rek = rekomendasikan(data, Goal.CUTTING, alergi=["telur", "susu"])
    assert rek == []
