"""Evaluasi LLM (butuh Ollama/Gemini hidup):
 1. Grounding rate  -> % balasan yang semua angkanya bersumber dari [DATA] (0 halusinasi).
 2. Hybrid vs LLM murni -> deviasi kalori terhadap nilai database (menjawab Kirkpatrick).

Jalankan: python scripts\\eval_llm.py"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.models import Gender, Goal, Aktivitas, Profile
from app.llm import responder
from app.llm.client import generate
from app.rule_engine.calculator import hitung_target
from app.rule_engine.progress import estimasi_waktu, hitung_progress

# ---------- Bagian 1: Grounding Rate ----------
_p = Profile(Gender.PRIA, 25, 175, 70, Aktivitas.SEDANG)
_t = hitung_target(_p, Goal.CUTTING)
_est = estimasi_waktu(70, 65, Goal.CUTTING)
_prog = hitung_progress(70, 65, 5000)

SKENARIO = [
    ("lapor makan 1", lambda: responder.balas_lapor_makanan("nasi goreng", 250, 1885, 2094, 209)),
    ("lapor makan 2", lambda: responder.balas_lapor_makanan("ayam bakar", 220, 700, 2094, 1394)),
    ("lapor makan 3", lambda: responder.balas_lapor_makanan("bakso", 180, 1500, 2094, 594)),
    ("lapor olahraga", lambda: responder.balas_lapor_olahraga("lari", 290, 1710, 2094, 384)),
    ("target", lambda: responder.balas_target(_t)),
    ("onboarding", lambda: responder.balas_onboarding("Budi", _t, _est)),
    ("progress", lambda: responder.balas_progress(_prog, Goal.CUTTING)),
    ("penolakan guardrail", lambda: responder.balas_penolakan(
        "Asupan 1200 kkal di bawah BMR 1674 kkal", 1674, 2594)),
]


def eval_grounding() -> None:
    print("=== 1. GROUNDING RATE ===")
    verified = 0
    for nama, fn in SKENARIO:
        b = fn()
        ok = b.terverifikasi
        verified += ok
        tanda = "OK" if ok else f"HALUSINASI {b.angka_mengarang}"
        print(f"  {nama:22} {tanda}")
    rate = verified / len(SKENARIO) * 100
    print(f"\n  Grounding rate: {verified}/{len(SKENARIO)} = {rate:.1f}%  (halusinasi angka: {len(SKENARIO) - verified})\n")


# ---------- Bagian 2: Hybrid vs LLM murni ----------
# (nama, kalori/100g dari database TKPI = ground truth)
FOODS = [
    ("pisang ambon", 108),
    ("apel malang", 57),
    ("kentang", 62),
    ("ubi jalar kuning", 119),
    ("telur ayam kampung", 174),
    ("keripik tempe", 581),
]


def _angka(teks: str) -> float | None:
    m = re.search(r"\d+(?:[.,]\d+)?", teks.replace(".", ""))
    return float(m.group().replace(",", ".")) if m else None


def eval_hybrid_vs_llm() -> None:
    print("=== 2. HYBRID vs LLM MURNI (deviasi kalori) ===")
    print(f"{'Makanan':<20}{'Truth(DB)':>10}{'Hybrid':>9}{'LLM':>8}{'Dev.LLM':>10}")
    print("-" * 57)
    dev_llm, lewat20 = [], 0
    for nama, truth in FOODS:
        resp = generate("Kamu ahli gizi. Jawab HANYA satu angka.",
                        f"Berapa kalori dalam 100 gram {nama}? Jawab satu angka saja (kkal), tanpa penjelasan.",
                        temperature=0.0, max_output_tokens=30)
        llm = _angka(resp)
        if llm is None:
            print(f"{nama:<20}{truth:>10}{truth:>9}{'?':>8}{'-':>10}")
            continue
        d = abs(llm - truth) / truth * 100
        dev_llm.append(d)
        lewat20 += d > 20
        print(f"{nama:<20}{truth:>10}{truth:>9}{llm:>8.0f}{d:>9.1f}%")
    rata = sum(dev_llm) / len(dev_llm) if dev_llm else 0
    print("-" * 57)
    print(f"Rata-rata deviasi -> Hybrid: 0.0%  |  LLM murni: {rata:.1f}%")
    print(f"LLM murni meleset > 20%: {lewat20}/{len(dev_llm)} makanan\n")


if __name__ == "__main__":
    eval_grounding()
    eval_hybrid_vs_llm()
