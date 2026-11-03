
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
    "stay": Goal.STAY, "maintain": Goal.STAY, "maintenance": Goal.STAY,
    "pertahankan": Goal.STAY, "mempertahankan": Goal.STAY, "jaga": Goal.STAY,
    "menjaga": Goal.STAY, "tetap": Goal.STAY, "stabil": Goal.STAY,
    "bulking": Goal.BULKING, "naik": Goal.BULKING, "gemuk": Goal.BULKING,
    "berotot": Goal.BULKING, "surplus": Goal.BULKING,
}
KATA_BUANG_MAKANAN = [
    "gua", "gue", "gw", "aku", "saya", "ku", "abis", "habis", "tadi", "td", "barusan",
    "baru", "udah", "sudah", "makan", "makanan", "minum", "minuman", "nyemil", "ngemil",
    "sarapan", "siang", "sore", "malem", "malam", "pagi", "nih", "dong", "sih", "kok",
    "hari", "ini", "kemarin", "semalam", "tdi", "lagi", "lg",
    "berapa", "kalori", "kalorinya", "kandungan", "gizi", "di", "ada", "itu", "dgn",
    "aja", "saja", "deh", "doang", "juga", "sekaligus", "banget", "eh", "oh", "ah",
    "dan", "dengan", "serta", "plus", "ama", "trus", "terus", "lalu", "kemudian",
]

PENGHUBUNG_MAKANAN = re.compile(
    r"\s+(?:dengan|sama|dan|serta|plus|ama|trus|terus)\s+|\s*[,+&]\s*")

KATA_PORSI = [
    "porsi", "piring", "mangkok", "mangkuk", "potong", "tusuk", "gelas", "buah", "butir",
    "sendok", "sdt", "sdm", "scoop", "cup", "botol", "bungkus", "bungkusnya",
    "lembar", "lbr", "iris", "keping", "batang", "ikat", "siung", "kotak",
    "kaleng", "sachet", "centong", "biji",
    "gram", "gr", "g",
]

SATUAN_ALIAS = {"bungkusnya": "bungkus", "lbr": "lembar", "gr": "gram", "g": "gram"}

