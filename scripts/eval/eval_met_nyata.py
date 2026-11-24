"""Evaluasi pencocokan kegiatan ke nilai MET pada ujaran nyata peserta.

Pendamping eval_matcher_nyata.py untuk sisi olahraga. Ujaran peserta yang
berlabel lapor_olahraga dilewatkan ke pipeline penuh — NLU, pelengkapan
intensitas, lalu OlahragaMatcher — meniru urutan di Sesi._proses_olahraga()
supaya hasilnya mewakili perilaku produksi.

Memisahkan dua kegagalan yang sering tertukar:

  tanpa_entitas  NLU tidak mengambil nama kegiatannya. Matcher belum sempat
                 bekerja, jadi ini bukan kesalahannya.
  tidak_ketemu   entitas ada tapi tak ada padanannya di Compendium.

Status "ambigu" muncul saat satu kegiatan punya beberapa tingkat intensitas
dengan selisih MET besar; sistem bertanya dulu, dan itu perilaku benar.

Lembar adjudikasinya berskema sama dengan milik makanan, jadi dinilai memakai
alat yang sama:

    python scripts/ops/ops_adjudikasi_matcher.py --berkas data/nlu/adjudikasi_met.jsonl
"""

from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.shared.statistik import selang
from app.nlu.entity import ekstrak_olahraga
from app.nlu.nlu import analisis
from app.rule_engine.exercise import KATA_INTENSITAS, OlahragaMatcher

ROOT = Path(__file__).resolve().parents[2]
UJARAN = ROOT / "data/nlu/ujaran_nyata.jsonl"
BERKAS = ROOT / "data/nlu/adjudikasi_met.jsonl"

INTENT_OLAHRAGA = ("lapor_olahraga",)
PILIHAN = ("ya", "tidak")


def muat(jalur: Path) -> list[dict]:
    if not jalur.exists():
        return []
    return [json.loads(l) for l in
            jalur.read_text(encoding="utf-8").splitlines() if l.strip()]


def kunci(b: dict) -> tuple[str, str]:
    return b["teks"], b["entitas"]


def ringkas_jalur(jalur: Path) -> str:
    try:
        return str(jalur.relative_to(ROOT))
    except ValueError:
        return str(jalur)


def lengkapi_intensitas(nama: str, teks: str) -> str:
    lengkap = ekstrak_olahraga(teks) or ""
    if not lengkap.startswith(nama + " "):
        return nama
    tambahan = lengkap[len(nama):].split()
    return lengkap if any(k in KATA_INTENSITAS for k in tambahan) else nama


def kumpulkan(ujaran: list[str], m: OlahragaMatcher) -> list[dict]:
    keluar = []
    for t in ujaran:
        ent = analisis(t).entities.olahraga
        if not ent or not any(c.isalpha() for c in ent):
            keluar.append({"teks": t, "entitas": ent or "",
                           "status": "tanpa_entitas", "hasil": "",
                           "skor": None, "benar": ""})
            continue

        nama = lengkapi_intensitas(ent, t)
        opsi = m.varian(nama)
        if opsi:
            keluar.append({"teks": t, "entitas": nama, "status": "ambigu",
                           "hasil": " | ".join(opsi), "skor": None,
                           "benar": ""})
            continue

        o = m.cari(nama)
        if o is None:
            keluar.append({"teks": t, "entitas": nama,
                           "status": "tidak_ketemu", "hasil": "",
                           "skor": None, "benar": ""})
            continue

        tanda = "" if m.olahraga_betulan(o) else "  [bukan olahraga]"
        keluar.append({"teks": t, "entitas": nama, "status": "ketemu",
                       "hasil": f"{o.deskripsi} - MET {o.met}{tanda}",
                       "skor": None, "benar": ""})
    return keluar


