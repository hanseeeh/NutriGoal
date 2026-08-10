"""
Unit test lapisan LLM (Tahap 4).

Dua jenis:
  - Deterministik (tanpa API): penyusun prompt & penjaga anti-halusinasi.
  - Real API (opsional): set RUN_LLM_TESTS=1 untuk benar-benar memanggil Gemini.
    ($env:RUN_LLM_TESTS=1 di PowerShell)
"""

import os

import pytest

from app.core.models import Aktivitas, Gender, Goal, Profile
from app.rule_engine.calculator import hitung_target
from app.llm import prompt as P
from app.llm.responder import _periksa_grounding, balas_motivasi, balas_target


# ==================================================================
# Deterministik: system prompt berisi aturan keras
# ==================================================================

def test_system_prompt_larang_menghitung():
    sp = P.SYSTEM_PROMPT.lower()
    assert "dilarang menghitung" in sp
    assert "hanya" in sp and "[data]" in sp


# ==================================================================
# Deterministik: prompt menyertakan angka dari rule engine
# ==================================================================

def test_prompt_target_memuat_angka():
    p = Profile(Gender.PRIA, 25, 175, 70, Aktivitas.SEDANG)
    target = hitung_target(p, Goal.CUTTING)
    teks = P.prompt_target(target)
    # angka target kalori & protein harus muncul di prompt
    assert f"{target.target_kalori:.0f}" in teks
    assert f"{target.protein_g:.0f}" in teks
    assert "[DATA]" in teks and "[SITUASI]" in teks


def test_prompt_motivasi_tanpa_angka():
    teks = P.prompt_motivasi("gua lagi males banget")
    assert "tidak ada angka" in teks.lower()
    assert "males" in teks


# ==================================================================
# Deterministik: penjaga anti-halusinasi
# ==================================================================

def test_grounding_lolos_kalau_angka_sesuai():
    data = "[DATA]\n- Target kalori harian: 2094 kkal\n- Protein: 140 g\n"
    balasan = "Target kamu 2094 kkal ya, protein 140 g. Semangat!"
    diberikan, mengarang = _periksa_grounding(balasan, data)
    assert mengarang == []          # tidak ada yang mengarang
    assert 2094 in diberikan


def test_grounding_tangkap_angka_mengarang():
    data = "[DATA]\n- Target kalori harian: 2094 kkal\n"
    # LLM 'mengarang' 350 yang tidak ada di data
    balasan = "Target kamu 2094 kkal, defisitnya 350 kkal."
    diberikan, mengarang = _periksa_grounding(balasan, data)
    assert 350 in mengarang


def test_grounding_abaikan_angka_kecil():
    # angka kecil (porsi/kali) tidak dianggap mengarang
    data = "[DATA]\n- Kalori: 500 kkal\n"
    balasan = "Makan 3 kali sehari ya, ini 500 kkal."
    _, mengarang = _periksa_grounding(balasan, data)
    assert mengarang == []


# ==================================================================
# Real API (opsional)
# ==================================================================

butuh_api = pytest.mark.skipif(
    os.environ.get("RUN_LLM_TESTS") != "1",
    reason="Set RUN_LLM_TESTS=1 untuk memanggil Gemini sungguhan.",
)


@butuh_api
def test_api_motivasi_menghasilkan_teks():
    hasil = balas_motivasi("gua lagi males banget nih bang")
    assert len(hasil.teks) > 0
    # jalur motivasi: tidak boleh ada angka besar yang mengarang
    assert hasil.terverifikasi


@butuh_api
def test_api_target_grounded():
    p = Profile(Gender.PRIA, 25, 175, 70, Aktivitas.SEDANG)
    target = hitung_target(p, Goal.CUTTING)
    hasil = balas_target(target)
    assert len(hasil.teks) > 0
    # angka yang muncul harus berasal dari data yang diberikan
    assert hasil.terverifikasi, f"LLM mengarang angka: {hasil.angka_mengarang}"
