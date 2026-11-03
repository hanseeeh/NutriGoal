
from __future__ import annotations

import random
import re

from app.core.models import ItemMakan, Makanan, MealPlan, NutritionTarget, SlotMakan

SLOT = [
    ("Sarapan", 0.30, "utama"),
    ("Makan siang", 0.40, "utama"),
    ("Snack", 0.10, "snack"),
    ("Makan malam", 0.20, "utama"),
]

JUMLAH_UTAMA = sum(1 for _, _, jenis in SLOT if jenis == "utama")
JUMLAH_SNACK = len(SLOT) - JUMLAH_UTAMA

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


# Saringan kelayakan menu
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

# Daftar kurasi bahan sehari-hari
PILIHAN_UMUM = {
    "pokok": ("nasi", "nasi tim", "kentang", "jagung muda", "ubi jalar manis",
              "roti putih"),
    "protein_hewani": ("ayam", "telur ayam ras", "telur ayam kampung", "ikan mas",
                       "ikan kakap", "ikan bandeng", "ikan tongkol", "ikan oci",
                       "udang"),
    "protein_nabati": ("tempe pasar", "tempe kedelai murni", "tahu", "tahu telur",
                       "kacang hijau", "kacang merah", "kacang tanah rebus dg kulit"),
    "sayur": ("bayam", "kangkung", "wortel", "buncis", "sawi", "kacang panjang",
              "labu siam", "terong"),
    "buah": ("apel", "semangka", "melon", "nanas", "mangga", "alpukat", "jambu air",
             "jambu biji", "pisang mas", "pisang ambon", "jeruk manis"),
}

UKURAN_KOLAM = 8

_SEMUA_KURASI = frozenset(n for grup in PILIHAN_UMUM.values() for n in grup)

_BAGIAN_TAK_LAZIM = re.compile(r"\b(?:%s)\b" % "|".join((
    "darah", "dideh", "otak", "limpa", "pankreas", "ginjal", "paru", "usus",
    "babat", "empedu", "sumsum", "torpedo", "jeroan", "iso", "ceker",
    "liver", "daleman", "hati", "ampela", "rempela", "kikil", "lidah",
    "gajih", "jerohan",
)))

_DERAU_OCR = re.compile(r"\d")


def dikurasi(nama: str) -> bool:
    """True bila bahan ada di daftar kurasi dan bebas derau OCR serta jeroan."""
    if _DERAU_OCR.search(nama) or _BAGIAN_TAK_LAZIM.search(nama):
        return False
    return _bersih(nama) in _SEMUA_KURASI


def _kolam(kand: list[Makanan], kel: str) -> list[Makanan]:
    """Pilihan harian diambil dari bahan sehari-hari yang dikurasi. Peringkat
    teratas hasil sortir masih memuat bahan tak lazim (mis. telur penyu) karena
    kategorisasi otomatis belum divalidasi ahli gizi, jadi tidak dipakai mentah."""
    umum = PILIHAN_UMUM.get(kel, ())
    terkurasi = [m for m in kand if _bersih(m.nama) in umum and dikurasi(m.nama)]
    return _tanpa_nama_kembar(terkurasi or kand[:UKURAN_KOLAM])


def _tanpa_nama_kembar(kolam: list[Makanan]) -> list[Makanan]:
    """Satu bahan bisa punya beberapa baris di basis data, mis. dua entri
    `bayam` dengan kalori berbeda. Tanpa penyaringan ini satu menu harian bisa
    memuat bayam dua kali dengan angka yang tidak sama."""
    unik: dict[str, Makanan] = {}
    for m in kolam:
        unik.setdefault(_bersih(m.nama), m)
    return list(unik.values())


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


# Penyusunan menu
def _kandidat(daftar: list[Makanan], kel: str, alergi: set[str]) -> list[Makanan]:
    kand = [m for m in daftar if m.kategori == kel and layak(m.nama)
            and not any(a in m.nama for a in alergi)]
    kand.sort(key=lambda m: (_bentuk(m), _umum(m.nama), _olahan(m.nama),
                             m.nama.count(","), len(m.nama)))
    return kand

def _item_mentah(nama: str, kalori_per_100: float, gram: float,
                 kategori: str) -> ItemMakan:
    gram = max(GRAM_MIN, min(GRAM_MAX, gram))
    return ItemMakan(nama=nama, kategori=kategori, gram=round(gram),
                     kalori=round(kalori_per_100 * gram / 100.0))