def lapor_cakupan(baris: list[dict]) -> None:
    n = len(baris)
    st = collections.Counter(b["status"] for b in baris)
    terekstrak = n - st["tanpa_entitas"]

    print(f"=== CAKUPAN PADA {n} UJARAN NYATA ===")
    print(f"{'Tahap':<34}{'Jumlah':>9}{'Porsi':>9}")
    print("-" * 74)
    print(f"{'entitas kegiatan terekstrak':<34}{terekstrak:>9}"
          f"{terekstrak / n * 100:>8.0f}%")
    for s in ("ketemu", "ambigu", "tidak_ketemu"):
        print(f"{'  ' + s:<34}{st[s]:>9}{st[s] / n * 100:>8.0f}%")
    print(f"{'entitas TIDAK terekstrak':<34}{st['tanpa_entitas']:>9}"
          f"{st['tanpa_entitas'] / n * 100:>8.0f}%")

    bukan = sum(1 for b in baris if "[bukan olahraga]" in b["hasil"])
    if bukan:
        print(f"\n{bukan} kecocokan jatuh ke kegiatan non-olahraga "
              f"(mis. tidur, menyapu).")
        print("Itu belum tentu salah: Compendium memang memuat kegiatan harian.")
    print("\nStatus bukan ketepatan. Isi lembar adjudikasi untuk mengukurnya.\n")


def lapor_ketepatan(baris: list[dict], jalur: Path) -> None:
    dinilai = [b for b in baris if b["benar"] in PILIHAN]
    if not dinilai:
        print("=== KETEPATAN ===")
        print(f"Belum ada yang dinilai. Nilai dengan:")
        print(f"  python scripts/ops/ops_adjudikasi_matcher.py "
              f"--berkas {ringkas_jalur(jalur)}\n")
        return

    benar = sum(1 for b in dinilai if b["benar"] == "ya")
    n = len(dinilai)
    print("=== KETEPATAN SETELAH ADJUDIKASI MANUSIA ===")
    print(f"Dinilai {n} dari {len(baris)} ujaran.\n")
    print(f"{'Kelompok':<22}{'Benar':>9}{'Dinilai':>9}{'Ketepatan':>12}")
    print("-" * 74)
    for s in ("ketemu", "ambigu", "tidak_ketemu", "tanpa_entitas"):
        kel = [b for b in dinilai if b["status"] == s]
        if not kel:
            continue
        ok = sum(1 for b in kel if b["benar"] == "ya")
        print(f"{s:<22}{ok:>9}{len(kel):>9}{ok / len(kel) * 100:>11.1f}%")
    print("-" * 74)
    print(f"{'TOTAL':<22}{benar:>9}{n:>9}{benar / n * 100:>11.1f}%")
    print(f"\n{selang(benar, n)}")
    if n < 60:
        print("Selang selebar ini wajar untuk sampel kecil. Laporkan sebagai")
        print("cakupan pada data nyata yang tersedia, bukan ketepatan umum.")
    print()


def main() -> None:
    p = argparse.ArgumentParser(
        description="Evaluasi pencocokan MET pada ujaran nyata peserta.")
    p.add_argument("--ujaran", default=str(UJARAN))
    p.add_argument("--berkas", default=str(BERKAS))
    a = p.parse_args()

    sumber = muat(Path(a.ujaran))
    if not sumber:
        raise SystemExit(f"File tak ada atau kosong: {a.ujaran}")

    ujaran = [r["text"] for r in sumber if r.get("intent") in INTENT_OLAHRAGA]
    if not ujaran:
        raise SystemExit(
            "Tak ada ujaran berlabel lapor_olahraga. Label dulu lewat "
            "scripts/ops/ops_label_utterances.py.")

    baru = kumpulkan(ujaran, OlahragaMatcher())

    jalur = Path(a.berkas)
    lama = {kunci(b): b.get("benar", "") for b in muat(jalur)}
    terbawa = 0
    for b in baru:
        jawab = lama.get(kunci(b), "")
        if jawab in PILIHAN:
            b["benar"] = jawab
            terbawa += 1

    jalur.parent.mkdir(parents=True, exist_ok=True)
    jalur.write_text(
        "\n".join(json.dumps(b, ensure_ascii=False) for b in baru) + "\n",
        encoding="utf-8")

    lapor_cakupan(baru)
    lapor_ketepatan(baru, jalur)
    print(f"Lembar adjudikasi: {ringkas_jalur(jalur)}")
    print(f"  sudah dinilai: {terbawa}   perlu diisi: {len(baru) - terbawa}")


if __name__ == "__main__":
    main()
