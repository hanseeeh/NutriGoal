
from __future__ import annotations
import re
from app.core.models import Aktivitas, Entities, Gender, Goal

KATA_GENDER: dict[str, Gender] = {
    "pria": Gender.PRIA, "cowok": Gender.PRIA, "laki": Gender.PRIA,
    "laki-laki": Gender.PRIA, "lelaki": Gender.PRIA, "cwo": Gender.PRIA,
    "wanita": Gender.WANITA, "cewek": Gender.WANITA, "perempuan": Gender.WANITA,
    "cwe": Gender.WANITA,
}
KATA_AKTIVITAS: dict[str, Aktivitas] = {
    "ringan": Aktivitas.RINGAN, "jarang": Aktivitas.RINGAN, "mager": Aktivitas.RINGAN,
    "sedang": Aktivitas.SEDANG, "lumayan": Aktivitas.SEDANG,
    "berat": Aktivitas.BERAT, "aktif": Aktivitas.BERAT, "sering": Aktivitas.BERAT,
}
KATA_GOAL: dict[str, Goal] = {
    "cutting": Goal.CUTTING, "diet": Goal.CUTTING, "turun": Goal.CUTTING,
    "kurus": Goal.CUTTING, "langsing": Goal.CUTTING, "defisit": Goal.CUTTING,
    "bulking": Goal.BULKING, "naik": Goal.BULKING, "gemuk": Goal.BULKING,
    "berotot": Goal.BULKING, "surplus": Goal.BULKING,
}
KATA_BUANG_MAKANAN = [
    "gua", "gue", "gw", "aku", "saya", "ku", "abis", "habis", "tadi", "td", "barusan",
    "baru", "udah", "sudah", "makan", "makanan", "minum", "minuman", "nyemil", "ngemil",
    "sarapan", "siang", "sore", "malem", "malam", "pagi", "nih", "dong", "sih", "kok",
    "hari", "ini", "kemarin", "semalam", "tdi", "lagi", "lg",
    "berapa", "kalori", "kalorinya", "kandungan", "gizi", "di", "ada", "itu", "dgn",
]

PENGHUBUNG_MAKANAN = re.compile(
    r"\s+(?:dengan|sama|dan|serta|plus|ama|trus|terus)\s+|\s*[,+&]\s*")

KATA_PORSI = [
    "porsi", "piring", "mangkok", "mangkuk", "potong", "tusuk", "gelas", "buah", "butir",
    "sendok", "sdt", "sdm", "scoop", "cup", "botol", "bungkus", "bungkusnya",
    "lembar", "lbr", "iris", "keping", "batang", "ikat", "siung", "kotak",
    "kaleng", "sachet", "centong", "biji",
]

KATA_BUANG_OLAHRAGA = [
    "gua", "gue", "gw", "aku", "saya", "ku", "abis", "habis", "tadi", "barusan",
    "baru", "udah", "sudah", "selesai", "sehabis", "setelah", "olahraga", "olah",
    "raga", "workout", "work", "out", "latihan", "nge", "ngegym", "selama", "during",
    "nih", "dong", "sih", "kok", "tadi", "pagi", "siang", "sore", "malam", "malem",
]

ANGKA_KATA = {
    "se": 1, "satu": 1, "dua": 2, "tiga": 3, "empat": 4, "lima": 5,
    "enam": 6, "tujuh": 7, "delapan": 8, "sembilan": 9, "sepuluh": 10,
}


def _cari_gender(t: str) -> Gender | None:
    for kata, nilai in KATA_GENDER.items():
        if re.search(rf"\b{re.escape(kata)}\b", t):
            return nilai
    return None

def _cari_aktivitas(t: str) -> Aktivitas | None:
    tingkat = "ringan|sedang|berat|aktif|jarang|sering|mager|lumayan"
    konteks = "aktivitas|aktifitas|olahraga|olah raga|gerak|kerja|workout|gym"

    m = re.search(rf"(?:{konteks})\w*\s+(?:nya\s+)?({tingkat})", t)
    if m:
        return KATA_AKTIVITAS.get(m.group(1))
    m = re.search(rf"({tingkat})\s+(?:banget\s+)?(?:{konteks})", t)
    if m:
        return KATA_AKTIVITAS.get(m.group(1))
    if re.search(r"\bmager\b", t):
        return Aktivitas.RINGAN
    return None

def _cari_goal(t: str) -> Goal | None:
    for kata, nilai in KATA_GOAL.items():
        if re.search(rf"\b{re.escape(kata)}\b", t):
            return nilai
    return None

def _cari_tinggi(t: str) -> float | None:
    m = re.search(r"(\d{2,3}(?:[.,]\d+)?)\s*cm\b", t) or re.search(r"\btinggi(?:nya)?\s*(\d{2,3})", t)
    return float(m.group(1).replace(",", ".")) if m else None

