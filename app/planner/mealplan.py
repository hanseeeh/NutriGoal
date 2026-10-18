# Meal Plan Gizi Seimbang
# Sarapan 25%, Snack Pagi 10%, Makan Siang 30%, Snack Sore 10%, Makan Malam 25%
# Bahan dipilih dari DB via kolom `kategori` (bukan whitelist hardcoded).

from __future__ import annotations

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

# Bentuk yang TAK layak direkomendasikan: olahan, lemak/minyak, permen/manisan,
_TAK_LAYAK = re.compile(r"\b(?:%s)\b" % "|".join((
    "goreng", "keripik", "kerupuk", "krupuk", "stik", "krispi", "balado", "rendang",
    "mentah", "kering", "instan", "bubuk", "tepung",
    "minyak", "lemak", "mentega", "margarin", "santan",
    "dodol", "sirup", "gula", "permen", "manisan", "sale", "ledre", "lempog",
    "getuk", "enting", "selai", "kue", "wafer", "biskuit", "cokelat", "coklat",
    "saos", "saus", "sambal", "petis", "terasi", "kecap", "bumbu",
    "bakso", "sosis", "nugget", "abon", "dendeng", "kornet", "ampas",
)))

# Kondisi TRUE
def layak(nama: str) -> bool:
    return not _TAK_LAYAK.search(nama)

# General Food Recommendation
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

# Masakan Olahan Daerah
PREP = ("pepes", "woku", "pelecing", "rica", "tumis", "oseng", "mostarda",
        "gulai", "semur", "opor", "pindang", "gudeg", "botok", "buntil")

def _olahan(nama: str) -> int:
    return 1 if any(p in nama for p in PREP) else 0

def _bersih(nama: str) -> str:
    return nama.split(",")[0].strip()

# Bentuk sajian: bahan mentah diutamakan (porsinya lebih terkontrol daripada
# hidangan jadi). Kolom 'bentuk' OPSIONAL — bila CSV belum memilikinya semua
# entri bernilai sama, sehingga urutan tidak berubah dari perilaku lama.
def _bentuk(m: Makanan) -> int:
    return 0 if getattr(m, "bentuk", "") == "bahan" else 1

# Kelompok Makanan Sehat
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
                   alergi: list[str] | None = None) -> MealPlan | None:
    alergi_set = {a.strip().lower() for a in (alergi or [])}
    src = [m for m in daftar if m.sumber == "tkpi"] or daftar

    pokok = _kandidat(src, "pokok", alergi_set)
    hewani = _kandidat(src, "protein_hewani", alergi_set)
    nabati = _kandidat(src, "protein_nabati", alergi_set)
    sayur = _kandidat(src, "sayur", alergi_set)
    buah = _kandidat(src, "buah", alergi_set)
    if not (pokok and (hewani or nabati) and sayur and buah):
        return None

    protein_hari = [hewani or nabati, nabati or hewani, hewani or nabati]
    slots, i_utama = [], 0
    for nama, persen, jenis in SLOT:
        budget = target.target_kalori * persen
        if jenis == "utama":
            pkk = pokok[0]
            plist = protein_hari[i_utama]
            prot = plist[i_utama % len(plist)]
            syr = sayur[i_utama % len(sayur)]
            kat_prot = "protein_hewani" if prot in hewani else "protein_nabati"
            sisa = budget - prot.kalori - syr.kalori
            g_pokok = sisa / (pkk.kalori / 100.0) if pkk.kalori else 100.0
            items = [_item(pkk, g_pokok, "pokok"),
                     _item(prot, 100.0, kat_prot),
                     _item(syr, 100.0, "sayur")]
            i_utama += 1
        else:
            b = buah[len(slots) % len(buah)]
            g = budget / (b.kalori / 100.0) if b.kalori else 100.0
            items = [_item(b, g, "buah")]
        slots.append(SlotMakan(nama=nama, target_kalori=round(budget),
                               items=items, total_kalori=sum(it.kalori for it in items)))

    return MealPlan(slots=slots, total_kalori=sum(s.total_kalori for s in slots),
                    target_kalori=target.target_kalori)