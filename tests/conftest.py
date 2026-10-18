"""Fixture bersama untuk semua tes (auto-discovered pytest, tanpa import antar-tes).

FakeEmbedder = embedder palsu deterministik supaya tes cepat & tanpa mengunduh
model / akses internet. Kualitas semantic search MODEL ASLI diuji terpisah di
test_semantic_asli.py (hanya jalan bila diminta)."""

import math
import os

import pytest

# Tes menguji lapisan rule-based: paksa jalur regex supaya cepat & deterministik
# (tanpa memuat IndoBERT ~500 MB). Di produksi default-nya justru model IndoBERT.
os.environ.setdefault("NLU_MODEL", "0")
os.environ.setdefault("NLU_NER", "0")

from app.food_matcher.embedder import Embedder
from app.food_matcher.loader import PATH_CSV_DUMMY
from app.food_matcher.matcher import FoodMatcher
from app.orchestrator.session import Sesi

ALPHABET = "abcdefghijklmnopqrstuvwxyz "


class FakeEmbedder(Embedder):
    """Embedder 'bag of characters': teks identik -> vektor identik (similarity 1.0);
    teks berisi huruf langka -> similarity ~0. Cukup untuk menguji logika threshold
    & percabangan tanpa model berat."""

    def __init__(self) -> None:      # sengaja tak panggil super (tanpa model)
        pass

    def embed(self, teks: list[str]) -> list[list[float]]:
        return [self._vec(t) for t in teks]

    @staticmethod
    def _vec(t: str) -> list[float]:
        v = [0.0] * len(ALPHABET)
        for ch in t.lower():
            i = ALPHABET.find(ch)
            if i >= 0:
                v[i] += 1.0
        norm = math.sqrt(sum(x * x for x in v)) or 1.0
        return [x / norm for x in v]


@pytest.fixture(scope="module")
def matcher() -> FoodMatcher:
    """Food matcher: data dummy kecil + embedder palsu -> cepat, terkontrol."""
    return FoodMatcher(path_csv=PATH_CSV_DUMMY, embedder=FakeEmbedder(), threshold=0.5)


@pytest.fixture
def sesi(matcher) -> Sesi:
    """Sesi orkestrator mode deterministik (pakai_llm=False)."""
    return Sesi(matcher, pakai_llm=False)