def _cari_umur(t: str) -> int | None:
    m = re.search(r"\b(?:umur|usia)\s*(\d{1,3})", t) or re.search(r"\b(\d{1,3})\s*(?:tahun|thn|th)\b", t)
    return int(m.group(1)) if m else None

def _klasifikasi_berat(t: str, ada_konteks_goal: bool) -> tuple[float | None, float | None]:
    berat = target = None
    tanpa_konteks: list[float] = []
    for m in re.finditer(r"(\d{2,3}(?:[.,]\d+)?)\s*kg\b", t):
        nilai = float(m.group(1).replace(",", "."))
        sebelum = t[max(0, m.start() - 16):m.start()]
        if "target" in sebelum or re.search(r"\b(jadi|ke)\s*$", sebelum):
            target = nilai
        elif re.search(r"\b(berat|bb|bobot)\w*\s*(badan)?\s*$", sebelum):
            berat = nilai
        else:
            tanpa_konteks.append(nilai)
    for nilai in tanpa_konteks:
        if berat is None and not ada_konteks_goal:
            berat = nilai
        elif target is None:
            target = nilai
        elif berat is None:
            berat = nilai
    return berat, target

def _cari_porsi(t: str) -> float | None:
    satuan = "|".join(KATA_PORSI)
    m = re.search(rf"\b(\d+|{'|'.join(ANGKA_KATA)})\s*(?:{satuan})\b", t)
    if m:
        tok = m.group(1)
        return float(tok) if tok.isdigit() else float(ANGKA_KATA[tok])
    if re.search(rf"\bse(?:{satuan})\b", t):
        return 1.0
    # Angka kecil yang berdiri sendiri, mis. "apel 2". Dibatasi 1-20 supaya
    # takaran gram seperti "nasi 250" tidak salah dibaca sebagai jumlah porsi.
    m = re.search(r"(?<![\d,.])([1-9]|1\d|20)(?![\d,.])", t)
    return float(m.group(1)) if m else None

def cari_durasi_jam(teks: str) -> float | None:
    t = teks.lower()
    jam = menit = 0.0
    ada = False
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:jam|hour|jm)\b", t)
    if m:
        jam, ada = float(m.group(1).replace(",", ".")), True
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:menit|mnt|min)\b", t)
    if m:
        menit, ada = float(m.group(1).replace(",", ".")), True
    if re.search(r"\b(setengah jam|1/2 jam)\b", t):
        jam, ada = jam + 0.5, True
    elif re.search(r"\bsejam\b", t):
        jam, ada = jam + 1.0, True
    return round(jam + menit / 60.0, 3) if ada else None

def ekstrak_olahraga(teks: str) -> str | None:
    t = teks.lower()
    t = re.sub(r"(\d+(?:[.,]\d+)?)\s*(?:jam|hour|jm|menit|mnt|min)\b", " ", t)
    t = re.sub(r"\b(setengah jam|1/2 jam|sejam)\b", " ", t)
    t = re.sub(r"[\d?!.,]+", " ", t)
    frasa = " ".join(w for w in t.split() if w not in KATA_BUANG_OLAHRAGA).strip()
    return frasa or None

def pisah_makanan(teks: str) -> list[tuple[str, float]]:
    hasil = []
    for bagian in PENGHUBUNG_MAKANAN.split(teks.lower()):
        bagian = bagian.strip()
        if not bagian:
            continue
        nama = ekstrak_makanan(bagian)
        if nama:
            hasil.append((nama, _cari_porsi(bagian) or 1.0))
    return hasil


def ekstrak_makanan(teks: str) -> str | None:
    satuan = "|".join(KATA_PORSI)
    t = teks.lower()
    t = re.sub(rf"\b(\d+|{'|'.join(ANGKA_KATA)})\s*(?:{satuan})\b", " ", t)
    t = re.sub(rf"\bse(?:{satuan})\b", " ", t)
    t = re.sub(r"[\d?!.,]+", " ", t)
    frasa = " ".join(w for w in t.split() if w not in KATA_BUANG_MAKANAN).strip()
    return frasa or None


def ekstrak_entitas(teks: str, ada_konteks_goal: bool = False) -> Entities:
    t = teks.lower()
    ent = Entities(
        gender=_cari_gender(t), umur=_cari_umur(t), tinggi=_cari_tinggi(t),
        aktivitas=_cari_aktivitas(t), goal=_cari_goal(t), porsi=_cari_porsi(t),
    )
    ent.berat, ent.target_berat = _klasifikasi_berat(t, ada_konteks_goal)
    return ent