def _item(m: Makanan, gram: float, kategori: str) -> ItemMakan:
    return _item_mentah(_bersih(m.nama), m.kalori, gram, kategori)

# Titik masuk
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
    pakai_hewani = _ambil(acak, kolam_hewani, (JUMLAH_UTAMA + 1) // 2)
    pakai_nabati = _ambil(acak, kolam_nabati, JUMLAH_UTAMA // 2)
    urut_protein = []
    for i in range(JUMLAH_UTAMA):
        sumber_protein = pakai_hewani if i % 2 == 0 else pakai_nabati
        urut_protein.append(sumber_protein[i // 2])
    urut_sayur = _ambil(acak, _kolam(sayur, "sayur"), JUMLAH_UTAMA)
    kolam_buah = _kolam(buah, "buah")
    urut_buah = _ambil(acak, kolam_buah, JUMLAH_SNACK)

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
            if not b.kalori or b.kalori * GRAM_MAX / 100.0 < budget:
                b = _pokok_pas(acak, kolam_buah, budget)
            g = budget / (b.kalori / 100.0) if b.kalori else 100.0
            items = [_item(b, g, "buah")]
            i_snack += 1
        slots.append(SlotMakan(nama=nama, target_kalori=round(budget),
                               items=items, total_kalori=sum(it.kalori for it in items)))

    return MealPlan(slots=slots, total_kalori=sum(s.total_kalori for s in slots),
                    target_kalori=target.target_kalori)


NAMA_SLOT_SISA = "Sisa jatah"
KALORI_SISA_MIN = 100.0


def menu_sisa(daftar: list[Makanan], sisa_kkal: float,
              alergi: list[str] | None = None,
              benih: int | None = None) -> SlotMakan | None:
    """Satu set makanan untuk menutup sisa jatah hari itu.

    Dipakai saat pengguna sudah makan sebagian dan bertanya apa lagi yang bisa
    dimakan; menu sehari penuh tidak menjawab itu karena jatahnya sudah
    terpakai sebagian.
    """
    if sisa_kkal < KALORI_SISA_MIN:
        return None
    acak = random.Random(benih)
    alergi_set = {a.strip().lower() for a in (alergi or [])}
    src = [m for m in daftar if m.sumber == "tkpi"] or daftar

    pokok = _kandidat(src, "pokok", alergi_set)
    hewani = _kandidat(src, "protein_hewani", alergi_set)
    nabati = _kandidat(src, "protein_nabati", alergi_set)
    sayur = _kandidat(src, "sayur", alergi_set)
    if not (pokok and (hewani or nabati) and sayur):
        return None

    sumber_protein = hewani or nabati
    kat_prot = "protein_hewani" if hewani else "protein_nabati"
    prot = acak.choice(_kolam(sumber_protein, kat_prot))
    syr = acak.choice(_kolam(sayur, "sayur"))
    sisa = sisa_kkal - prot.kalori - syr.kalori
    pkk = _pokok_pas(acak, _kolam(pokok, "pokok"), sisa)
    gram = sisa / (pkk.kalori / 100.0) if pkk.kalori else 100.0
    items = [_item(pkk, gram, "pokok"),
             _item(prot, GRAM_LAUK, kat_prot),
             _item(syr, GRAM_LAUK, "sayur")]
    return SlotMakan(nama=NAMA_SLOT_SISA, target_kalori=round(sisa_kkal),
                     items=items, total_kalori=sum(it.kalori for it in items))


# Revisi menu per komponen
KATEGORI_MENU = ("pokok", "protein_hewani", "protein_nabati", "sayur", "buah")

PERAN = {
    "pokok": ("pokok",),
    "protein_hewani": ("protein_hewani", "protein_nabati"),
    "protein_nabati": ("protein_hewani", "protein_nabati"),
    "sayur": ("sayur",),
    "buah": ("buah",),
}

GRAM_LAUK = 100.0


def nama_menu(m: Makanan) -> str:
    return _bersih(m.nama)


def kolam_kategori(daftar: list[Makanan], kategori: str,
                   alergi: list[str] | None = None) -> list[Makanan]:
    src = [m for m in daftar if m.sumber == "tkpi"] or daftar
    kand = _kandidat(src, kategori, {a.strip().lower() for a in (alergi or [])})
    return _kolam(kand, kategori) if kand else []


def kolam_peran(daftar: list[Makanan], kategori: str,
                alergi: list[str] | None = None) -> list[Makanan]:
    kolam: list[Makanan] = []
    for kel in PERAN.get(kategori, (kategori,)):
        kolam.extend(kolam_kategori(daftar, kel, alergi))
    return kolam


def cari_di_kolam(nama: str, kolam: list[Makanan]) -> Makanan | None:
    q = " ".join(str(nama).lower().split())
    if not q:
        return None
    for m in kolam:
        if nama_menu(m).lower() == q:
            return m
    cocok = [m for m in kolam if q in nama_menu(m).lower()]
    return min(cocok, key=lambda m: len(m.nama)) if cocok else None


def _unik(kolam: list[Makanan], hindari: set[str]) -> dict[str, Makanan]:
    unik: dict[str, Makanan] = {}
    for m in kolam:
        n = nama_menu(m).lower()
        if n not in hindari and n not in unik:
            unik[n] = m
    return unik


def pilihan_lain(kolam: list[Makanan], hindari: set[str], maks: int = 5) -> list[str]:
    return [nama_menu(m) for m in _unik(kolam, hindari).values()][:maks]


def pokok_sanggup(kolam: list[Makanan], sisa: float) -> list[Makanan]:
    return [m for m in kolam if m.kalori and m.kalori * GRAM_MAX / 100.0 >= sisa]


def pengganti_otomatis(kolam: list[Makanan], hindari: set[str],
                       benih: int | None = None) -> Makanan | None:
    unik = _unik(kolam, hindari)
    return random.Random(benih).choice(list(unik.values())) if unik else None


def _per_100(it: ItemMakan) -> float:
    return it.kalori / it.gram * 100.0 if it.gram else 0.0


def _slot_dihitung_ulang(slot: SlotMakan, items: list[ItemMakan]) -> SlotMakan:
    i = next((i for i, it in enumerate(items) if it.kategori == "pokok"), None)
    if i is not None:
        per100 = _per_100(items[i])
        if per100:
            sisa = slot.target_kalori - sum(it.kalori for j, it in enumerate(items)
                                            if j != i)
            items[i] = _item_mentah(items[i].nama, per100,
                                    sisa / (per100 / 100.0), "pokok")
    return SlotMakan(nama=slot.nama, target_kalori=slot.target_kalori, items=items,
                     total_kalori=sum(it.kalori for it in items))


JUMLAH_OPSI = 3

KATEGORI_BUDGET = ("pokok", "buah")


def opsi_slot(daftar: list[Makanan], slot: SlotMakan,
              alergi: list[str] | None = None,
              maks: int = JUMLAH_OPSI) -> list[tuple[str, list[ItemMakan]]]:
    """Pilihan sepadan untuk tiap komponen satu waktu makan. Komponen yang
    porsinya mengejar jatah kalori (pokok, buah) ditawarkan pada kalori yang
    sama dengan gram berbeda; lauk dan sayur tetap pada porsi 100 g."""
    grup = []
    for it in slot.items:
        kolam = kolam_kategori(daftar, it.kategori, alergi)
        pilihan, sudah = [it], {it.nama.lower()}
        for longgar in (False, True):
            for m in kolam:
                if len(pilihan) >= maks:
                    break
                nama = nama_menu(m)
                if nama.lower() in sudah or not m.kalori:
                    continue
                if it.kategori in KATEGORI_BUDGET:
                    gram = it.kalori / (m.kalori / 100.0)
                    if not longgar and not GRAM_MIN <= gram <= GRAM_MAX:
                        continue
                else:
                    gram = GRAM_LAUK
                sudah.add(nama.lower())
                pilihan.append(_item(m, gram, it.kategori))
            if len(pilihan) >= maks or it.kategori not in KATEGORI_BUDGET:
                break
        grup.append((it.kategori, pilihan))
    return grup


def ganti_item(mp: MealPlan, i_slot: int, i_item: int, baru: Makanan) -> MealPlan:
    slot = mp.slots[i_slot]
    lama = slot.items[i_item]
    items = list(slot.items)
    if lama.kategori in ("pokok", "buah"):
        budget = slot.target_kalori - sum(it.kalori for j, it in enumerate(items)
                                          if j != i_item)
        gram = budget / (baru.kalori / 100.0) if baru.kalori else GRAM_LAUK
    else:
        gram = GRAM_LAUK
    items[i_item] = _item(baru, gram, baru.kategori)
    slots = list(mp.slots)
    slots[i_slot] = _slot_dihitung_ulang(slot, items)
    return MealPlan(slots=slots, total_kalori=sum(s.total_kalori for s in slots),
                    target_kalori=mp.target_kalori)
