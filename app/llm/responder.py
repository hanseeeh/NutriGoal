from __future__ import annotations
import re
from dataclasses import dataclass, field
from app.core.models import EstimasiWaktu, Goal, NutritionTarget, Progress, Rekomendasi
from app.llm import prompt as P
from app.llm.client import generate_rinci

@dataclass
class BalasanLLM:
    teks: str
    angka_diberikan: list[str]
    angka_mengarang: list[str]
    angka_hilang: list[str] = field(default_factory=list)
    gaya_dilarang: list[str] = field(default_factory=list)

    @property
    def terverifikasi(self) -> bool:
        return not (self.angka_mengarang or self.angka_hilang or self.gaya_dilarang)


KATA_DILARANG = ("pengguna", "user", "klien", "pasien")

_SAPAAN_SALAH = re.compile(r"\b(?:%s)\b" % "|".join(KATA_DILARANG), re.I)

_POLA_SAPA_NAMA = re.compile(
    r"(?i:\b(?:oke|ok|halo|hai|hei|hey|mantap|siap|wah)\b)[,!]?\s+"
    r"([A-Z][a-zA-Z]{2,15})\b")

MAKS_KALIMAT_SAMBUTAN = 4
MAKS_KALIMAT_REKOMENDASI = 3

_PEMISAH_KALIMAT = re.compile(r"(?<=[.!?…])\s+")


BUKAN_NAMA = frozenset((
    "kamu", "kak", "bro", "sis", "mantap", "siap", "oke", "selamat", "semangat",
    "ayo", "yuk", "wah", "sip", "jangan", "sekarang", "tetap", "hari", "total",
    "sisa", "makan", "nutrigoal",
    "saya", "aku", "kita", "kami", "anda", "dia", "mereka", "beliau",
    "halo", "hai", "hei", "terima", "kasih", "maaf", "yang", "ini", "itu",
    "kalau", "untuk", "dengan", "tapi", "jadi", "ingat", "coba", "mari",
))


def _periksa_gaya(teks: str, nama: str | None = None) -> list[str]:
    salah = {m.lower() for m in _SAPAAN_SALAH.findall(teks)}
    benar = (nama or "").strip().lower()
    for sapa in _POLA_SAPA_NAMA.findall(teks):
        kandidat = sapa.lower()
        if kandidat in BUKAN_NAMA or kandidat == benar:
            continue
        salah.add(f"nama asing: {sapa}")
    return sorted(salah)


def _batasi_kalimat(teks: str, maks: int) -> str:
    satu = " ".join(b.strip() for b in teks.splitlines() if b.strip())
    kalimat = [k for k in _PEMISAH_KALIMAT.split(satu) if k.strip()]
    return " ".join(kalimat[:maks]).strip()


AMBANG_ANGKA_BEBAS = 12

_SATUAN = r"(?:kkal|kalori|kg|kilo|%|persen|minggu|hari|bulan|gram|gr|g)"
_ANGKA = re.compile(r"\d+(?:[.,]\d+)?")
_ANGKA_BERSATUAN = re.compile(rf"(\d+(?:[.,]\d+)?)\s*{_SATUAN}\b", re.I)


def _normal_angka(angka: str) -> str:
    t = str(angka).strip().replace(",", ".")
    if "." in t:
        t = t.rstrip("0").rstrip(".")
    return t or "0"


def _bentuk(angka: str) -> set[str]:
    polos = re.sub(r"\D", "", str(angka)).lstrip("0")
    return {_normal_angka(angka), polos or "0"}


def _himpunan(teks: str) -> set[str]:
    sah: set[str] = set()
    for a in _ANGKA.findall(teks):
        sah |= _bentuk(a)
    return sah


def _angka_dalam(teks: str) -> list[str]:
    return [_normal_angka(a) for a in _ANGKA.findall(teks)]


def _periksa_grounding(balasan: str, data_prompt: str,
                       wajib: tuple[float, ...] = ()) -> tuple[list[str], list[str], list[str]]:
    sah = _himpunan(data_prompt)
    ada = _himpunan(balasan)
    bersatuan = set(_ANGKA_BERSATUAN.findall(balasan))

    mengarang = []
    for a in _ANGKA.findall(balasan):
        if _bentuk(a) & sah:
            continue
        polos = re.sub(r"\D", "", a) or "0"
        if ("," in a or "." in a) or a in bersatuan or int(polos) > AMBANG_ANGKA_BEBAS:
            mengarang.append(_normal_angka(a))

    hilang = []
    for w in wajib:
        bentuk = _bentuk(f"{w:.0f}") | _bentuk(f"{w:.1f}")
        if not (bentuk & ada):
            hilang.append(_normal_angka(f"{w:.0f}"))

    return sorted(sah), mengarang, hilang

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


