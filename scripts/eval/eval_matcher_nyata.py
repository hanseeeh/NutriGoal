"""Evaluasi pencocokan makanan pada ujaran nyata peserta.

eval_matcher.py menguji 18 kueri yang disusun peneliti: nama baku, satu sampai
dua kata, tanpa konteks kalimat. Skrip ini memakai ujaran peserta sungguhan dan
melewatkannya ke pipeline penuh (NLU lalu matcher), sehingga kegagalan ekstraksi
entitas dan kegagalan pencocokan terpisah dan terukur sendiri-sendiri.

Keluarannya dua lapis:

  Cakupan       dihitung otomatis; menunjukkan berapa ujaran yang entitasnya
                terekstrak dan berapa yang mendapat kandidat makanan.
  Ketepatan     butuh penilaian manusia. Status "ambigu" dan "tidak ketemu"
                tidak otomatis salah: bertanya "yang mana?" atau menolak
                makanan yang memang tak ada di basis data adalah perilaku
                benar. Lembar adjudikasi diisi lalu skrip ini dijalankan lagi.

Menjalankan ulang aman: penilaian yang sudah diisi dipertahankan.
"""

from __future__ import annotations

import argparse
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.shared.statistik import selang
from app.core.models import StatusMatch
from app.food_matcher.matcher import FoodMatcher
from app.nlu.nlu import analisis

ROOT = Path(__file__).resolve().parents[2]
UJARAN = ROOT / "data/nlu/ujaran_nyata.jsonl"
BERKAS = ROOT / "data/nlu/adjudikasi_matcher.jsonl"

INTENT_MAKANAN = ("lapor_makanan", "tanya_kalori")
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


def kumpulkan(ujaran: list[str], m: FoodMatcher) -> list[dict]:
    keluar = []
    for t in ujaran:
        ent = analisis(t).entities.makanan
        if not ent:
            keluar.append({"teks": t, "entitas": "", "status": "tanpa_entitas",
                           "hasil": "", "skor": None, "benar": ""})
            continue
        h = m.cari(ent)
        if h.status == StatusMatch.KETEMU:
            hasil = h.makanan.nama if h.makanan else ""
        elif h.status == StatusMatch.AMBIGU:
            hasil = " | ".join(h.opsi or [])
        else:
            hasil = ""
        keluar.append({"teks": t, "entitas": ent, "status": h.status.value,
                       "hasil": hasil,
                       "skor": round(h.skor, 3) if h.skor is not None else None,
                       "benar": ""})
    return keluar


def lapor_cakupan(baris: list[dict]) -> None:
    n = len(baris)
    st = collections.Counter(b["status"] for b in baris)
    terekstrak = n - st["tanpa_entitas"]

    print(f"=== CAKUPAN PADA {n} UJARAN NYATA ===")
    print(f"{'Tahap':<34}{'Jumlah':>9}{'Porsi':>9}")
    print("-" * 74)
    print(f"{'entitas makanan terekstrak':<34}{terekstrak:>9}"
          f"{terekstrak / n * 100:>8.0f}%")
    for s in ("ketemu", "ambigu", "tidak_ketemu"):
        print(f"{'  ' + s:<34}{st[s]:>9}{st[s] / n * 100:>8.0f}%")
    print(f"{'entitas TIDAK terekstrak':<34}{st['tanpa_entitas']:>9}"
          f"{st['tanpa_entitas'] / n * 100:>8.0f}%")
    print("\nStatus bukan ketepatan. \"ambigu\" berarti sistem bertanya \"yang")
    print("mana?\" dan \"tidak ketemu\" bisa saja benar kalau makanannya memang")
    print("tak ada di basis data. Isi lembar adjudikasi untuk mengukurnya.\n")


def lapor_ketepatan(baris: list[dict], jalur: Path) -> None:
    dinilai = [b for b in baris if b["benar"] in PILIHAN]
    if not dinilai:
        print("=== KETEPATAN ===")
        print(f"Belum ada yang dinilai. Isi kolom \"benar\" dengan "
              f"{' atau '.join(PILIHAN)} di")
        print(f"{ringkas_jalur(jalur)}, lalu jalankan skrip ini lagi.\n")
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
    print(f"\n{selang(benar, n)}\n")


def main() -> None:
    p = argparse.ArgumentParser(
        description="Evaluasi pencocokan makanan pada ujaran nyata peserta.")
    p.add_argument("--ujaran", default=str(UJARAN))
    p.add_argument("--berkas", default=str(BERKAS),
                   help="lembar adjudikasi")
    a = p.parse_args()

    sumber = muat(Path(a.ujaran))
    if not sumber:
        raise SystemExit(f"File tak ada atau kosong: {a.ujaran}")

    ujaran = [r["text"] for r in sumber
              if r.get("intent") in INTENT_MAKANAN]
    if not ujaran:
        raise SystemExit(
            f"Tak ada ujaran berlabel {' atau '.join(INTENT_MAKANAN)}. "
            "Label dulu lewat scripts/ops/ops_label_utterances.py.")

    baru = kumpulkan(ujaran, FoodMatcher())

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
