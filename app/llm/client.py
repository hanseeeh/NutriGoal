"""
Koneksi LLM dengan 2 provider yang bisa ditukar via .env (LLM_PROVIDER):
  ollama -> LLaMA lokal via Ollama (BAWAAN, gratis, tanpa kuota)
  gemini -> Google Gemini API (butuh GEMINI_API_KEY)
Lapisan lain cukup memanggil generate().

Bawaannya sengaja `ollama`: aplikasi menjanjikan ke pengguna bahwa isi
percakapan tidak dikirim ke penyedia model pihak ketiga. Karena .env tidak
ikut repo, bawaan `gemini` akan diam-diam melanggar janji itu pada pemasangan
baru. Mengirim percakapan keluar harus jadi pilihan sadar, bukan bawaan.
"""

from __future__ import annotations

import os
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()

PROVIDER = os.getenv("LLM_PROVIDER", "ollama").strip().lower()
MODEL_GEMINI = "gemini-flash-lite-latest"
MODEL_OLLAMA = os.getenv("OLLAMA_MODEL", "llama3.1:8b")


class LLMError(RuntimeError):
    """Gagal memanggil LLM (key hilang, jaringan, kuota, server mati)."""

@lru_cache(maxsize=1)
def _get_gemini_client():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise LLMError("GEMINI_API_KEY tidak ditemukan di .env.")
    from google import genai
    return genai.Client(api_key=api_key)


def _generate_gemini(system, user, temperature, max_output_tokens) -> str:
    from google.genai import types
    try:
        resp = _get_gemini_client().models.generate_content(
            model=MODEL_GEMINI, contents=user,
            config=types.GenerateContentConfig(
                system_instruction=system, temperature=temperature,
                max_output_tokens=max_output_tokens,
            ),
        )
    except Exception as e:
        raise LLMError(f"Panggilan Gemini gagal: {type(e).__name__}: {e}") from e
    teks = (resp.text or "").strip()
    if not teks:
        raise LLMError("Gemini mengembalikan balasan kosong.")
    return teks


def _generate_ollama(system, user, temperature, max_output_tokens) -> str:
    import ollama
    try:
        resp = ollama.chat(
            model=MODEL_OLLAMA,
            messages=[{"role": "system", "content": system},
                      {"role": "user", "content": user}],
            options={"temperature": temperature, "num_predict": max_output_tokens},
        )
    except Exception as e:
        raise LLMError(f"Panggilan Ollama gagal: {type(e).__name__}: {e}. "
                       "Pastikan Ollama berjalan dan model sudah di-pull.") from e
    teks = (resp.get("message", {}).get("content") or "").strip()
    if not teks:
        raise LLMError("Ollama mengembalikan balasan kosong.")
    return teks


_TERAKHIR: dict[str, object] = {"hidup": None, "pesan": "belum pernah dipanggil"}


def generate(system_instruction: str, user_prompt: str,
             temperature: float = 0.7, max_output_tokens: int = 1500) -> str:
    """Panggil LLM aktif (sesuai LLM_PROVIDER)."""
    try:
        if PROVIDER == "ollama":
            teks = _generate_ollama(system_instruction, user_prompt,
                                    temperature, max_output_tokens)
        elif PROVIDER == "gemini":
            teks = _generate_gemini(system_instruction, user_prompt,
                                    temperature, max_output_tokens)
        else:
            raise LLMError(f"LLM_PROVIDER tidak dikenali: '{PROVIDER}' "
                           f"(pakai 'gemini' atau 'ollama').")
    except LLMError as e:
        _TERAKHIR.update(hidup=False, pesan=str(e)[:200])
        raise
    _TERAKHIR.update(hidup=True, pesan="ok")
    return teks


def status() -> dict:
    """Keadaan LLM menurut panggilan terakhir.

    Saat LLM mati, sistem diam-diam jatuh ke template — aman, tapi berarti
    sesi evaluasi bisa berjalan penuh tanpa LLM sama sekali dan datanya
    terlanjur dipakai untuk menilai jalur yang tak pernah hidup. Status ini
    dilaporkan di /api/health supaya kondisi itu terlihat sebelum sesi mulai.

    Tidak memanggil LLM sendiri: hanya melaporkan hasil panggilan terakhir,
    supaya pemeriksaan kesehatan tetap murah.
    """
    return {"provider": PROVIDER,
            "model": MODEL_OLLAMA if PROVIDER == "ollama" else MODEL_GEMINI,
            "hidup": _TERAKHIR["hidup"], "pesan": _TERAKHIR["pesan"]}
