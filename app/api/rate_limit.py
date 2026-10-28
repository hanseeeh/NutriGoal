"""Pembatas laju permintaan: per token bila ada, baru per alamat IP."""

from __future__ import annotations

import hashlib
import os
import time
from collections import defaultdict, deque

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

BATAS = {
    "chat": (20, 60),
    "auth": (60, 300),
    "umum": (120, 60),
    "sandi": (8, 300),
}

PESAN = {
    "chat": "Kebanyakan pesan beruntun. Tunggu sebentar ya.",
    "auth": "Terlalu banyak permintaan. Tunggu sebentar ya.",
    "umum": "Terlalu banyak permintaan. Tunggu sebentar ya.",
    "sandi": "Terlalu sering salah memasukkan sandi untuk email ini. "
             "Coba lagi beberapa menit lagi.",
}

_jejak: dict[tuple[str, str], deque[float]] = defaultdict(deque)

# Dinyalakan hanya saat aplikasi diakses lewat tunnel/proxy. Mempercayai
# X-Forwarded-For tanpa proxy di depan membuat siapa pun bisa memalsukan
# alamatnya, jadi bawaannya mati.
MODE_PUBLIK = os.getenv("MODE_PUBLIK", "0") == "1"


# Pemetaan jalur & identitas
def _grup(jalur: str) -> str:
    if jalur.startswith("/api/auth"):
        return "auth"
    if jalur == "/api/chat":
        return "chat"
    return "umum"


def _alamat(request: Request) -> str:
    """Di belakang tunnel, request.client selalu alamat proses tunnel itu
    sendiri, sehingga semua peserta terhitung sebagai satu orang."""
    if MODE_PUBLIK:
        maju = request.headers.get("x-forwarded-for", "")
        if maju:
            return maju.split(",")[0].strip()
    klien = request.client
    return klien.host if klien else "?"


def _identitas(request: Request) -> str:
    kepala = request.headers.get("authorization", "")
    if kepala:
        return "t:" + hashlib.sha256(kepala.encode()).hexdigest()[:16]
    return "ip:" + _alamat(request)


# Penghitungan jendela geser
def _lewat_batas(kunci: tuple[str, str], maks: int, jendela: int) -> int:
    """Kembalikan 0 bila masih boleh, atau detik tunggu bila sudah lewat batas."""
    sekarang = time.monotonic()
    jejak = _jejak[kunci]
    while jejak and sekarang - jejak[0] > jendela:
        jejak.popleft()
    if len(jejak) >= maks:
        return max(1, int(jendela - (sekarang - jejak[0])) + 1)
    jejak.append(sekarang)
    return 0


def bersihkan() -> None:
    _jejak.clear()


def periksa_sandi(email: str) -> None:
    """Batasi percobaan sandi per email, bukan per IP yang dipakai bersama."""
    from fastapi import HTTPException

    maks, jendela = BATAS["sandi"]
    tunggu = _lewat_batas(("e:" + email.strip().lower(), "sandi"), maks, jendela)
    if tunggu:
        raise HTTPException(429, PESAN["sandi"], headers={"Retry-After": str(tunggu)})


# Middleware
class PembatasLaju(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        jalur = request.url.path
        if not jalur.startswith("/api") or jalur == "/api/health":
            return await call_next(request)

        grup = _grup(jalur)
        maks, jendela = BATAS[grup]
        tunggu = _lewat_batas((_identitas(request), grup), maks, jendela)
        if tunggu:
            return JSONResponse(
                {"detail": PESAN[grup]},
                status_code=429,
                headers={"Retry-After": str(tunggu)},
            )
        return await call_next(request)
