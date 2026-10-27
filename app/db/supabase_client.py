"""Klien Supabase bersama (singleton).

Seluruh akses basis data berjalan dari backend memakai SERVICE ROLE KEY yang
melewati RLS. Kunci ini rahasia dan tidak boleh sampai ke frontend.
"""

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
    """Ulangi panggilan Supabase yang gagal di lapisan transport.

    Socket keep-alive yang sudah ditutup di sisi server membuat permintaan
    berikutnya gagal dengan "Server disconnected" tanpa pernah sampai ke basis
    data, jadi aman diulang. Hanya galat transport yang diulang; respons HTTP
    yang menolak (mis. pelanggaran constraint) langsung dilempar.
    """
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
