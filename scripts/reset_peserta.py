"""Daftar & reset data peserta uji — dipakai antar sesi evaluasi.

Tanpa ini, peserta kedua membuka aplikasi dan melihat catatan peserta pertama.

Akun Supabase Auth TIDAK dihapus, jadi peserta tetap bisa masuk dengan email
dan sandi yang sama. Yang dibersihkan hanya data aplikasinya.

Contoh:
    python scripts\\reset_peserta.py --daftar
    python scripts\\reset_peserta.py --email peserta1@mail.com
    python scripts\\reset_peserta.py --email peserta1@mail.com --hapus
    python scripts\\reset_peserta.py --email peserta1@mail.com --profil --hapus

Tanpa --hapus skrip hanya menampilkan apa yang AKAN dihapus (pratinjau).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.supabase_client import coba_ulang, get_supabase, terkonfigurasi

TABEL_DATA = ("catatan_makan", "catatan_olahraga", "riwayat_harian",
              "percakapan", "masukan")

KOLOM_PROFIL = ("nama", "gender", "umur", "tinggi", "berat", "target_berat",
                "aktivitas", "goal", "alergi", "bmr", "tdee", "target_kalori",
                "protein_g", "lemak_g", "karbo_g", "layak", "kategori_rujukan",
                "bmi")


def _sb():
    if not terkonfigurasi():
        raise SystemExit(
            "SUPABASE_URL / SUPABASE_SERVICE_KEY belum diisi di .env.\n"
            "Lihat panduan di supabase/README.md"
        )
    return get_supabase()


def _jalankan(kueri):
    return coba_ulang(kueri.execute)


def daftar_peserta() -> None:
    baris = _jalankan(_sb().table("pengguna")
                      .select("id, email, nama, dibuat_pada")
                      .order("dibuat_pada")).data
    if not baris:
        print("Belum ada pengguna.")
        return
    print(f"{len(baris)} pengguna terdaftar:\n")
    for b in baris:
        nama = b.get("nama") or "(belum onboarding)"
        print(f"  {b.get('email') or '(tanpa email)':40} {nama}")


def _cari(sb, email: str) -> dict | None:
    baris = _jalankan(sb.table("pengguna").select("id, email, nama")
                      .eq("email", email).limit(1)).data
    return baris[0] if baris else None


def _hitung(sb, tabel: str, pengguna_id: str) -> int | None:
    try:
        return _jalankan(sb.table(tabel).select("pengguna_id", count="exact")
                         .eq("pengguna_id", pengguna_id).limit(1)).count
    except Exception as e:
        print(f"    {tabel}: tak terbaca ({type(e).__name__}) "
              f"- tabel mungkin belum dibuat")
        return None


def reset(email: str, hapus: bool, ikut_profil: bool) -> bool:
    sb = _sb()
    row = _cari(sb, email)
    if not row:
        print(f"[tidak ada] {email} belum terdaftar.")
        return False

    print(f"[{email}] {row.get('nama') or '(belum onboarding)'}")
    total = 0
    for tabel in TABEL_DATA:
        n = _hitung(sb, tabel, row["id"])
        if n is None:
            continue
        total += n
        print(f"    {tabel:20} {n} baris")

    if not hapus:
        print(f"    -> pratinjau saja; {total} baris AKAN dihapus. "
              f"Tambahkan --hapus untuk benar-benar menghapus.")
        return True

    for tabel in TABEL_DATA:
        try:
            _jalankan(sb.table(tabel).delete().eq("pengguna_id", row["id"]))
        except Exception as e:
            print(f"    gagal membersihkan {tabel}: {type(e).__name__}: {e}")

    if ikut_profil:
        _jalankan(sb.table("pengguna")
                  .update({k: None for k in KOLOM_PROFIL})
                  .eq("id", row["id"]))
        print(f"    -> {total} baris dihapus, profil dikosongkan "
              f"(peserta akan melewati onboarding lagi).")
    else:
        print(f"    -> {total} baris dihapus, profil dipertahankan.")
    return True


def main() -> None:
    p = argparse.ArgumentParser(
        description="Daftar & reset data peserta uji NutriGoal.")
    p.add_argument("--daftar", action="store_true",
                   help="tampilkan semua pengguna terdaftar lalu keluar")
    p.add_argument("--email", action="append", default=[],
                   help="email peserta yang direset (boleh diulang)")
    p.add_argument("--hapus", action="store_true",
                   help="benar-benar hapus; tanpa ini hanya pratinjau")
    p.add_argument("--profil", action="store_true",
                   help="kosongkan juga profilnya supaya onboarding berulang")
    a = p.parse_args()

    if a.daftar:
        daftar_peserta()
        return

    if not a.email:
        p.error("butuh --daftar atau minimal satu --email")

    if a.hapus:
        print("MENGHAPUS DATA. Akun Supabase Auth tidak dihapus.\n")
    else:
        print("PRATINJAU. Belum ada yang dihapus.\n")

    berhasil = sum(reset(e, a.hapus, a.profil) for e in a.email)
    print(f"\n{berhasil}/{len(a.email)} peserta diproses.")


if __name__ == "__main__":
    main()
