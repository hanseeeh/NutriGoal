"""Klien Supabase bersama (singleton).

Seluruh akses basis data berjalan dari backend memakai SERVICE ROLE KEY yang
melewati RLS. Kunci ini rahasia dan tidak boleh sampai ke frontend.
"""

from __future__ import annotations

import os
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()

TABEL = ("pengguna", "catatan_makan", "catatan_olahraga",
         "riwayat_harian", "percakapan")


class SupabaseError(RuntimeError):
    """Konfigurasi Supabase hilang atau panggilan gagal."""


def terkonfigurasi() -> bool:
    """True bila URL & service key tersedia di environment."""
    return bool(os.getenv("SUPABASE_URL") and os.getenv("SUPABASE_SERVICE_KEY"))


def _buat_klien():
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_SERVICE_KEY")
    if not (url and key):
        raise SupabaseError(
            "SUPABASE_URL / SUPABASE_SERVICE_KEY belum diisi di .env "
            "(lihat supabase/README.md)."
        )
    from supabase import create_client
    return create_client(url, key)


@lru_cache(maxsize=1)
def get_supabase():
    """Klien untuk akses TABEL. Dipakai ulang, selalu konteks service role.

    JANGAN memakai klien ini untuk sign_in/sign_up: metode auth menyimpan sesi
    pengguna pada klien, sehingga query tabel berikutnya berjalan sebagai
    pengguna itu (RLS aktif) dan bisa bocor antar-permintaan.
    """
    return _buat_klien()


def buat_klien_auth():
    """Klien SEKALI PAKAI khusus operasi auth.

    Dibuat baru tiap panggilan supaya sesi satu pengguna tidak pernah menempel
    di klien bersama — penting di server yang melayani banyak pengguna.
    """
    return _buat_klien()
