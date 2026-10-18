"""Uji koneksi Supabase & keberadaan tabel NutriGoal.

Jalankan setelah mengisi SUPABASE_URL dan SUPABASE_SERVICE_KEY di .env
serta menjalankan supabase/schema.sql di SQL Editor.

Jalankan: python scripts\\cek_supabase.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.supabase_client import TABEL, get_supabase, terkonfigurasi


def main() -> None:
    if not terkonfigurasi():
        raise SystemExit(
            "SUPABASE_URL / SUPABASE_SERVICE_KEY belum diisi di .env.\n"
            "Lihat panduan di supabase/README.md"
        )

    try:
        sb = get_supabase()
    except Exception as e:
        raise SystemExit(f"Gagal membuat klien Supabase: {type(e).__name__}: {e}")

    print("Koneksi Supabase OK. Memeriksa tabel:\n")
    gagal = []
    for t in TABEL:
        try:
            hasil = sb.table(t).select("*", count="exact").limit(1).execute()
            print(f"  {t:20} OK   ({hasil.count} baris)")
        except Exception as e:
            print(f"  {t:20} GAGAL  {type(e).__name__}: {str(e)[:60]}")
            gagal.append(t)

    if gagal:
        print(f"\n{len(gagal)} tabel bermasalah. "
              "Pastikan supabase/schema.sql sudah dijalankan di SQL Editor.")
        raise SystemExit(1)
    print("\nSemua tabel siap.")


if __name__ == "__main__":
    main()
