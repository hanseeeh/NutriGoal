"""Penilaian manusia atas hasil pencocokan makanan, satu ujaran satu tombol.

Berbeda dengan pelabelan intent yang sengaja buta, di sini keluaran sistem
justru harus ditampilkan: yang dinilai adalah apakah keputusannya tepat.

Pertanyaannya selalu sama: untuk ujaran ini, apakah perilaku sistem benar?

  ketemu         makanan yang dipilih memang yang dimaksud?
  ambigu         pilihan yang ditawarkan memuat yang dimaksud?
  tidak ketemu   penolakan itu wajar karena memang tak ada di basis data?
  tanpa entitas  hampir selalu salah; makanannya ada tapi tak terekstrak

Kemajuan disimpan tiap jawaban, jadi aman ditutup lalu dilanjutkan.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

ROOT = Path(__file__).resolve().parents[2]
BERKAS = ROOT / "data/nlu/adjudikasi_matcher.jsonl"

STATUS = ("ketemu", "ambigu", "tidak_ketemu", "tanpa_entitas")
LEBAR = 72

try:
    import msvcrt

    def _tombol() -> str:
        t = msvcrt.getwch()
        return "\r" if t in "\r\n" else t
except ImportError:
    def _tombol() -> str:
        t = input()
        return t[0] if t else "\r"


def muat(jalur: Path) -> list[dict]:
    if not jalur.exists():
        raise SystemExit(
            f"File tak ada: {jalur}\n"
            "Jalankan scripts/eval/eval_matcher_nyata.py dulu.")
    return [json.loads(l) for l in
            jalur.read_text(encoding="utf-8").splitlines() if l.strip()]


def simpan(jalur: Path, baris: list[dict]) -> None:
    jalur.write_text(
        "\n".join(json.dumps(b, ensure_ascii=False) for b in baris) + "\n",
        encoding="utf-8")


def potong(teks: str, lebar: int = LEBAR) -> str:
    teks = " ".join(str(teks).split())
    return teks if len(teks) <= lebar else teks[: lebar - 1] + "…"


def tampilkan(b: dict, nomor: int, total: int) -> None:
    print(f"  {nomor}/{total}  [{b['status']}]")
    print(f"    ujaran  : {potong(b['teks'])}")
    if b["entitas"]:
        skor = f"   skor {b['skor']}" if b.get("skor") is not None else ""
        print(f"    entitas : {potong(b['entitas'], 40)}{skor}")
    if b["status"] == "ketemu":
        print(f"    cocok ke: {potong(b['hasil'])}")
    elif b["status"] == "ambigu":
        for o in b["hasil"].split(" | ")[:5]:
            print(f"      - {potong(o, 60)}")
    elif b["status"] == "tidak_ketemu":
        print("    ditolak")
    else:
        print("    entitas tidak terekstrak")


def pilih(baris: list[dict], a: argparse.Namespace) -> list[int]:
    if a.status and a.status not in STATUS:
        raise SystemExit(f"Status tak dikenal: {a.status}\n"
                         f"Pilih dari: {', '.join(STATUS)}")
    urut = []
    for i, b in enumerate(baris):
        ada = b.get("benar") in ("ya", "tidak")
        if a.perbaiki and not ada:
            continue
        if not a.perbaiki and ada:
            continue
        if a.status and b["status"] != a.status:
            continue
        urut.append(i)
    return urut


def main() -> None:
    p = argparse.ArgumentParser(
        description="Nilai hasil pencocokan makanan pada ujaran nyata.")
    p.add_argument("--berkas", default=str(BERKAS))
    p.add_argument("--status", help=f"hanya satu kelompok: {', '.join(STATUS)}")
    p.add_argument("--perbaiki", action="store_true",
                   help="tinjau ulang yang sudah dinilai")
    a = p.parse_args()

    jalur = Path(a.berkas)
    baris = muat(jalur)
    urut = pilih(baris, a)

    if not urut:
        sisa = sum(1 for b in baris if b.get("benar") not in ("ya", "tidak"))
        if a.perbaiki or a.status:
            print("Tidak ada baris yang cocok dengan saringan itu.")
        else:
            print(f"Semua {len(baris)} ujaran sudah dinilai.")
            print("\nLanjut: python scripts/eval/eval_matcher_nyata.py")
        if sisa and not a.perbaiki:
            print(f"({sisa} masih kosong)")
        return

    print(f"{len(urut)} ujaran perlu dinilai.")
    print("Pertanyaannya: perilaku sistem untuk ujaran ini sudah tepat?")
    print("  [y] ya, tepat     [t] tidak tepat")
    print("  [s] lewati        [u] ulangi sebelumnya     [q] simpan & keluar\n")

    riwayat: list[int] = []
    n = 0
    while n < len(urut):
        i = urut[n]
        tampilkan(baris[i], n + 1, len(urut))
        kini = baris[i].get("benar")
        tanda = f" (sekarang: {kini})" if a.perbaiki and kini else ""
        print(f"    >{tanda} ", end="", flush=True)
        t = _tombol().lower()
        print(t if t != "\r" else "")

        if t == "q":
            break
        if t == "\r" and a.perbaiki:
            riwayat.append(n); n += 1; print(); continue
        if t == "u" and riwayat:
            n = riwayat.pop()
            if not a.perbaiki:
                baris[urut[n]]["benar"] = ""
                simpan(jalur, baris)
            print()
            continue
        if t == "s":
            riwayat.append(n); n += 1; print(); continue
        if t in ("y", "t"):
            baris[i]["benar"] = "ya" if t == "y" else "tidak"
            simpan(jalur, baris)
            riwayat.append(n); n += 1; print(); continue
        print("    tombol tak dikenal\n")

    simpan(jalur, baris)
    dinilai = sum(1 for b in baris if b.get("benar") in ("ya", "tidak"))
    print(f"\nTersimpan. {dinilai}/{len(baris)} dinilai.")
    if dinilai < len(baris):
        print("Jalankan lagi untuk melanjutkan.")
    else:
        print("\nLanjut: python scripts/eval/eval_matcher_nyata.py")


if __name__ == "__main__":
    main()
