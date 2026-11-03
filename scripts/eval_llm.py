"""Evaluasi LLM: grounding rate dan deviasi kalori hybrid vs LLM murni.

Butuh Ollama/Gemini hidup. Skenario dibangkitkan dari food_db.csv dengan seed
tetap, termasuk kasus tanpa angka di mana angka apa pun = halusinasi.
"""

import math
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.models import Aktivitas, Gender, Goal, Profile
from app.food_matcher.loader import muat_makanan
from app.llm import responder
from app.llm.client import generate
from app.planner.mealplan import susun_mealplan
from app.planner.recommender import rekomendasikan
from app.rule_engine.calculator import hitung_target
from app.rule_engine.exercise import hitung_kalori_olahraga
from app.rule_engine.progress import estimasi_waktu, hitung_progress

SEED = 42
N_MAKANAN = 12
N_OLAHRAGA = 4
N_TRUTH = 8


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Selang kepercayaan 95% untuk proporsi (penting karena n kecil)."""
    if n == 0:
        return 0.0, 0.0
    p, d = k / n, 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    m = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return max(0.0, c - m), min(1.0, c + m)


_profil = Profile(Gender.PRIA, 25, 175, 70, Aktivitas.SEDANG)
_target = hitung_target(_profil, Goal.CUTTING)
_est = estimasi_waktu(70, 65, Goal.CUTTING)
_prog = hitung_progress(70, 65, 5000)
_makanan = muat_makanan()


def _skenario_makanan(rnd: random.Random) -> list[tuple]:
    """Lapor makan: nama & kalori diambil dari database, sisa dihitung rule engine."""
    layak = [m for m in _makanan if 30 <= m.kalori <= 600 and len(m.nama) < 40]
    out = []
    for m in rnd.sample(layak, N_MAKANAN):
        kal = round(m.kalori)
        total = round(_target.target_kalori * rnd.uniform(0.3, 0.85))
        sisa = round(_target.target_kalori - total)
        out.append((f"lapor makan: {m.nama[:28]}",
                    lambda m=m, k=kal, t=total, s=sisa: responder.balas_lapor_makanan(
                        m.nama, k, t, _target.target_kalori, s)))
    return out


def _skenario_olahraga(rnd: random.Random) -> list[tuple]:
    out = []
    for nama, met in rnd.sample([("lari", 7.0), ("renang", 8.3), ("sepeda", 6.8),
                                 ("senam aerobik", 6.5), ("badminton", 5.5)], N_OLAHRAGA):
        jam = rnd.choice([0.5, 0.75, 1.0])
        bakar = round(hitung_kalori_olahraga(_profil.berat, met, jam))
        net = round(_target.target_kalori * 0.7) - bakar
        sisa = round(_target.target_kalori - net)
        out.append((f"lapor olahraga: {nama}",
                    lambda n=nama, b=bakar, ne=net, s=sisa: responder.balas_lapor_olahraga(
                        n, b, ne, _target.target_kalori, s)))
    return out


def bangun_skenario() -> list[tuple]:
    rnd = random.Random(SEED)
    sk: list[tuple] = []
    sk += _skenario_makanan(rnd)
    sk += _skenario_olahraga(rnd)

    sk += [
        ("target harian", lambda: responder.balas_target(_target)),
        ("onboarding", lambda: responder.balas_onboarding("Budi", _target, _est)),
        ("progress", lambda: responder.balas_progress(_prog, Goal.CUTTING)),
        ("peringatan olahraga", lambda: responder.balas_peringatan_olahraga(
            "lari", 600, round(_target.bmr) - 200, _target.bmr, _target.target_kalori)),
        ("penolakan guardrail", lambda: responder.balas_penolakan(
            f"Asupan 1200 kkal di bawah BMR {_target.bmr:.0f} kkal",
            _target.bmr, _target.tdee)),
    ]

    mp = susun_mealplan(_makanan, _target, set())
    if mp:
        sk.append(("meal plan", lambda: responder.balas_mealplan(mp)))
    rek = rekomendasikan(_makanan, Goal.CUTTING, set(), jumlah=3)
    if rek:
        sk.append(("rekomendasi", lambda: responder.balas_rekomendasi(rek, Goal.CUTTING)))

    sk += [
        ("tanpa angka: tak ketemu", lambda: responder.balas_tidak_ketemu("mi lethek godhog")),
        ("tanpa angka: motivasi 1", lambda: responder.balas_motivasi("lagi males banget nih")),
        ("tanpa angka: motivasi 2", lambda: responder.balas_motivasi("gagal terus dietku, capek")),
        ("tanpa angka: rujuk anak", lambda: responder.balas_rujuk_dokter("anak_remaja")),
        ("tanpa angka: rujuk lansia", lambda: responder.balas_rujuk_dokter("lansia")),
        ("tanpa angka: rujuk underweight", lambda: responder.balas_rujuk_dokter("underweight")),
        ("tanpa angka: rujuk obesitas", lambda: responder.balas_rujuk_dokter("obesitas")),
    ]
    return sk


def _satu_putaran(sk: list[tuple], diam: bool = False) -> dict:
    lolos, gagal = 0, []
    mengarang = hilang = gaya = 0
    for nama, fn in sk:
        try:
            b = fn()
        except Exception as e:
            if not diam:
                print(f"  {nama:34} ERROR {type(e).__name__}")
            gagal.append((nama, "ERROR", type(e).__name__))
            continue
        if b.terverifikasi:
            lolos += 1
            if not diam:
                print(f"  {nama:34} OK")
            continue
        if b.angka_mengarang:
            sebab, rinci = "MENGARANG", b.angka_mengarang
            mengarang += 1
        elif b.angka_hilang:
            sebab, rinci = "ANGKA HILANG", b.angka_hilang
            hilang += 1
        else:
            sebab, rinci = "GAYA", b.gaya_dilarang
            gaya += 1
        if not diam:
            print(f"  {nama:34} {sebab} {rinci}")
        gagal.append((nama, sebab, rinci))
    return {"lolos": lolos, "n": len(sk), "gagal": gagal,
            "mengarang": mengarang, "hilang": hilang, "gaya": gaya}


def eval_grounding_berulang(ulang: int) -> None:
    """Tingkat grounding diukur beberapa kali.

    Satu putaran tidak bisa dilaporkan sebagai angka tunggal: keluaran model
    berbeda tiap kali dijalankan, bahkan dengan LLM_SEED dan suhu nol, jadi
    satu angka hanya menggambarkan satu kali lemparan.
    """
    sk = bangun_skenario()
    print(f"=== 1. GROUNDING RATE ({len(sk)} skenario x {ulang} putaran, "
          f"seed={SEED}) ===")
    putaran = []
    for i in range(1, ulang + 1):
        h = _satu_putaran(sk, diam=ulang > 1)
        putaran.append(h)
        laju = h["lolos"] / h["n"] * 100
        print(f"  putaran {i}: {h['lolos']}/{h['n']} = {laju:.1f}%"
              f"   (dikarang {h['mengarang']}, hilang {h['hilang']}, "
              f"gaya {h['gaya']})")

    total_lolos = sum(h["lolos"] for h in putaran)
    total_n = sum(h["n"] for h in putaran)
    laju = [h["lolos"] / h["n"] * 100 for h in putaran]
    rata = sum(laju) / len(laju)
    lo, hi = wilson(total_lolos, total_n)
    print(f"\n  Rata-rata   : {rata:.1f}%")
    print(f"  Rentang     : {min(laju):.1f}% - {max(laju):.1f}%")
    print(f"  Gabungan    : {total_lolos}/{total_n} = "
          f"{total_lolos / total_n * 100:.1f}%   95% CI: "
          f"[{lo * 100:.1f}% - {hi * 100:.1f}%]")
    print(f"  Angka dikarang (total): {sum(h['mengarang'] for h in putaran)}"
          f" dari {total_n} balasan")
    print("  Semua balasan yang ditolak diganti template, jadi tidak ada yang "
          "sampai ke pengguna.")

    sering: dict[str, int] = {}
    for h in putaran:
        for nama, sebab, _ in h["gagal"]:
            sering[f"{nama} [{sebab}]"] = sering.get(f"{nama} [{sebab}]", 0) + 1
    if sering:
        print(f"\n  Skenario yang gagal (dari {ulang} putaran):")
        for nama, c in sorted(sering.items(), key=lambda kv: -kv[1]):
            print(f"    {c}x  {nama}")
    print()


def eval_grounding() -> None:
    sk = bangun_skenario()
    print(f"=== 1. GROUNDING RATE ({len(sk)} skenario, seed={SEED}) ===")
    lolos, gagal = 0, []
    mengarang = hilang = gaya = 0
    for nama, fn in sk:
        try:
            b = fn()
        except Exception as e:
            print(f"  {nama:34} ERROR {type(e).__name__}")
            gagal.append((nama, "ERROR", type(e).__name__))
            continue
        if b.terverifikasi:
            lolos += 1
            print(f"  {nama:34} OK")
            continue
        if b.angka_mengarang:
            sebab, rinci = "MENGARANG", b.angka_mengarang
            mengarang += 1
        elif b.angka_hilang:
            sebab, rinci = "ANGKA HILANG", b.angka_hilang
            hilang += 1
        else:
            sebab, rinci = "GAYA", b.gaya_dilarang
            gaya += 1
        print(f"  {nama:34} {sebab} {rinci}")
        gagal.append((nama, sebab, rinci))

    n = len(sk)
    lo, hi = wilson(lolos, n)
    print(f"\n  Grounding rate: {lolos}/{n} = {lolos / n * 100:.1f}%"
          f"   95% CI: [{lo * 100:.1f}% - {hi * 100:.1f}%]")
    print(f"  Balasan ditolak penjaga: {len(gagal)}")
    print(f"    - angka dikarang  : {mengarang}   <- satu-satunya yang berbahaya")
    print(f"    - angka dihilangkan: {hilang}")
    print(f"    - gaya dilarang    : {gaya}")
    print("  Semua balasan yang ditolak diganti template, jadi tidak ada yang "
          "sampai ke pengguna.")
    if gagal:
        print("  Rincian gagal:")
        for nama, sebab, detail in gagal:
            print(f"    - {nama}: {sebab} {detail}")
    print()


def _angka(teks: str) -> float | None:
    m = re.search(r"\d+(?:[.,]\d+)?", teks.replace(".", ""))
    return float(m.group().replace(",", ".")) if m else None


def eval_hybrid_vs_llm() -> None:
    rnd = random.Random(SEED)
    layak = [m for m in _makanan
             if m.sumber == "tkpi" and 30 <= m.kalori <= 600 and len(m.nama.split()) <= 3]
    foods = [(m.nama, round(m.kalori)) for m in rnd.sample(layak, N_TRUTH)]

    print(f"=== 2. HYBRID vs LLM MURNI (deviasi kalori, {N_TRUTH} makanan dari DB) ===")
    print(f"{'Makanan':<24}{'Truth(DB)':>10}{'Hybrid':>9}{'LLM':>8}{'Dev.LLM':>10}")
    print("-" * 61)
    dev, lewat20 = [], 0
    for nama, truth in foods:
        resp = generate("Kamu ahli gizi. Jawab HANYA satu angka.",
                        f"Berapa kalori dalam 100 gram {nama}? "
                        "Jawab satu angka saja (kkal), tanpa penjelasan.",
                        temperature=0.0, max_output_tokens=30)
        llm = _angka(resp)
        if llm is None:
            print(f"{nama[:22]:<24}{truth:>10}{truth:>9}{'?':>8}{'-':>10}")
            continue
        d = abs(llm - truth) / truth * 100
        dev.append(d)
        lewat20 += d > 20
        print(f"{nama[:22]:<24}{truth:>10}{truth:>9}{llm:>8.0f}{d:>9.1f}%")
    rata = sum(dev) / len(dev) if dev else 0
    print("-" * 61)
    print(f"Rata-rata deviasi -> Hybrid: 0.0%  |  LLM murni: {rata:.1f}%")
    print(f"LLM murni meleset > 20%: {lewat20}/{len(dev)} makanan\n")


def _argumen():
    import argparse
    p = argparse.ArgumentParser(description="Evaluasi grounding LLM.")
    p.add_argument("--ulang", type=int, default=5,
                   help="jumlah putaran grounding (default 5)")
    p.add_argument("--lewati-deviasi", action="store_true",
                   help="lewati perbandingan deviasi kalori")
    return p.parse_args()


if __name__ == "__main__":
    arg = _argumen()
    eval_grounding_berulang(max(1, arg.ulang))
    if not arg.lewati_deviasi:
        eval_hybrid_vs_llm()
