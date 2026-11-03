"""Unit test pemilahan permintaan saran: minta olahraga tidak boleh dijawab
menu makanan, dan sebaliknya. Permintaan daftar dijawab daftar, pertanyaan satu
olahraga dijawab kalori per jamnya."""

import pytest

from app.core.models import Aktivitas, Gender, ProfilPengguna
from app.food_matcher.matcher import FoodMatcher
from app.orchestrator.session import Sesi

MINTA_OLAHRAGA = [
    "rekomendasi olahraga dong",
    "saran aktivitas dong",
    "rekomendasi buat bakar kalori",
    "gerakan apa yang cocok buat aku",
    "aktivitas fisik apa yang bagus",
    "rekomendasi fitness",
    "olahraganya apa aja yang bagus",
    "latihannya apa ya",
    "pilihan olahraga apa aja",
    "olah raga apa ya",
]

MINTA_MAKANAN = [
    "kasih rekomendasi makanan",
    "minta menu",
    "rekomendasi makanan sehat dong",
    "saran menu sarapan",
    "cemilan apa yang bagus",
]

TANYA_SATU_OLAHRAGA = ["boxing gimana", "kalau renang berapa kalorinya",
                       "zumba itu berapa kkal"]


@pytest.fixture(scope="module")
def matcher_asli() -> FoodMatcher:
    return FoodMatcher()


def _sesi(matcher_asli) -> Sesi:
    s = Sesi(matcher_asli, pakai_llm=False)
    s.set_profil(ProfilPengguna(nama="Budi", gender=Gender.PRIA, umur=25,
                                tinggi=175, berat=70, target_berat=65,
                                aktivitas=Aktivitas.SEDANG))
    return s


@pytest.mark.parametrize("teks", MINTA_OLAHRAGA)
def test_minta_olahraga_tidak_dijawab_menu(matcher_asli, teks):
    balasan = _sesi(matcher_asli).pesan(teks)
    assert "kkal/jam" in balasan
    assert "Menu" not in balasan


@pytest.mark.parametrize("teks", MINTA_MAKANAN)
def test_minta_makanan_tidak_dijawab_olahraga(matcher_asli, teks):
    balasan = _sesi(matcher_asli).pesan(teks)
    assert "kkal/jam" not in balasan
    assert "Karbohidrat" in balasan or "kkal" in balasan


@pytest.mark.parametrize("teks", TANYA_SATU_OLAHRAGA)
def test_tanya_satu_olahraga_dijawab_per_jam(matcher_asli, teks):
    balasan = _sesi(matcher_asli).pesan(teks)
    assert "per jam" in balasan
    assert "kkal/jam" not in balasan
