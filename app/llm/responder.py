# Memeriksa dan Menjaga anti Halusinasi

from __future__ import annotations
import re
from dataclasses import dataclass
from app.core.models import EstimasiWaktu, Goal, NutritionTarget, Progress, Rekomendasi
from app.llm import prompt as P
from app.llm.client import generate

@dataclass
class BalasanLLM:
    teks: str
    angka_diberikan: list[int]
    angka_mengarang: list[int]

    @property
    def terverifikasi(self) -> bool:
        return not self.angka_mengarang

def _angka_dalam(teks: str) -> list[int]:
    return [int(x) for x in re.findall(r"\d+", teks)]

def _periksa_grounding(balasan: str, data_prompt: str) -> tuple[list[int], list[int]]:
    diberikan = set(_angka_dalam(data_prompt))
    mengarang = [n for n in _angka_dalam(balasan) if n > 12 and n not in diberikan]
    return sorted(diberikan), mengarang

# Balasan dirancang 1-3 kalimat. Batas token dipasang ketat supaya LLM lokal
# tidak bertele-tele — waktu generasi di CPU sebanding dengan jumlah token.
MAKS_TOKEN_PENDEK = 220      # sapaan, lapor makan/olahraga, progres, motivasi
MAKS_TOKEN_PANJANG = 600     # meal plan & rekomendasi (berisi daftar)


def _jalankan(prompt_teks: str, maks: int = MAKS_TOKEN_PENDEK) -> BalasanLLM:
    teks = generate(P.SYSTEM_PROMPT, prompt_teks, max_output_tokens=maks)
    diberikan, mengarang = _periksa_grounding(teks, prompt_teks)
    return BalasanLLM(teks=teks, angka_diberikan=diberikan, angka_mengarang=mengarang)

def balas_target(target: NutritionTarget) -> BalasanLLM:
    return _jalankan(P.prompt_target(target))

def balas_lapor_makanan(nama_makanan, kalori_makanan, total_kalori,
                        target_kalori, sisa_kalori) -> BalasanLLM:
    return _jalankan(P.prompt_lapor_makanan(nama_makanan, kalori_makanan, total_kalori,
                                            target_kalori, sisa_kalori))

def balas_lapor_olahraga(nama_olahraga, kalori_terbakar, net_kalori,
                         target_kalori, sisa_kalori) -> BalasanLLM:
    return _jalankan(P.prompt_lapor_olahraga(nama_olahraga, kalori_terbakar, net_kalori,
                                             target_kalori, sisa_kalori))

def balas_peringatan_olahraga(nama_olahraga, kalori_terbakar, net_kalori,
                              bmr, target_kalori) -> BalasanLLM:
    return _jalankan(P.prompt_peringatan_olahraga(nama_olahraga, kalori_terbakar,
                                                  net_kalori, bmr, target_kalori))

def balas_penolakan(alasan, batas_bawah, batas_atas) -> BalasanLLM:
    return _jalankan(P.prompt_penolakan_guardrail(alasan, batas_bawah, batas_atas))

def balas_tidak_ketemu(nama_dicari: str) -> BalasanLLM:
    return _jalankan(P.prompt_tidak_ketemu(nama_dicari))

def balas_motivasi(pesan_pengguna: str) -> BalasanLLM:
    return _jalankan(P.prompt_motivasi(pesan_pengguna))

def balas_rujuk_dokter(kategori: str) -> BalasanLLM:
    return _jalankan(P.prompt_rujuk_dokter(kategori))

def balas_onboarding(nama, target: NutritionTarget, est: EstimasiWaktu) -> BalasanLLM:
    return _jalankan(P.prompt_onboarding(nama, target, est))

def balas_rekomendasi(rekomendasi: list[Rekomendasi], goal: Goal) -> BalasanLLM:
    return _jalankan(P.prompt_rekomendasi(rekomendasi, goal), MAKS_TOKEN_PANJANG)

def balas_progress(progress: Progress, goal: Goal) -> BalasanLLM:
    return _jalankan(P.prompt_progress(progress, goal))

def balas_mealplan(mp) -> BalasanLLM:
    return _jalankan(P.prompt_mealplan(mp), MAKS_TOKEN_PANJANG)