"""Pelabelan intent untuk ujaran nyata peserta, satu ujaran satu tekan tombol.

Sengaja tidak menampilkan tebakan regex maupun IndoBERT. Anotator yang melihat
jawaban sistem cenderung mengikutinya, sehingga akurasi hasil evaluasi ikut
terangkat secara palsu. Label harus murni penilaian manusia.

Kemajuan disimpan tiap jawaban, jadi aman ditutup lalu dilanjutkan. Label yang
sudah terlanjur salah dapat ditinjau ulang lewat --perbaiki.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

ROOT = Path(__file__).resolve().parents[2]
BERKAS = ROOT / "data/nlu/ujaran_nyata.jsonl"

INTENT = ("lapor_makanan", "lapor_olahraga", "tanya_kalori", "minta_mealplan",
          "cek_progress", "set_profile", "set_goal", "butuh_motivasi",
          "fallback")

DIJAWAB_DIALOG = ("1 jam", "30 menit", "90 menit", "ya", "iya", "batal",
                  "\yaaaaa 30 menit lah", "durasi 30 menit, jam 9 malam",
                  "selama 1 jam")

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
        raise SystemExit(f"File tak ada: {jalur}")
    return [json.loads(l) for l in
            jalur.read_text(encoding="utf-8").splitlines() if l.strip()]


def simpan(jalur: Path, baris: list[dict]) -> None:
    jalur.write_text(
        "\n".join(json.dumps(b, ensure_ascii=False) for b in baris) + "\n",
        encoding="utf-8")


def menu() -> str:
    lebar = max(len(i) for i in INTENT) + 7
    kiri = (len(INTENT) + 1) // 2
    garis = []
    for n in range(kiri):
        a = f"[{n + 1}] {INTENT[n]}".ljust(lebar)
        b = (f"[{n + kiri + 1}] {INTENT[n + kiri]}"
             if n + kiri < len(INTENT) else "")
        garis.append("  " + a + b)
    return "\n".join(garis)


def buang_dialog(baris: list[dict]) -> tuple[list[dict], int]:
    sisa = [b for b in baris
            if " ".join(b["text"].split()).lower() not in DIJAWAB_DIALOG]
    return sisa, len(baris) - len(sisa)


def pilih(baris: list[dict], a: argparse.Namespace) -> list[int]:
    if a.label and a.label not in INTENT:
        raise SystemExit(f"Label tak dikenal: {a.label}\n"
                         f"Pilih dari: {', '.join(INTENT)}")

    perbaiki = a.perbaiki or a.label or a.cari
    urut = []
    for i, b in enumerate(baris):
        ada = bool(b.get("intent"))
        if perbaiki and not ada:
            continue
        if not perbaiki and ada:
            continue
        if a.label and b.get("intent") != a.label:
            continue
        if a.cari and a.cari.lower() not in b["text"].lower():
            continue
        urut.append(i)
    return urut


def main() -> None:
    p = argparse.ArgumentParser(description="Label intent ujaran peserta.")
    p.add_argument("--berkas", default=str(BERKAS))
    p.add_argument("--simpan-dialog", action="store_true",
                   help="jangan buang ujaran yang ditangani jalur dialog")
    p.add_argument("--perbaiki", action="store_true",
                   help="tinjau ulang ujaran yang sudah berlabel")
    p.add_argument("--label", help="tinjau ulang hanya yang berlabel ini")
    p.add_argument("--cari", help="tinjau ulang hanya yang memuat kata ini")
    a = p.parse_args()

    jalur = Path(a.berkas)
    baris = muat(jalur)

    if not a.simpan_dialog:
        baris, dibuang = buang_dialog(baris)
        if dibuang:
            simpan(jalur, baris)
            print(f"{dibuang} ujaran dibuang: ditangani jalur dialog, "
                  f"tak pernah sampai ke pengklasifikasi intent.\n")

    mode_perbaiki = bool(a.perbaiki or a.label or a.cari)
    urut = pilih(baris, a)
    berlabel = sum(1 for b in baris if b.get("intent"))

    if not urut:
        if mode_perbaiki:
            print("Tidak ada ujaran berlabel yang cocok dengan saringan itu.")
        else:
            print(f"Semua {len(baris)} ujaran sudah berlabel.")
            print(f"\nLanjut: python scripts/eval/eval_nlu.py --uji {a.berkas}")
        return

    if mode_perbaiki:
        print(f"Mode perbaikan: {len(urut)} ujaran ditinjau ulang.")
        print("Tekan angka untuk mengganti, [Enter] biarkan, "
              "[s] lewati, [q] simpan & keluar.\n")
    else:
        print(f"{len(baris)} ujaran, {berlabel} sudah berlabel, "
              f"{len(urut)} perlu diisi.")
        print("Tekan angka untuk melabeli, [s] lewati, "
              "[u] ulangi sebelumnya, [q] simpan & keluar.\n")
    print(menu())
    print()

    riwayat: list[int] = []
    n = 0
    while n < len(urut):
        i = urut[n]
        kini = baris[i].get("intent", "")
        tanda = f"  [{kini}]" if mode_perbaiki and kini else ""
        print(f"  {n + 1}/{len(urut)}  {baris[i]['text']}{tanda}")
        print("  > ", end="", flush=True)
        t = _tombol().lower()
        print(t if t != "\r" else "")

        if t == "q":
            break
        if t == "\r" and mode_perbaiki:
            riwayat.append(n)
            n += 1
            print()
            continue
        if t == "u" and riwayat:
            n = riwayat.pop()
            if not mode_perbaiki:
                baris[urut[n]]["intent"] = ""
                simpan(jalur, baris)
            print()
            continue
        if t == "s":
            riwayat.append(n)
            n += 1
            print()
            continue
        if t.isdigit() and 1 <= int(t) <= len(INTENT):
            baris[i]["intent"] = INTENT[int(t) - 1]
            simpan(jalur, baris)
            riwayat.append(n)
            n += 1
            print()
            continue
        print("  tombol tak dikenal\n")

    simpan(jalur, baris)
    sisa = sum(1 for b in baris if not b.get("intent"))
    print(f"\nTersimpan. {len(baris) - sisa}/{len(baris)} berlabel, "
          f"{sisa} tersisa.")
    if sisa:
        print("Jalankan lagi untuk melanjutkan.")
    else:
        print(f"\nLanjut: python scripts/eval/eval_nlu.py --uji {a.berkas}")


if __name__ == "__main__":
    main()
