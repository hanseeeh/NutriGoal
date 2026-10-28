"""Autentikasi lewat Supabase Auth.

Password TIDAK pernah disimpan atau di-hash sendiri — seluruhnya ditangani
Supabase Auth (tabel `auth.users`). Tabel `pengguna` hanya menyimpan rujukan
`auth_id`, sehingga profil gizi terpisah rapi dari kredensial.
"""

from __future__ import annotations

import os

from app.db.supabase_client import buat_klien_auth, coba_ulang

# Saat diakses dari luar, galat Supabase yang tak dikenali tidak ditampilkan
# apa adanya karena bisa memuat detail internal.
MODE_PUBLIK = os.getenv("MODE_PUBLIK", "0") == "1"


class AuthError(RuntimeError):
    """Pendaftaran/login gagal (email dipakai, sandi salah, token tak sah)."""


def _opsi(captcha_token: str | None) -> dict:
    return {"options": {"captcha_token": captcha_token}} if captcha_token else {}


def daftar(email: str, sandi: str,
           captcha_token: str | None = None) -> tuple[str, str | None]:
    """Buat akun baru -> (auth_id, access_token|None bila perlu konfirmasi email)."""
    try:
        hasil = coba_ulang(lambda: buat_klien_auth().auth.sign_up(
            {"email": email, "password": sandi, **_opsi(captcha_token)}))
    except Exception as e:
        raise AuthError(_pesan(e)) from e
    if not hasil.user:
        raise AuthError("Pendaftaran gagal. Coba email lain.")
    return hasil.user.id, (hasil.session.access_token if hasil.session else None)


def masuk(email: str, sandi: str,
          captcha_token: str | None = None) -> tuple[str, str]:
    """Login. -> (auth_id, access_token)."""
    try:
        hasil = coba_ulang(lambda: buat_klien_auth().auth.sign_in_with_password(
            {"email": email, "password": sandi, **_opsi(captcha_token)}))
    except Exception as e:
        raise AuthError(_pesan(e)) from e
    if not (hasil.user and hasil.session):
        raise AuthError("Email atau kata sandi salah.")
    return hasil.user.id, hasil.session.access_token


def kirim_reset_sandi(email: str) -> None:
    """Kirim email pemulihan sandi. Sengaja tidak membedakan email terdaftar
    atau tidak, supaya tak bisa dipakai menebak akun yang ada."""
    try:
        coba_ulang(lambda: buat_klien_auth().auth.reset_password_for_email(email))
    except Exception:
        pass


def auth_id_dari_token(token: str) -> str:
    """Verifikasi token bearer ke Supabase; -> auth_id."""
    try:
        hasil = coba_ulang(lambda: buat_klien_auth().auth.get_user(token))
    except Exception as e:
        raise AuthError("Sesi tidak sah atau sudah kedaluwarsa.") from e
    if not (hasil and hasil.user):
        raise AuthError("Sesi tidak sah atau sudah kedaluwarsa.")
    return hasil.user.id


def _pesan(e: Exception) -> str:
    """Ubah galat Supabase jadi pesan berbahasa Indonesia yang jelas."""
    teks = str(e).lower()
    if "already registered" in teks or "already been registered" in teks:
        return "Email ini sudah terdaftar. Silakan masuk."
    if "invalid login" in teks or "invalid credentials" in teks:
        return "Email atau kata sandi salah."
    if "password should be" in teks or "weak" in teks:
        return "Kata sandi terlalu pendek (minimal 6 karakter)."
    if "email" in teks and "invalid" in teks:
        return "Format email tidak valid."
    if "rate limit" in teks or "too many requests" in teks:
        return ("Batas pengiriman email Supabase tercapai. Tunggu sekitar satu "
                "jam, atau matikan konfirmasi email di pengaturan Supabase.")
    if "for security purposes" in teks:
        return "Terlalu cepat mencoba lagi. Tunggu sebentar lalu ulangi."
    if "captcha" in teks:
        return "Verifikasi CAPTCHA gagal. Coba ulangi."
    if "confirm" in teks:
        return "Email belum dikonfirmasi. Cek kotak masukmu."
    if MODE_PUBLIK:
        return "Gagal memproses permintaan. Coba lagi sebentar lagi."
    return f"Gagal memproses: {e}"
