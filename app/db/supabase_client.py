"""Klien Supabase bersama. Memakai service role key: rahasia, backend saja."""

from __future__ import annotations

import os
import time
from functools import lru_cache
from typing import Callable, TypeVar

import httpx
from dotenv import load_dotenv

load_dotenv()

TABEL = ("pengguna", "catatan_makan", "catatan_olahraga",
         "riwayat_harian", "percakapan")

PERCOBAAN = 3
JEDA_DETIK = 0.3

T = TypeVar("T")


class SupabaseError(RuntimeError):
    """Konfigurasi Supabase hilang atau panggilan gagal."""


def coba_ulang(aksi: Callable[[], T]) -> T:
    """Ulangi panggilan yang gagal di lapisan transport; galat HTTP tidak diulang."""
    for percobaan in range(1, PERCOBAAN + 1):
        try:
            return aksi()
        except httpx.TransportError:
            if percobaan == PERCOBAAN:
                raise
            time.sleep(JEDA_DETIK * percobaan)
    raise SupabaseError("Panggilan Supabase gagal tanpa hasil.")


def terkonfigurasi() -> bool:
    """True bila URL & service key tersedia di environment."""
    return bool(os.getenv("SUPABASE_URL") and os.getenv("SUPABASE_SERVICE_KEY"))


def _buat_klien():
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_SERVICE_KEY")
    if not (url and key):
        raise SupabaseError(
            "SUPABASE_URL / SUPABASE_SERVICE_KEY belum diisi di .env "
            "(lihat bagian Supabase di README.md)."
        )
    from supabase import create_client
    return create_client(url, key)


@lru_cache(maxsize=1)
def get_supabase():
    """Klien bersama untuk akses tabel. Jangan dipakai untuk sign_in/sign_up."""
    return _buat_klien()


def buat_klien_auth():
    """Klien sekali pakai khusus auth, supaya sesi tak menempel antar permintaan."""
    return _buat_klien()
