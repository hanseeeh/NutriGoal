"""
Tes semantic search dengan MODEL ASLI (Sentence Transformers).

Berat & butuh internet saat pertama (unduh model ±470MB), jadi di-SKIP secara
default. Untuk menjalankan:

    set RUN_MODEL_TESTS=1        (Windows PowerShell: $env:RUN_MODEL_TESTS=1)
    pytest tests/test_semantic_asli.py -v

Tujuan: membuktikan pencocokan makna benar-benar jalan, bukan sekadar cocok
kata persis.
"""

import os

import pytest

from app.core.models import StatusMatch
from app.food_matcher.matcher import FoodMatcher

pytestmark = pytest.mark.skipif(
    os.environ.get("RUN_MODEL_TESTS") != "1",
    reason="Set RUN_MODEL_TESTS=1 untuk menjalankan tes model asli (unduh ~470MB).",
)


@pytest.fixture(scope="module")
def matcher() -> FoodMatcher:
    # Embedder asli + data dummy kecil (stabil untuk uji kualitas semantic).
    from app.food_matcher.loader import PATH_CSV_DUMMY
    return FoodMatcher(path_csv=PATH_CSV_DUMMY, threshold=0.80)


def test_cocok_persis(matcher):
    hasil = matcher.cari("ayam goreng")
    assert hasil.status == StatusMatch.KETEMU
    assert hasil.makanan.nama == "ayam goreng"


def test_cocok_makna_bukan_kata(matcher):
    # "nasi digoreng" secara makna = nasi goreng, walau kata tak persis sama.
    hasil = matcher.cari("nasi yang digoreng")
    assert hasil.status == StatusMatch.KETEMU
    assert "goreng" in hasil.makanan.nama


def test_makanan_asing_ditolak(matcher):
    # Makanan yang jauh dari isi database -> harus ditolak, bukan dipaksa cocok.
    hasil = matcher.cari("sushi salmon roll")
    assert hasil.status == StatusMatch.TIDAK_KETEMU
