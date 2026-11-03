"""Unit test saran olahraga berulang: permintaan saran lain memberi yang lain,
bukan daftar yang sama, dan berhenti sopan saat pilihannya habis."""

import pytest

from app.core.models import Aktivitas, Gender, ProfilPengguna
from app.food_matcher.matcher import FoodMatcher
from app.orchestrator.session import Sesi
from app.rule_engine.exercise import (JUMLAH_SARAN, PILIHAN_SARAN,
                                      OlahragaMatcher, saran_olahraga)


@pytest.fixture(scope="module")
def matcher_asli() -> FoodMatcher:
    return FoodMatcher()


def _sesi(matcher_asli) -> Sesi:
    s = Sesi(matcher_asli, pakai_llm=False)
    s.set_profil(ProfilPengguna(nama="Budi", gender=Gender.PRIA, umur=25,
                                tinggi=175, berat=80, target_berat=72,
                                aktivitas=Aktivitas.SEDANG))
    return s


def _nama(balasan: str) -> list[str]:
    return [b[2:].split(" ±")[0] for b in balasan.split("\n") if b.startswith("- ")]


def test_kecuali_mengeluarkan_yang_sudah_disebut():
    m = OlahragaMatcher()
    pertama = {n for n, _, _ in saran_olahraga(m, 80)}
    kedua = {n for n, _, _ in saran_olahraga(m, 80, kecuali=pertama)}
    assert pertama and kedua
    assert not (pertama & kedua)


def test_pilihan_saran_cukup_untuk_beberapa_ronde():
    assert len(PILIHAN_SARAN) >= JUMLAH_SARAN * 4


@pytest.mark.parametrize("lanjutan", ["ada saran lain gak", "ada lagi gak",
                                      "yang lain dong", "lainnya",
                                      "berikan gua saran lain untuk olahraganya"])
def test_minta_saran_lain_tidak_mengulang(matcher_asli, lanjutan):
    """Permintaan saran lain dulu dijawab daftar yang persis sama, karena tidak
    ada yang mengingat apa yang sudah disebut."""
    s = _sesi(matcher_asli)
    pertama = _nama(s.pesan("rekomendasi olahraga dong"))
    kedua = _nama(s.pesan(lanjutan))
    assert pertama and kedua
    assert not set(pertama) & set(kedua)


def test_minta_saran_lain_tanpa_kata_olahraga_tetap_nyambung(matcher_asli):
    s = _sesi(matcher_asli)
    pertama = _nama(s.pesan("rekomendasi olahraga dong"))
    kedua = _nama(s.pesan("ada lagi"))
    assert kedua and not set(pertama) & set(kedua)


def test_permintaan_baru_mengulang_dari_awal(matcher_asli):
    s = _sesi(matcher_asli)
    pertama = _nama(s.pesan("rekomendasi olahraga dong"))
    s.pesan("ada lagi")
    ulang = _nama(s.pesan("rekomendasi olahraga dong"))
    assert ulang == pertama


def test_pilihan_habis_dijawab_sopan(matcher_asli):
    s = _sesi(matcher_asli)
    s.pesan("rekomendasi olahraga dong")
    for _ in range(len(PILIHAN_SARAN)):
        balasan = s.pesan("ada lagi")
    assert "semua yang aku punya" in balasan
    assert "semua yang aku punya" in s.pesan("ada lagi")


def test_saran_jadi_pilihan_siap_klik(matcher_asli):
    s = _sesi(matcher_asli)
    balasan = s.pesan("rekomendasi olahraga dong")
    assert s.opsi_balasan == _nama(balasan)
    lanjut = s.pesan(s.opsi_balasan[0])
    assert "berapa lama" in lanjut.lower()


def test_minta_menu_lain_tidak_direbut_saran_olahraga(matcher_asli):
    s = _sesi(matcher_asli)
    s.pesan("rekomendasi olahraga dong")
    balasan = s.pesan("minta menu lain")
    assert "kkal/jam" not in balasan
