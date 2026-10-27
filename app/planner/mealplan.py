
from __future__ import annotations

import random
import re

from app.core.models import ItemMakan, Makanan, MealPlan, NutritionTarget, SlotMakan

SLOT = [
    ("Sarapan", 0.25, "utama"),
    ("Snack pagi", 0.10, "snack"),
    ("Makan siang", 0.30, "utama"),
    ("Snack sore", 0.10, "snack"),
    ("Makan malam", 0.25, "utama"),
]

GRAM_MIN, GRAM_MAX = 50.0, 300.0

_TAK_LAYAK = re.compile(r"\b(?:%s)\b" % "|".join((
    "goreng", "keripik", "kerupuk", "krupuk", "stik", "krispi", "balado", "rendang",
    "mentah", "kering", "instan", "bubuk", "tepung",
    "minyak", "lemak", "mentega", "margarin", "santan",
    "dodol", "sirup", "gula", "permen", "manisan", "sale", "ledre", "lempog",
    "getuk", "enting", "selai", "kue", "wafer", "biskuit", "cokelat", "coklat",
    "saos", "saus", "sambal", "petis", "terasi", "kecap", "bumbu",
    "bakso", "sosis", "nugget", "abon", "dendeng", "kornet", "ampas",
)))

_DILINDUNGI = ("penyu", "maleo", "trenggiling", "duyung", "babirusa", "anoa",
               "banteng", "kuskus", "cendrawasih")

_BUKAN_PANGAN_LAZIM = ("anjing", "kucing", "tikus", "paniki", "kelelawar",
                       "biawak", "bekicot", "keong", "kodok", "katak", "ular",
                       "babi", "lard", "bacon", "kuda")

_TERLARANG = re.compile(r"\b(?:%s)\b" % "|".join(_DILINDUNGI + _BUKAN_PANGAN_LAZIM))

_PENGECUALIAN = ("kacang babi", "pepare ular")


def layak(nama: str) -> bool:
    """Saringan untuk menu yang DIREKOMENDASIKAN sistem. Tidak dipakai saat
    mencocokkan input pengguna, jadi pengguna tetap bisa melaporkan apa pun
    yang ia makan — lihat pemisahan pelaporan dan rekomendasi."""
    if _TAK_LAYAK.search(nama):
        return False
    if any(p in nama for p in _PENGECUALIAN):
        return True
    return not _TERLARANG.search(nama)

UMUM = ("nasi", "kentang", "jagung", "ubi", "singkong", "roti", "mie", "bihun",
        "ayam", "telur", "ikan tongkol", "ikan kembung", "ikan bandeng", "ikan lele",
        "ikan mas", "ikan nila", "ikan kakap", "ikan tuna", "udang", "daging sapi",
        "tempe", "tahu", "kacang hijau", "kacang merah", "kacang tanah",
        "bayam", "kangkung", "brokoli", "wortel", "buncis", "sawi", "kacang panjang",
        "tomat", "timun", "terong", "tauge", "labu",
        "pisang", "apel", "jeruk", "pepaya", "semangka", "mangga", "melon", "nanas",
        "jambu", "alpukat", "anggur")

def _umum(nama: str) -> int:
    return 0 if any(u in nama for u in UMUM) else 1

PREP = ("pepes", "woku", "pelecing", "rica", "tumis", "oseng", "mostarda",
        "gulai", "semur", "opor", "pindang", "gudeg", "botok", "buntil")

def _olahan(nama: str) -> int:
    return 1 if any(p in nama for p in PREP) else 0

def _bersih(nama: str) -> str:
    return nama.split(",")[0].strip()

def _bentuk(m: Makanan) -> int:
    return 0 if getattr(m, "bentuk", "") == "bahan" else 1

PILIHAN_UMUM = {
    "pokok": ("nasi", "nasi tim", "kentang", "jagung muda", "ubi jalar manis",
              "roti putih"),
    "protein_hewani": ("ayam", "telur ayam ras", "telur ayam kampung", "ikan mas",
                       "ikan kakap", "ikan bandeng", "ikan nila", "ikan lele",
                       "ikan tongkol", "ikan kembung", "udang", "daging sapi"),
    "protein_nabati": ("tempe pasar", "tempe kedelai murni", "tahu", "tahu telur",
                       "kacang hijau", "kacang merah", "kacang tanah rebus dg kulit"),
    "sayur": ("bayam", "kangkung", "wortel", "buncis", "sawi", "kacang panjang",
              "labu siam", "terong", "brokoli", "tauge"),
    "buah": ("apel", "semangka", "melon", "nanas", "mangga", "alpukat", "jambu air",
             "jambu biji", "pisang mas", "pisang ambon", "jeruk manis", "pepaya"),
}

UKURAN_KOLAM = 8

_SEMUA_KURASI = frozenset(n for grup in PILIHAN_UMUM.values() for n in grup)

_BAGIAN_TAK_LAZIM = re.compile(r"\b(?:%s)\b" % "|".join((
    "darah", "dideh", "otak", "limpa", "pankreas", "ginjal", "paru", "usus",
    "babat", "empedu", "sumsum", "torpedo", "jeroan", "iso", "ceker",
)))

_DERAU_OCR = re.compile(r"\d")


