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
    diberikan, mengarang, hilang = _periksa_grounding(balasan, data)
    assert mengarang == []          # tidak ada yang mengarang
    assert hilang == []
    assert "2094" in diberikan


def test_grounding_tangkap_angka_mengarang():
    data = "[DATA]\n- Target kalori harian: 2094 kkal\n"
    # LLM 'mengarang' 350 yang tidak ada di data
    balasan = "Target kamu 2094 kkal, defisitnya 350 kkal."
    _, mengarang, _ = _periksa_grounding(balasan, data)
    assert "350" in mengarang


def test_grounding_abaikan_angka_kecil_tanpa_satuan():
    # angka kecil tanpa satuan gizi (porsi/kali/gelas) bukan klaim atas data
    data = "[DATA]\n- Kalori: 500 kkal\n"
    balasan = "Makan 3 kali sehari ya, ini 500 kkal."
    _, mengarang, _ = _periksa_grounding(balasan, data)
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


# ==================================================================
# Perapian bentuk balasan (tidak butuh API)
# ==================================================================

from app.llm.responder import _rapikan
from app.llm.prompt import SYSTEM_PROMPT


@pytest.mark.parametrize("mentah,bersih", [
    ('"Halo! Nasi goreng dicatat."', "Halo! Nasi goreng dicatat."),
    ("**Halo Budi!** Target *2094 kkal*.", "Halo Budi! Target 2094 kkal."),
    ("NutriGoal: Sip, dicatat ya!", "Sip, dicatat ya!"),
    ("Balasan: mantap!", "mantap!"),
    ("Pakai `nasi goreng` ya.", "Pakai nasi goreng ya."),
    ("__Semangat__ terus!", "Semangat terus!"),
    ("### Menu\n* nasi\n* ayam", "Menu\n- nasi\n- ayam"),
    ("  Sisa 1465 kkal.  ", "Sisa 1465 kkal."),
    ("", ""),
])
def test_rapikan_membuang_penanda_markdown(mentah, bersih):
    # ChatPanel.tsx merender {p.teks} sebagai teks biasa, tanpa pustaka
    # markdown apa pun, jadi '**tebal**' sampai ke pengguna sebagai bintang
    assert _rapikan(mentah) == bersih


def test_rapikan_tidak_menyentuh_kutip_di_tengah():
    teks = 'Dia bilang "mantap" tadi.'
    assert _rapikan(teks) == teks


def test_rapikan_menyisakan_blok_kode_sebagai_teks():
    assert _rapikan("```\nSarapan: nasi 180 kkal\n```") == "Sarapan: nasi 180 kkal"


def test_rapikan_tidak_merusak_angka():
    import re
    mentah = "**Total 1676 kkal**, sisa *465 kkal* dari 2094."
    assert re.findall(r"\d+", _rapikan(mentah)) == ["1676", "465", "2094"]


def test_prompt_melarang_markdown_dan_sapaan_pengguna():
    s = SYSTEM_PROMPT.lower()
    assert "markdown" in s
    assert "tanda kutip" in s
    assert '"pengguna"' in s


@pytest.mark.parametrize("mentah,bersih", [
    ("Target 2094 kkal. Laju penurunan berat badan 0",
     "Target 2094 kkal."),
    ("Mantap! Sisa jatah 1629 kkal. Jangan lupa minum air dan",
     "Mantap! Sisa jatah 1629 kkal."),
    ("Oke. Sisa 1629 kkal.", "Oke. Sisa 1629 kkal."),
    ("Tanpa titik sama sekali", "Tanpa titik sama sekali"),
])
def test_kalimat_gantung_dipangkas(mentah, bersih):
    # pemotongan di tengah angka paling berbahaya: satu sambutan pernah
    # berhenti pada "laju penurunan berat badan 0"
    from app.llm.responder import _buang_kalimat_gantung
    assert _buang_kalimat_gantung(mentah) == bersih


def test_pemotongan_dilaporkan_provider(monkeypatch):
    # hanya dipangkas bila provider memang bilang balasannya kena batas token,
    # supaya teks yang utuh tidak ikut terbuang
    import app.llm.responder as R
    panggil = {}

    def palsu(system, user, temperature=0.7, max_output_tokens=1500):
        panggil["maks"] = max_output_tokens
        return "Halo. Sisa 1629 kkal dan", panggil["terpotong"]

    monkeypatch.setattr(R, "generate_rinci", palsu)

    panggil["terpotong"] = True
    assert R._jalankan("[DATA]\n- Sisa: 1629 kkal").teks == "Halo."

    panggil["terpotong"] = False
    assert R._jalankan("[DATA]\n- Sisa: 1629 kkal").teks == "Halo. Sisa 1629 kkal dan"