def _jalankan(prompt_teks: str, maks: int = MAKS_TOKEN_PENDEK,
              wajib: tuple[float, ...] = (),
              maks_kalimat: int | None = None,
              nama: str | None = None) -> BalasanLLM:
    mentah, terpotong = generate_rinci(P.SYSTEM_PROMPT, prompt_teks,
                                       max_output_tokens=maks)
    teks = _rapikan(mentah)
    if terpotong:
        teks = _buang_kalimat_gantung(teks)
    if maks_kalimat:
        teks = _batasi_kalimat(teks, maks_kalimat)
    diberikan, mengarang, hilang = _periksa_grounding(teks, prompt_teks, wajib)
    return BalasanLLM(teks=teks, angka_diberikan=diberikan,
                      angka_mengarang=mengarang, angka_hilang=hilang,
                      gaya_dilarang=_periksa_gaya(teks))

def balas_target(target: NutritionTarget) -> BalasanLLM:
    return _jalankan(P.prompt_target(target), wajib=(target.target_kalori,))

def balas_lapor_makanan(nama_makanan, kalori_makanan, total_kalori,
                        target_kalori, sisa_kalori, nama=None) -> BalasanLLM:
    return _jalankan(P.prompt_lapor_makanan(nama_makanan, kalori_makanan, total_kalori,
                                            target_kalori, sisa_kalori, nama),
                     wajib=(kalori_makanan, sisa_kalori), nama=nama)

def balas_lapor_olahraga(nama_olahraga, kalori_terbakar, net_kalori,
                         target_kalori, sisa_kalori, nama=None) -> BalasanLLM:
    return _jalankan(P.prompt_lapor_olahraga(nama_olahraga, kalori_terbakar, net_kalori,
                                             target_kalori, sisa_kalori, nama),
                     wajib=(kalori_terbakar, sisa_kalori), nama=nama)

def balas_peringatan_olahraga(nama_olahraga, kalori_terbakar, net_kalori,
                              bmr, target_kalori) -> BalasanLLM:
    return _jalankan(P.prompt_peringatan_olahraga(nama_olahraga, kalori_terbakar,
                                                  net_kalori, bmr, target_kalori),
                     wajib=(kalori_terbakar, net_kalori, bmr))

def balas_penolakan(alasan, batas_bawah, batas_atas) -> BalasanLLM:
    return _jalankan(P.prompt_penolakan_guardrail(alasan, batas_bawah, batas_atas),
                     wajib=(batas_bawah, batas_atas))

def balas_tidak_ketemu(nama_dicari: str) -> BalasanLLM:
    return _jalankan(P.prompt_tidak_ketemu(nama_dicari))

def balas_motivasi(pesan_pengguna: str) -> BalasanLLM:
    return _jalankan(P.prompt_motivasi(pesan_pengguna))

def balas_rujuk_dokter(kategori: str) -> BalasanLLM:
    return _jalankan(P.prompt_rujuk_dokter(kategori))

def balas_onboarding(nama, target: NutritionTarget, est: EstimasiWaktu) -> BalasanLLM:
    return _jalankan(P.prompt_onboarding(nama, target, est), MAKS_TOKEN_PANJANG,
                     wajib=(target.tdee, target.target_kalori),
                     maks_kalimat=MAKS_KALIMAT_SAMBUTAN, nama=nama)

def balas_rekomendasi(rekomendasi: list[Rekomendasi], goal: Goal) -> BalasanLLM:
    return _jalankan(P.prompt_rekomendasi(rekomendasi, goal), MAKS_TOKEN_PANJANG,
                     maks_kalimat=MAKS_KALIMAT_REKOMENDASI)

def balas_progress(progress: Progress, goal: Goal) -> BalasanLLM:
    return _jalankan(P.prompt_progress(progress, goal), wajib=(progress.persen,))

def balas_mealplan(mp) -> BalasanLLM:
    return _jalankan(P.prompt_mealplan(mp), MAKS_TOKEN_PANJANG)
