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


@lru_cache(maxsize=1)
def get_supabase():
    """Klien Supabase; dibuat sekali lalu dipakai ulang."""
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_SERVICE_KEY")
    if not (url and key):
        raise SupabaseError(
            "SUPABASE_URL / SUPABASE_SERVICE_KEY belum diisi di .env "
            "(lihat supabase/README.md)."
        )
    from supabase import create_client
    return create_client(url, key)
