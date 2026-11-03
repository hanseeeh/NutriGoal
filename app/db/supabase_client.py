# Supabase Client for NutriGoal

from __future__ import annotations
import os
import time
from functools import lru_cache
from typing import Callable, TypeVar

import httpx
from dotenv import load_dotenv

load_dotenv()

TABEL = ("pengguna", "catatan_makan", "catatan_olahraga", "riwayat_harian", "percakapan")
PERCOBAAN = 3
JEDA_DETIK = 0.3
T = TypeVar("T")

class SupabaseError(RuntimeError):
    """Konfigurasi Supabase hilang atau panggilan gagal."""

# Retry GET Req
def coba_ulang(aksi: Callable[[], T]) -> T:
    for percobaan in range(1, PERCOBAAN + 1):
        try:
            return aksi()
        except httpx.TransportError:
            if percobaan == PERCOBAAN:
                raise
            time.sleep(JEDA_DETIK * percobaan)
    raise SupabaseError("Panggilan Supabase gagal tanpa hasil.")

def terkonfigurasi() -> bool:
    return bool(os.getenv("SUPABASE_URL") and os.getenv("SUPABASE_SERVICE_KEY"))

# Supabase Client Connection
def _buat_klien():
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_SERVICE_KEY")
    if not (url and key):
        raise SupabaseError("SUPABASE_URL / SUPABASE_SERVICE_KEY belum diisi di .env ")
    from supabase import create_client
    return create_client(url, key)

@lru_cache(maxsize=1)
def get_supabase():
    return _buat_klien()

def buat_klien_auth():
    return _buat_klien()