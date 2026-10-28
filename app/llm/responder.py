from __future__ import annotations
import re
from dataclasses import dataclass
from app.core.models import EstimasiWaktu, Goal, NutritionTarget, Progress, Rekomendasi
from app.llm import prompt as P
from app.llm.client import generate_rinci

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

MAKS_TOKEN_PENDEK = 220
MAKS_TOKEN_PANJANG = 600

_LABEL_PEMBUKA = re.compile(
    r"^\s*(?:nutrigoal|coach|asisten|balasan|jawaban|respons|output)\s*:\s*", re.I)
_BLOK_KODE = re.compile(r"^\s*```[a-z]*\s*|\s*```\s*$", re.I)
_BUTIR = re.compile(r"^([ \t]*)[*+]\s+", re.M)
_JUDUL = re.compile(r"^[ \t]*#{1,6}[ \t]*", re.M)
_TEBAL = re.compile(r"\*\*(.+?)\*\*", re.S)
_MIRING = re.compile(r"\*(.+?)\*", re.S)
_GARIS_BAWAH = re.compile(r"__(.+?)__", re.S)
_KUTIP_KODE = re.compile(r"`+([^`]+)`+")
_KOSONG_BERLEBIH = re.compile(r"\n{3,}")
_PASANGAN_KUTIP = (('"', '"'), ("'", "'"), ("“", "”"), ("‘", "’"))


def _rapikan(teks: str) -> str:
    """Buang penanda markdown dan bungkus kutip dari balasan model.

    Antarmuka menampilkan balasan sebagai teks biasa (`ChatPanel.tsx` merender
    `{p.teks}` tanpa pustaka markdown apa pun), jadi `**tebal**` sampai ke
    pengguna sebagai bintang literal. Model juga kerap membungkus seluruh
    balasannya dalam tanda kutip atau mengawalinya dengan label peran.
    """
    if not teks:
        return ""
    t = _BLOK_KODE.sub("", teks.strip())
    t = _BUTIR.sub(r"\1- ", t)
    t = _JUDUL.sub("", t)
    t = _TEBAL.sub(r"\1", t)
    t = _GARIS_BAWAH.sub(r"\1", t)
    t = _MIRING.sub(r"\1", t)
    t = _KUTIP_KODE.sub(r"\1", t)
    t = _LABEL_PEMBUKA.sub("", t.strip())
    for buka, tutup in _PASANGAN_KUTIP:
        isi = t.strip()
        if (len(isi) > 2 and isi.startswith(buka) and isi.endswith(tutup)
                and buka not in isi[1:-1] and tutup not in isi[1:-1]):
            t = isi[1:-1]
    t = _KOSONG_BERLEBIH.sub("\n\n", t)
    return "\n".join(baris.rstrip() for baris in t.split("\n")).strip()


_AKHIR_KALIMAT = re.compile(r"[.!?…](?=[\s\"'”’)]*$)|[.!?…]\s")


def _buang_kalimat_gantung(teks: str) -> str:
    """Pangkas kalimat terakhir yang terputus karena balasan kena batas token.

    Pemotongan di tengah angka adalah yang paling berbahaya: satu balasan
    onboarding pernah berhenti pada "laju penurunan berat badan 0", yang
    terbaca sebagai angka padahal cuma potongan. Hanya dipakai bila provider
    memang melaporkan balasannya terpotong, jadi tidak ada teks utuh yang
    ikut terbuang.
    """
    akhir = [m.end() for m in _AKHIR_KALIMAT.finditer(teks)]
    return teks[:akhir[-1]].strip() if akhir else teks


def _jalankan(prompt_teks: str, maks: int = MAKS_TOKEN_PENDEK) -> BalasanLLM:
    mentah, terpotong = generate_rinci(P.SYSTEM_PROMPT, prompt_teks,
                                       max_output_tokens=maks)
    teks = _rapikan(mentah)
    if terpotong:
        teks = _buang_kalimat_gantung(teks)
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
    # sambutan menyebut TDEE, target, tiga makro, selisih berat, dan perkiraan
    # waktu sekaligus, jadi jatah pendek selalu memotongnya di tengah
    return _jalankan(P.prompt_onboarding(nama, target, est), MAKS_TOKEN_PANJANG)

def balas_rekomendasi(rekomendasi: list[Rekomendasi], goal: Goal) -> BalasanLLM:
    return _jalankan(P.prompt_rekomendasi(rekomendasi, goal), MAKS_TOKEN_PANJANG)

def balas_progress(progress: Progress, goal: Goal) -> BalasanLLM:
    return _jalankan(P.prompt_progress(progress, goal))

def balas_mealplan(mp) -> BalasanLLM:
    return _jalankan(P.prompt_mealplan(mp), MAKS_TOKEN_PANJANG)
