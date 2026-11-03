# Regex Intent Classifier (REGEX)

from __future__ import annotations
import re
from app.core.models import Intent

PENANDA_MOTIVASI = [
    "males", "malas", "capek", "capai", "lelah", "nyerah", "menyerah",
    "gagal", "susah", "berat banget", "gabisa", "ga bisa", "putus asa",
    "semangat", "motivasi", "bosen", "bosan", "stress", "stres",
]

PENANDA_CEK_PROGRESS = [
    "progres", "progress", "sisa kalori", "udah berapa", "sudah berapa",
    "berapa lagi", "sejauh ini", "hari ini udah", "cek", "rekap", "sisa jatah",
    "jatah harian", "jatah kalori", "jatah saya", "jatah gua", "target harian",
    "target kalori", "kebutuhan kalori", "berapa jatah", "sisa saya", "status",
]

PENANDA_MEALPLAN = [
    "enaknya makan", "makan apa", "rekomendasi", "saran makan", "saranin",
    "menu", "sebaiknya makan", "bagusnya makan", "mau makan apa", "usul",
    "mealplan", "meal plan", "rencana makan", "jadwal makan", "atur makan",
    "cemilan", "camilan", "snack", "sarapan apa", "lauk apa",
]

PENANDA_TANYA_KALORI = [
    "berapa kalori", "kalori", "berapa kal", "kandungan", "gizinya",
    "berapa protein", "kalorinya berapa",
]

PENANDA_LAPOR_OLAHRAGA = [
    "olahraga", "olah raga", "workout", "work out", "latihan", "nge-gym", "ngegym",
    "abis lari", "habis lari", "abis olahraga", "habis olahraga", "selesai olahraga",
    "lari", "jogging", "joging", "renang", "berenang", "sepeda", "bersepeda", "gowes",
    "gym", "fitness", "kardio", "cardio", "hiit", "senam", "aerobik", "zumba", "yoga",
    "badminton", "futsal", "basket", "voli", "tenis", "angkat beban", "push up",
    "sit up", "plank", "squat", "skipping", "lompat tali", "hiking", "mendaki",
    "tinju", "boxing", "muay thai", "silat", "karate", "taekwondo",
]

PENANDA_LAPOR_MAKAN = [
    "abis makan", "habis makan", "tadi makan", "barusan makan", "baru makan",
    "udah makan", "sudah makan", "gua makan", "gue makan", "aku makan",
    "saya makan", "nyemil", "ngemil", "sarapan", "makan siang", "makan malam", "makan",
    "minum", "abis minum", "habis minum", "tadi minum",
]

PENANDA_GOAL = [
    "cutting", "bulking", "mau turun", "mau naik", "target berat", "pengen kurus",
    "pengen gemuk", "mau diet", "goal", "tujuan", "mau cutting", "mau bulking",
    "pengen turun", "pengen naik", "defisit", "surplus",
    "stay", "maintain", "mau stay", "jaga berat", "pertahankan berat",
    "mempertahankan berat", "berat tetap",
]

def _ada(teks: str, penanda: list[str]) -> bool:
    return any(re.search(rf"\b{re.escape(p)}\b", teks) for p in penanda)

def _ada_data_biometrik(t: str) -> bool:
    return bool(
        re.search(r"\d+\s*(cm|kg|tahun|thn|th)\b", t)
        or re.search(r"\b(umur|usia|tinggi|berat)\b", t)
        or re.search(r"\b(pria|wanita|cowok|cewek|laki|perempuan)\b", t)
    )

def klasifikasi_intent(teks: str) -> Intent:
    t = teks.lower().strip()
    if not t:
        return Intent.FALLBACK
    if _ada(t, PENANDA_MOTIVASI):
        return Intent.BUTUH_MOTIVASI
    if _ada(t, PENANDA_CEK_PROGRESS):
        return Intent.CEK_PROGRESS
    if _ada(t, PENANDA_GOAL):
        return Intent.SET_GOAL
    if _ada(t, PENANDA_MEALPLAN):
        return Intent.MINTA_MEALPLAN
    if _ada(t, PENANDA_LAPOR_OLAHRAGA):
        return Intent.LAPOR_OLAHRAGA
    if _ada(t, PENANDA_LAPOR_MAKAN):
        return Intent.LAPOR_MAKANAN
    if _ada(t, PENANDA_TANYA_KALORI):
        return Intent.TANYA_KALORI
    if _ada_data_biometrik(t):
        return Intent.SET_PROFILE
    return Intent.FALLBACK