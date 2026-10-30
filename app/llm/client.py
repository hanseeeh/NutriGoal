"""Koneksi LLM dua provider, dipilih lewat LLM_PROVIDER di .env.

Bawaannya ollama supaya percakapan tetap lokal pada pemasangan baru; memakai
gemini berarti mengirim isi percakapan ke pihak ketiga.
"""

from __future__ import annotations

import os
from functools import lru_cache

from dotenv import load_dotenv

load_dotenv()

PROVIDER = os.getenv("LLM_PROVIDER", "ollama").strip().lower()
MODEL_GEMINI = "gemini-flash-lite-latest"
MODEL_OLLAMA = os.getenv("OLLAMA_MODEL", "llama3.1:8b")


def _benih() -> int | None:
    nilai = os.getenv("LLM_SEED", "").strip()
    return int(nilai) if nilai.lstrip("-").isdigit() else None


def _suhu(bawaan: float) -> float:
    nilai = os.getenv("LLM_TEMPERATURE", "").strip()
    try:
        return float(nilai)
    except ValueError:
        return bawaan


class LLMError(RuntimeError):
    """Gagal memanggil LLM (key hilang, jaringan, kuota, server mati)."""

@lru_cache(maxsize=1)
def _get_gemini_client():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise LLMError("GEMINI_API_KEY tidak ditemukan di .env.")
    from google import genai
    return genai.Client(api_key=api_key)


def _generate_gemini(system, user, temperature, max_output_tokens) -> tuple[str, bool]:
    from google.genai import types
    try:
        resp = _get_gemini_client().models.generate_content(
            model=MODEL_GEMINI, contents=user,
            config=types.GenerateContentConfig(
                system_instruction=system, temperature=temperature,
                max_output_tokens=max_output_tokens, seed=_benih(),
            ),
        )
    except Exception as e:
        raise LLMError(f"Panggilan Gemini gagal: {type(e).__name__}: {e}") from e
    teks = (resp.text or "").strip()
    if not teks:
        raise LLMError("Gemini mengembalikan balasan kosong.")
    return teks, _kena_batas_gemini(resp)


def _kena_batas_gemini(resp) -> bool:
    try:
        return str(resp.candidates[0].finish_reason).endswith("MAX_TOKENS")
    except (AttributeError, IndexError, TypeError):
        return False


def _opsi_ollama(temperature: float, max_output_tokens: int) -> dict:
    opsi = {"temperature": temperature, "num_predict": max_output_tokens}
    benih = _benih()
    if benih is not None:
        opsi["seed"] = benih
    return opsi


def _generate_ollama(system, user, temperature, max_output_tokens) -> tuple[str, bool]:
    import ollama
    try:
        resp = ollama.chat(
            model=MODEL_OLLAMA,
            messages=[{"role": "system", "content": system},
                      {"role": "user", "content": user}],
            options=_opsi_ollama(temperature, max_output_tokens),
        )
    except Exception as e:
        raise LLMError(f"Panggilan Ollama gagal: {type(e).__name__}: {e}. "
                       "Pastikan Ollama berjalan dan model sudah di-pull.") from e
    teks = (resp.get("message", {}).get("content") or "").strip()
    if not teks:
        raise LLMError("Ollama mengembalikan balasan kosong.")
    return teks, resp.get("done_reason") == "length"


_TERAKHIR: dict[str, object] = {"hidup": None, "pesan": "belum pernah dipanggil"}


def generate_rinci(system_instruction: str, user_prompt: str,
                   temperature: float = 0.7,
                   max_output_tokens: int = 1500) -> tuple[str, bool]:
    """Panggil LLM aktif, sekalian laporkan apakah balasannya kena batas token.

    Kedua provider menyebutkan alasan berhentinya (`done_reason` pada Ollama,
    `finish_reason` pada Gemini), jadi pemotongan bisa diketahui pasti dan
    tidak perlu ditebak dari bentuk teksnya.
    """
    try:
        temperature = _suhu(temperature)
        if PROVIDER == "ollama":
            teks, terpotong = _generate_ollama(system_instruction, user_prompt,
                                               temperature, max_output_tokens)
        elif PROVIDER == "gemini":
            teks, terpotong = _generate_gemini(system_instruction, user_prompt,
                                               temperature, max_output_tokens)
        else:
            raise LLMError(f"LLM_PROVIDER tidak dikenali: '{PROVIDER}' "
                           f"(pakai 'gemini' atau 'ollama').")
    except LLMError as e:
        _TERAKHIR.update(hidup=False, pesan=str(e)[:200])
        raise
    _TERAKHIR.update(hidup=True, pesan="ok")
    return teks, terpotong


def generate(system_instruction: str, user_prompt: str,
             temperature: float = 0.7, max_output_tokens: int = 1500) -> str:
    """Panggil LLM aktif (sesuai LLM_PROVIDER)."""
    return generate_rinci(system_instruction, user_prompt,
                          temperature, max_output_tokens)[0]


def status() -> dict:
    """Keadaan LLM menurut panggilan terakhir; tidak memanggil LLM sendiri."""
    return {"provider": PROVIDER,
            "model": MODEL_OLLAMA if PROVIDER == "ollama" else MODEL_GEMINI,
            "hidup": _TERAKHIR["hidup"], "pesan": _TERAKHIR["pesan"]}
