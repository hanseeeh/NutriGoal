"""Cadangkan seluruh data penelitian ke berkas lokal bertanggal.

Jalankan SETIAP SELESAI SESI UJI. Tanpa ini, satu kesalahan di dashboard
Supabase atau satu jalan keliru pada scripts/reset_peserta.py menghapus data
penelitian tanpa jejak, dan tidak ada cara memulihkannya.

Keluaran ke storage/cadangan/<tanggal-jam>/ — folder storage/ sudah
di-gitignore, jadi data kesehatan peserta tidak akan ikut masuk repo.

Email DIBUANG secara bawaan supaya berkas cadangan tidak memuat identitas
langsung; peserta tetap bisa dirunut lewat kolom pengguna_id. Pakai
--dengan-email kalau kamu memang perlu memulihkan akunnya.

Jalankan: python scripts\\cadangkan_data.py
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.supabase_client import coba_ulang, get_supabase, terkonfigurasi

ROOT = Path(__file__).resolve().parents[1]
TUJUAN = ROOT / "storage" / "cadangan"

TABEL = ("pengguna", "catatan_makan", "catatan_olahraga",
         "riwayat_harian", "percakapan", "masukan")

KOLOM_IDENTITAS = ("email", "auth_id")

HALAMAN = 1000


def _ambil_semua(sb, tabel: str) -> list[dict]:
    """Supabase membatasi jumlah baris per permintaan, jadi diambil bertahap."""
    hasil: list[dict] = []
    mulai = 0
    while True:
        baris = coba_ulang(
            sb.table(tabel).select("*").range(mulai, mulai + HALAMAN - 1).execute
        ).data
        hasil.extend(baris)
        if len(baris) < HALAMAN:
            return hasil
        mulai += HALAMAN


def _tanpa_identitas(baris: list[dict]) -> list[dict]:
    return [{k: v for k, v in r.items() if k not in KOLOM_IDENTITAS} for r in baris]


def _tulis_csv(jalur: Path, baris: list[dict]) -> None:
    if not baris:
        jalur.write_text("", encoding="utf-8")
        return
    kolom = list(baris[0].keys())
    with open(jalur, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=kolom)
        w.writeheader()
        for r in baris:
            w.writerow({k: r.get(k) for k in kolom})


def main() -> None:
    p = argparse.ArgumentParser(description="Cadangkan data penelitian NutriGoal.")
    p.add_argument("--dengan-email", action="store_true",
                   help="sertakan email & auth_id (bawaan: dibuang)")
    a = p.parse_args()

    if not terkonfigurasi():
        raise SystemExit(
            "SUPABASE_URL / SUPABASE_SERVICE_KEY belum diisi di .env.\n"
            "Lihat panduan di supabase/README.md"
        )

    cap = datetime.now().strftime("%Y-%m-%d_%H%M")
    folder = TUJUAN / cap
    folder.mkdir(parents=True, exist_ok=True)

    sb = get_supabase()
    ringkas: dict[str, int] = {}
    print(f"Mencadangkan ke {folder}\n")

    for tabel in TABEL:
        try:
            baris = _ambil_semua(sb, tabel)
        except Exception as e:
            print(f"  {tabel:20} GAGAL ({type(e).__name__}) - dilewati")
            continue
        if not a.dengan_email:
            baris = _tanpa_identitas(baris)
        _tulis_csv(folder / f"{tabel}.csv", baris)
        (folder / f"{tabel}.json").write_text(
            json.dumps(baris, ensure_ascii=False, indent=1), encoding="utf-8")
        ringkas[tabel] = len(baris)
        print(f"  {tabel:20} {len(baris):>6} baris")

    (folder / "ringkasan.json").write_text(
        json.dumps({"waktu": datetime.now().isoformat(timespec="seconds"),
                    "email_disertakan": a.dengan_email,
                    "jumlah_baris": ringkas}, ensure_ascii=False, indent=1),
        encoding="utf-8")

    print(f"\nSelesai. {sum(ringkas.values())} baris dari {len(ringkas)} tabel.")
    if not a.dengan_email:
        print("Email & auth_id dibuang. Pakai --dengan-email bila perlu.")


if __name__ == "__main__":
    main()
