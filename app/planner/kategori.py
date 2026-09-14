# Klasifikasi Makanan untuk kelompok Gizi Seimbang

from __future__ import annotations
from app.core.models import Makanan

_KATA = {
    "buah": [
        "pisang", "apel", "jeruk", "mangga", "semangka", "pepaya", "anggur", "melon",
        "nanas", "nangka", "jambu", "salak", "rambutan", "durian", "alpukat", "stroberi",
        "strawberry", "kiwi", "pir", "pear", "kurma", "manggis", "duku", "lengkeng",
        "kelengkeng", "markisa", "sirsak", "belimbing", "sawo", "kedondong", "buah",
    ],
    "sayur": [
        "bayam", "kangkung", "wortel", "brokoli", "sawi", "kol", "kubis", "buncis",
        "terong", "terung", "labu", "timun", "ketimun", "tomat", "daun", "sayur",
        "capcay", "cap cay", "selada", "kacang panjang", "kembang kol", "jamur", "okra",
        "pare", "rebung", "tauge", "toge", "gambas", "oyong", "genjer",
    ],
    "protein_nabati": [
        "tahu", "tempe", "oncom", "kedelai", "kacang tanah", "kacang merah",
        "kacang hijau", "kacang kedelai",
    ],
    "protein_hewani": [
        "ayam", "daging", "sapi", "kambing", "ikan", "telur", "udang", "cumi", "kerang",
        "teri", "tuna", "tongkol", "lele", "bandeng", "sosis", "hati ", "bakso", "nugget",
        "bebek", "kepiting", "salmon", "sarden", "gurame", "nila", "mujair", "patin",
    ],
    "pokok": [
        "nasi", "beras", "roti", "mie", "mi ", "bihun", "kwetiau", "kentang", "jagung",
        "ubi", "singkong", "sagu", "pasta", "spageti", "spaghetti", "makaroni", "lontong",
        "ketupat", "bubur", "sereal", "gandum", "terigu", "oat", "ketan", "talas",
        "sorgum", "cantel", "jali", "jawawut", "misoa", "soun", "tepung", "havermut",
    ],
}

_URUT = ["buah", "sayur", "protein_nabati", "protein_hewani", "pokok"]


def kategori_makanan(nama: str) -> str:
    n = f" {nama.lower()} "
    for kel in _URUT:
        for kata in _KATA[kel]:
            if f" {kata}" in n or kata in nama.lower():
                return kel
    return "lain"

#Pengelompokan Makanan per kategori Gizi Seimbang
def kelompokkan(daftar: list[Makanan]) -> dict[str, list[Makanan]]:
    hasil: dict[str, list[Makanan]] = {k: [] for k in (*_URUT, "pokok", "lain")}
    for m in daftar:
        hasil.setdefault(kategori_makanan(m.nama), []).append(m)
    return hasil