def dikurasi(nama: str) -> bool:
    """True bila bahan termasuk daftar kurasi. Kategorisasi otomatis masih
    memuat nama merek, sisa OCR, dan bagian hewan yang tak lazim jadi menu,
    jadi yang ditawarkan sistem dibatasi ke daftar ini sampai ahli gizi
    memvalidasi kategorinya."""
    if _DERAU_OCR.search(nama) or _BAGIAN_TAK_LAZIM.search(nama):
        return False
    return _bersih(nama) in _SEMUA_KURASI


def _kolam(kand: list[Makanan], kel: str) -> list[Makanan]:
    """Pilihan harian diambil dari bahan sehari-hari yang dikurasi. Peringkat
    teratas hasil sortir masih memuat bahan tak lazim (mis. telur penyu) karena
    kategorisasi otomatis belum divalidasi ahli gizi, jadi tidak dipakai mentah."""
    umum = PILIHAN_UMUM.get(kel, ())
    terkurasi = [m for m in kand if _bersih(m.nama) in umum]
    return terkurasi or kand[:UKURAN_KOLAM]


def _pokok_pas(acak: random.Random, kolam: list[Makanan], sisa: float) -> Makanan:
    """Makanan pokok dipilih per waktu makan, hanya dari yang sanggup menutup
    sisa jatah kalori dalam batas porsi wajar. Tanpa saringan ini, pokok
    berkalori rendah seperti kentang membuat total harian jauh di bawah target."""
    cukup = [m for m in kolam if m.kalori and m.kalori * GRAM_MAX / 100.0 >= sisa]
    return acak.choice(cukup) if cukup else max(kolam, key=lambda m: m.kalori)


def _ambil(acak: random.Random, kolam: list[Makanan], jumlah: int) -> list[Makanan]:
    if len(kolam) >= jumlah:
        return acak.sample(kolam, jumlah)
    return [acak.choice(kolam) for _ in range(jumlah)]


def _kandidat(daftar: list[Makanan], kel: str, alergi: set[str]) -> list[Makanan]:
    kand = [m for m in daftar if m.kategori == kel and layak(m.nama)
            and not any(a in m.nama for a in alergi)]
    kand.sort(key=lambda m: (_bentuk(m), _umum(m.nama), _olahan(m.nama),
                             m.nama.count(","), len(m.nama)))
    return kand

def _item(m: Makanan, gram: float, kategori: str) -> ItemMakan:
    gram = max(GRAM_MIN, min(GRAM_MAX, gram))
    return ItemMakan(nama=_bersih(m.nama), kategori=kategori, gram=round(gram),
                     kalori=round(m.kalori * gram / 100.0))

def susun_mealplan(daftar: list[Makanan], target: NutritionTarget,
                   alergi: list[str] | None = None,
                   benih: int | None = None) -> MealPlan | None:
    acak = random.Random(benih)
    alergi_set = {a.strip().lower() for a in (alergi or [])}
    src = [m for m in daftar if m.sumber == "tkpi"] or daftar

    pokok = _kandidat(src, "pokok", alergi_set)
    hewani = _kandidat(src, "protein_hewani", alergi_set)
    nabati = _kandidat(src, "protein_nabati", alergi_set)
    sayur = _kandidat(src, "sayur", alergi_set)
    buah = _kandidat(src, "buah", alergi_set)
    if not (pokok and (hewani or nabati) and sayur and buah):
        return None

    kolam_hewani = _kolam(hewani or nabati, "protein_hewani")
    kolam_nabati = _kolam(nabati or hewani, "protein_nabati")
    kolam_pokok = _kolam(pokok, "pokok")
    protein_hari = [
        _ambil(acak, kolam_hewani, 2),
        _ambil(acak, kolam_nabati, 1),
    ]
    urut_protein = [protein_hari[0][0], protein_hari[1][0], protein_hari[0][1]]
    urut_sayur = _ambil(acak, _kolam(sayur, "sayur"), 3)
    urut_buah = _ambil(acak, _kolam(buah, "buah"), 2)

    slots, i_utama, i_snack = [], 0, 0
    for nama, persen, jenis in SLOT:
        budget = target.target_kalori * persen
        if jenis == "utama":
            prot = urut_protein[i_utama]
            syr = urut_sayur[i_utama]
            kat_prot = "protein_hewani" if prot in hewani else "protein_nabati"
            sisa = budget - prot.kalori - syr.kalori
            pkk = _pokok_pas(acak, kolam_pokok, sisa)
            g_pokok = sisa / (pkk.kalori / 100.0) if pkk.kalori else 100.0
            items = [_item(pkk, g_pokok, "pokok"),
                     _item(prot, 100.0, kat_prot),
                     _item(syr, 100.0, "sayur")]
            i_utama += 1
        else:
            b = urut_buah[i_snack]
            g = budget / (b.kalori / 100.0) if b.kalori else 100.0
            items = [_item(b, g, "buah")]
            i_snack += 1
        slots.append(SlotMakan(nama=nama, target_kalori=round(budget),
                               items=items, total_kalori=sum(it.kalori for it in items)))

    return MealPlan(slots=slots, total_kalori=sum(s.total_kalori for s in slots),
                    target_kalori=target.target_kalori)