KATA_BUANG_OLAHRAGA = [
    "gua", "gue", "gw", "aku", "saya", "ku", "abis", "habis", "tadi", "barusan",
    "baru", "udah", "sudah", "selesai", "sehabis", "setelah", "olahraga", "olah",
    "raga", "workout", "work", "out", "latihan", "nge", "ngegym", "selama", "during",
    "nih", "dong", "sih", "kok", "tadi", "pagi", "siang", "sore", "malam", "malem",
    "aja", "saja", "deh", "doang", "juga", "banget", "eh", "oh", "ah",
    "loh", "lho", "lah", "kan", "ya", "yah", "nanti", "entar", "ntar", "mau",
    "sekitar", "kira", "kurleb", "ada", "adakah", "apakah", "emang",
    "emangnya", "bisa", "boleh", "kalo", "kalau",
    "gak", "ga", "gk", "nggak", "ngga", "tidak", "tak", "ndak", "bukan", "salah",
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

def cari_takaran(t: str) -> tuple[float, str | None] | None:
    satuan = "|".join(sorted(KATA_PORSI, key=len, reverse=True))
    m = re.search(rf"\b(\d+(?:[.,]\d+)?|{'|'.join(ANGKA_KATA)})\s*({satuan})\b", t)
    if m:
        tok = m.group(1)
        jumlah = (float(tok.replace(",", ".")) if tok[0].isdigit()
                  else float(ANGKA_KATA[tok]))
        return jumlah, SATUAN_ALIAS.get(m.group(2), m.group(2))
    m = re.search(rf"\bse({satuan})\b", t)
    if m:
        return 1.0, SATUAN_ALIAS.get(m.group(1), m.group(1))
    m = re.search(r"(?<![\d,.])([1-9]|1\d|20)(?![\d,.])", t)
    return (float(m.group(1)), None) if m else None


def _cari_porsi(t: str) -> float | None:
    takaran = cari_takaran(t)
    return takaran[0] if takaran else None

ANGKA_UCAP = {
    **ANGKA_KATA,
    "sebelas": 11, "dua belas": 12, "tiga belas": 13, "empat belas": 14,
    "lima belas": 15, "enam belas": 16, "tujuh belas": 17, "delapan belas": 18,
    "sembilan belas": 19, "dua puluh": 20, "dua puluh satu": 21,
    "dua puluh dua": 22, "dua puluh tiga": 23, "dua puluh empat": 24,
}

PECAHAN_JAM = {
    "setengah": 0.5, "stengah": 0.5, "separuh": 0.5, "1/2": 0.5,
    "seperempat": 0.25, "1/4": 0.25, "tiga perempat": 0.75, "3/4": 0.75,
}

JAM_SEHARI = 24.0

_UCAP = "|".join(sorted(ANGKA_UCAP, key=len, reverse=True))
_PECAHAN = "|".join(sorted(PECAHAN_JAM, key=len, reverse=True))
_BILANGAN = rf"\d+(?:[.,]\d+)?|{_UCAP}"
_JAM = r"jam|jm|hour"
_MENIT = r"menit|mnt|min"

WAKTU_HARI = {"pagi": 0, "subuh": 0, "siang": 12, "sore": 12, "malam": 12}

_WAKTU = "|".join(WAKTU_HARI)

POLA_RENTANG_JAM = re.compile(
    rf"\bjam\s*(?P<j1>\d{{1,2}})(?:[.:](?P<m1>\d{{2}}))?\s*(?P<w1>{_WAKTU})?\s*"
    rf"(?:sampai|sampe|s/d|sd|hingga|ke|-|–)\s*"
    rf"(?:jam\s*)?(?P<j2>\d{{1,2}})(?:[.:](?P<m2>\d{{2}}))?\s*(?P<w2>{_WAKTU})?\b")

POLA_DURASI = re.compile(
    rf"(?P<tanda>kurang|lebih|plus|ditambah)?\s*(?:"
    rf"(?P<a>{_BILANGAN})\s+(?P<ap>{_PECAHAN})\s*(?:{_JAM})\b"
    rf"|(?P<b>{_BILANGAN})\s*(?:{_JAM})\w*\s+(?P<bp>{_PECAHAN})\b"
    rf"|(?P<cp>{_PECAHAN})\s*(?:{_JAM})\b"
    rf"|(?P<d>{_BILANGAN})\s*(?:{_JAM})\w*\b"
    rf"|(?P<e>{_BILANGAN})\s*(?:{_MENIT})\w*\b"
    rf"|(?P<f>sejam)\b"
    rf"|(?P<gp>{_PECAHAN})\b)")


def _nilai_angka(tok: str) -> float:
    tok = tok.strip()
    return float(tok.replace(",", ".")) if tok[0].isdigit() else float(ANGKA_UCAP[tok])


def _ke_24jam(jam: int, waktu: str | None) -> float:
    if waktu is None:
        return float(jam)
    geser = WAKTU_HARI[waktu]
    if jam == 12:
        return 0.0 if waktu in ("malam", "pagi", "subuh") else 12.0
    return float(jam + geser if jam < 12 else jam)


def _rentang_jam(t: str) -> float | None:
    m = POLA_RENTANG_JAM.search(t)
    if m is None:
        return None
    mulai = _ke_24jam(int(m.group("j1")), m.group("w1")) + int(m.group("m1") or 0) / 60.0
    selesai = _ke_24jam(int(m.group("j2")), m.group("w2")) + int(m.group("m2") or 0) / 60.0
    if max(mulai, selesai) > JAM_SEHARI:
        return None
    lama = selesai - mulai
    if lama <= 0:
        lama += JAM_SEHARI
    return round(lama, 3)


def _jam_dari(m: re.Match, sudah_ada: bool) -> float | None:
    if m.group("a"):
        return _nilai_angka(m.group("a")) + PECAHAN_JAM[m.group("ap")]
    if m.group("b"):
        return _nilai_angka(m.group("b")) + PECAHAN_JAM[m.group("bp")]
    if m.group("cp"):
        return PECAHAN_JAM[m.group("cp")]
    if m.group("d"):
        return _nilai_angka(m.group("d"))
    if m.group("e"):
        return _nilai_angka(m.group("e")) / 60.0
    if m.group("f"):
        return 1.0
    if m.group("gp") and sudah_ada:
        return PECAHAN_JAM[m.group("gp")]
    return None


def cari_durasi_jam(teks: str) -> float | None:
    t = " ".join(teks.lower().split())
    rentang = _rentang_jam(t)
    if rentang is not None:
        return rentang
    total = 0.0
    ada = False
    for m in POLA_DURASI.finditer(t):
        nilai = _jam_dari(m, ada)
        if nilai is None:
            continue
        kurang = (m.group("tanda") or "") == "kurang"
        total += -nilai if kurang else nilai
        ada = True
    if not ada or total <= 0:
        return None
    return round(total, 3)

def ekstrak_olahraga(teks: str) -> str | None:
    t = " ".join(teks.lower().split())
    t = POLA_RENTANG_JAM.sub(" ", t)
    t = POLA_DURASI.sub(" ", t)
    t = re.sub(rf"\b(?:{_PECAHAN}|sejam|dari|sampai|sampe|hingga|{_WAKTU})\b", " ", t)
    t = re.sub(r"[\d?!.,]+", " ", t)
    frasa = " ".join(w for w in t.split() if w not in KATA_BUANG_OLAHRAGA).strip()
    return frasa or None

BARIS_DAFTAR = re.compile(r"[\r\n]+|^\s*[-*\u2022]\s*|(?m)^\s*\d+\s*[.)]\s*")


def _baris_daftar(teks: str) -> list[str]:
    """Pecah daftar bernomor atau berpoin menjadi baris.

    Pengguna menulis makanannya sebagai daftar: "1. nasi 148 gram" di baris
    sendiri. Tanpa pemecahan ini seluruh daftar dibaca sebagai satu nama dan
    hanya satu makanan yang tercatat.
    """
    return [b.strip() for b in BARIS_DAFTAR.split(teks) if b and b.strip()]


def pisah_takaran(teks: str) -> list[tuple[str, float, str | None]]:
    hasil = []
    potongan = []
    for baris in _baris_daftar(teks):
        potongan.extend(PENGHUBUNG_MAKANAN.split(baris.lower()))
    for bagian in potongan:
        bagian = bagian.strip()
        if not bagian:
            continue
        nama = ekstrak_makanan(bagian)
        if not nama:
            continue
        takaran = cari_takaran(bagian)
        hasil.append((nama, takaran[0] if takaran else 1.0,
                      takaran[1] if takaran else None))
    return hasil


def pisah_makanan(teks: str) -> list[tuple[str, float]]:
    return [(nama, jumlah) for nama, jumlah, _ in pisah_takaran(teks)]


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