def test_sambutan_dapat_jatah_token_panjang(monkeypatch):
    import app.llm.responder as R
    dipakai = {}

    def palsu(system, user, temperature=0.7, max_output_tokens=1500):
        dipakai["maks"] = max_output_tokens
        return "Halo Budi.", False

    monkeypatch.setattr(R, "generate_rinci", palsu)
    from app.rule_engine.calculator import hitung_target
    from app.rule_engine.progress import estimasi_waktu
    p = Profile(Gender.PRIA, 25, 175, 70, Aktivitas.SEDANG)
    R.balas_onboarding("Budi", hitung_target(p, Goal.CUTTING),
                       estimasi_waktu(70, 65, Goal.CUTTING))
    assert dipakai["maks"] == R.MAKS_TOKEN_PANJANG


def test_grounding_desimal_koma_tidak_lolos():
    """Aturan lama hanya memeriksa bilangan bulat di atas 12, sehingga '2,3 kg'
    terbaca sebagai angka 2 dan 3 lalu lolos: penguji diberi tahu turun 2,3 kg
    padahal mesin aturan mengestimasi 0,3 kg."""
    data = "[DATA]\n- Berat awal: 88.0 kg\n- Estimasi sekarang: 87.7 kg\n"
    _, mengarang, _ = _periksa_grounding("kamu udah turun 2,3 kg!", data)
    assert "2.3" in mengarang


def test_grounding_angka_kecil_bersatuan_tidak_lolos():
    data = "[DATA]\n- Berat awal: 88.0 kg\n- Target: 78.0 kg\n"
    _, mengarang, _ = _periksa_grounding("kamu sudah turun 5 kg", data)
    assert "5" in mengarang


def test_grounding_persen_desimal_tidak_lolos():
    data = "[DATA]\n- Persen: 0\n- Sisa: 5.0 kg\n"
    _, mengarang, _ = _periksa_grounding("kamu mencapai 71,4% dari tujuanmu", data)
    assert "71.4" in mengarang


def test_grounding_ribuan_gaya_indonesia_lolos():
    """Model menulis 1.987 untuk 1987; kalau dibaca sebagai desimal, angka yang
    justru benar malah dianggap mengarang."""
    data = "[DATA]\n- Target kalori: 1987 kkal\n"
    _, mengarang, _ = _periksa_grounding("targetmu 1.987 kkal per hari", data)
    assert mengarang == []


def test_grounding_desimal_yang_memang_ada_lolos():
    data = "[DATA]\n- Laju aman: 0.45 kg/minggu\n- Estimasi: 87.7 kg\n"
    _, mengarang, _ = _periksa_grounding(
        "lajunya 0,45 kg per minggu, estimasi 87,7 kg", data)
    assert mengarang == []


def test_grounding_angka_kunci_wajib_muncul():
    """Penjagaan lama hanya melarang angka karangan, bukan angka yang dibuang,
    sehingga peringatan defisit ekstrem pernah sampai tanpa satu angka pun."""
    data = "[DATA]\n- Kalori terbakar: 273 kkal\n- Net: 192 kkal\n- BMR: 1742 kkal\n"
    kosong = "Kalau kalorimu sudah di bawah BMR, jangan lupa makan seimbang ya!"
    _, mengarang, hilang = _periksa_grounding(kosong, data, wajib=(273.0, 192.0, 1742.0))
    assert mengarang == []
    assert set(hilang) == {"273", "192", "1742"}


def test_grounding_angka_kunci_lengkap_lolos():
    data = "[DATA]\n- Kalori terbakar: 273 kkal\n- Net: 192 kkal\n- BMR: 1742 kkal\n"
    penuh = "lari bakar 273 kkal, asupan bersihmu 192 kkal di bawah BMR 1742 kkal"
    _, mengarang, hilang = _periksa_grounding(penuh, data, wajib=(273.0, 192.0, 1742.0))
    assert mengarang == [] and hilang == []


def test_balasan_tak_terverifikasi_kalau_angka_hilang():
    from app.llm.responder import BalasanLLM
    assert BalasanLLM("x", [], [], []).terverifikasi is True
    assert BalasanLLM("x", [], ["500"], []).terverifikasi is False
    assert BalasanLLM("x", [], [], ["1742"]).terverifikasi is False


def test_benih_dan_suhu_bisa_dipaku(monkeypatch):
    """Tanpa benih, dua jalan UAT atas naskah yang sama memberi temuan berbeda,
    sehingga hasilnya tidak bisa dilampirkan sebagai bukti."""
    from app.llm import client as C
    monkeypatch.delenv("LLM_SEED", raising=False)
    monkeypatch.delenv("LLM_TEMPERATURE", raising=False)
    assert C._benih() is None
    assert "seed" not in C._opsi_ollama(0.7, 220)
    assert C._suhu(0.7) == 0.7
    monkeypatch.setenv("LLM_SEED", "7")
    monkeypatch.setenv("LLM_TEMPERATURE", "0")
    assert C._opsi_ollama(C._suhu(0.7), 220) == {
        "temperature": 0.0, "num_predict": 220, "seed": 7}
