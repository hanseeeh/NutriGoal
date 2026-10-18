"""Perbaikan kategorisasi food_db.csv — DUA KOLOM, dua dimensi terpisah.

Masalah pada versi sebelumnya: "hidangan_olahan"/"hidangan_berkuah" benar
sebagai label BENTUK, tetapi menghapus informasi PERAN GIZI yang justru
dibutuhkan modul rencana makan ("rendang sapi" jadi tak dikenali sebagai lauk).

Karena itu dua dimensi dipisah ke dua kolom:

    kategori  -> PERAN GIZI     : dipakai planner (pokok/protein/sayur/buah/...)
    bentuk    -> BENTUK SAJIAN  : bahan | hidangan | produk_kemasan

Contoh hasil:
    rendang sapi          kategori=protein_hewani  bentuk=hidangan
    daging sapi, segar    kategori=protein_hewani  bentuk=bahan
    gulai nangka          kategori=sayur           bentuk=hidangan   (bukan buah)
    soto betawi kuah susu kategori=protein_hewani  bentuk=hidangan   (bukan minuman)
    bamboe bumbu rawon    kategori=bumbu_pelengkap bentuk=produk_kemasan

Urutan penentuan:
  1. BENTUK dulu. Produk kemasan menang atas nama hidangan ("bamboe bumbu
     rawon" = produk, bukan hidangan rawon). Nama hidangan menang atas
     nama bahan.
  2. PERAN GIZI ditentukan dari bahan utama pada nama — berlaku untuk
     hidangan MAUPUN bahan mentah, sehingga planner tetap bisa memakainya.
  3. Buah yang dimasak sebagai sayur (nangka muda, jantung pisang) diberi
     peran "sayur" bila bentuknya hidangan. Ini akar keluhan "gulai nangka
     masuk buah".

Aturan teknis: pencocokan kata utuh (\\b), tanpa kata terlalu umum berdiri
sendiri, nama tak dikenali dibiarkan "lain", nilai gizi tak pernah diubah.

Keluaran ke data/review/. food_db.csv TIDAK ditimpa.
Jalankan: python scripts\\recat.py
"""

from __future__ import annotations

import csv
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data/processed/food_db.csv"
REVIEW_DIR = ROOT / "data/review"
OUT_DB = REVIEW_DIR / "food_db_recat.csv"
OUT_REVIEW = REVIEW_DIR / "review_kategori.csv"
OUT_RINGKAS = REVIEW_DIR / "ringkasan_kategori.csv"

BAHAN_KAT = {"buah", "sayur", "pokok", "protein_hewani", "protein_nabati"}


def rx(pola: list[str]) -> re.Pattern:
    return re.compile(r"\b(?:" + "|".join(pola) + r")\b")


# ===========================================================================
# DIMENSI 1 — BENTUK SAJIAN
# ===========================================================================

# Produk kemasan: MENANG atas nama hidangan. Penandanya kata produk yang
# hampir pasti produk (bukan sekadar bahan), atau merek. Tiap pola langsung
# menentukan kategori produknya.
PRODUK: list[tuple[str, re.Pattern]] = [
    ("bumbu_pelengkap", rx([
        r"bumbu", r"kecap", r"penyedap", r"kaldu", r"royco", r"masako",
        r"bamboe", r"saori", r"kokita", r"maggi", r"bango", r"sasa",
        r"magic lezat", r"selera pedas", r"terasi", r"petis", r"kewpie",
        r"mayonnaise", r"mayones", r"margarin", r"margarine", r"mentega",
    ])),
    ("makanan_siap_saji", rx([
        r"indomie", r"mie sedaap", r"mi sedaap", r"sarimi", r"supermi",
        r"pop mie", r"mi instan", r"mie instan", r"cup mi", r"mi abc",
        r"lemonilo", r"mie gelas",
        r"kfc", r"mcdonald", r"mcd", r"burger", r"pizza", r"subway",
        r"hokben", r"hoka hoka", r"carl's jr", r"carls jr", r"wendy",
        r"dunkin", r"a&w", r"texas chicken", r"popeyes", r"outback",
        r"dairy queen", r"cold stone", r"breadtalk", r"saladstop",
        r"yoshinoya", r"sandwich", r"fried chicken", r"french fries",
        r"hot dog", r"taco", r"karaage",
    ])),
    ("kudapan", rx([
        r"wafer", r"biskuit", r"biscuit", r"keripik", r"kerupuk", r"krupuk",
        r"emping", r"permen", r"es krim", r"ice cream", r"eskrim",
        r"coklat batang", r"milk chocolate", r"dark chocolate",
        r"white chocolate", r"rempeyek", r"peyek", r"kwaci", r"snack",
        r"silverqueen", r"hershey", r"toblerone", r"cadbury", r"oreo",
        r"khong guan", r"chitato", r"malkist", r"nabati", r"chiki",
        r"agar-agar", r"agar agar", r"coco pops",
    ])),
    ("minuman", rx([
        r"nutrisari", r"starbucks", r"chatime", r"frisian flag", r"sosro",
        r"pocari", r"isotonik", r"ice blended", r"cola", r"sprite",
        r"fanta", r"adem sari", r"nutri boost", r"you c1000", r"c1000",
        r"ultramilk", r"ultra milk", r"teh botol", r"teh kotak",
        r"good day", r"indocafe", r"milo", r"ovaltine", r"dancow",
    ])),
]

# Nama hidangan: menang atas nama bahan (tapi kalah dari produk di atas).
HIDANGAN = rx([
    # berkuah
    r"soto", r"gulai", r"gule", r"sop", r"sup", r"pindang", r"rawon",
    r"opor", r"tongseng", r"coto", r"lodeh", r"mangut", r"kuah", r"kari",
    r"celimpungan", r"pallubasa", r"tengkleng", r"empal gentong",
    r"sayur asem", r"sayur asam", r"sayur bening", r"bakso",
    # tidak berkuah
    r"rendang", r"balado", r"pepes", r"tumis", r"oseng", r"semur",
    r"botok", r"woku", r"rica", r"kalio", r"pempek", r"garang asem",
    r"gado-gado", r"gado gado", r"pecel", r"karedok", r"urap", r"lotek",
    r"sate", r"dendeng", r"abon", r"otak-otak", r"otak otak", r"siomay",
    r"batagor", r"perkedel", r"bakwan", r"martabak", r"nasi goreng",
    r"mi goreng", r"mie goreng", r"capcay", r"cap cay", r"asam padeh",
    r"masak santan", r"masak padang", r"masak lemak", r"masak kuning",
    r"masak habang", r"masak saus", r"gorengan", r"sayur sop",
    # Metode masak -> menandai makanan SUDAH DIOLAH, bukan bahan mentah.
    # ("ayam bakar", "tahu bacem", "ikan asap" tadinya salah dibaca 'bahan'.)
    r"bakar", r"bacem", r"panggang", r"kukus", r"rebus", r"goreng",
    r"asap", r"sangrai", r"tumis",
    # Hidangan bernama sederhana yang tak memuat kata hidangan di atas.
    r"nasi ayam", r"nasi uduk", r"nasi kuning", r"nasi campur",
    r"nasi liwet", r"nasi kebuli", r"nasi padang", r"nasi rames",
    r"mie ayam", r"mi ayam", r"bubur ayam", r"bubur kacang",
    r"mie bakso", r"mi bakso", r"lontong sayur", r"ketoprak",
    # Cara penyajian khas Indonesia (penanda hidangan, bukan bahan).
    r"geprek", r"kremes", r"penyet", r"dadar", r"cah", r"pais",
    r"gepuk", r"empal", r"bistik", r"sambal goreng", r"acar",
])

# ===========================================================================
# DIMENSI 2 — PERAN GIZI (dipakai planner). Berlaku utk hidangan & bahan.
# Urut prioritas: makanan pokok dulu (nasi/mi = penyumbang karbo utama),
# lalu lauk hewani, lauk nabati, sayur, buah.
# ===========================================================================

# Buah yang dimasak sebagai SAYUR — hanya berlaku bila bentuknya hidangan.
BUAH_SEBAGAI_SAYUR = rx([
    r"nangka", r"jantung pisang", r"pepaya muda", r"pisang muda",
    r"melinjo", r"kluwih", r"labu siam",
])

PERAN: list[tuple[str, re.Pattern]] = [
    ("pokok", rx([
        r"nasi", r"beras", r"mi goreng", r"mie goreng", r"mi ayam",
        r"mie ayam", r"bihun", r"kwetiau", r"kentang", r"jagung", r"ubi",
        r"singkong", r"sagu", r"pasta", r"spageti", r"spaghetti",
        r"makaroni", r"lontong", r"ketupat", r"bubur", r"sereal",
        r"gandum", r"terigu", r"oat", r"ketan", r"talas", r"roti",
        r"sorgum", r"havermut", r"soun", r"misoa", r"tepung",
    ])),
    ("protein_hewani", rx([
        r"ayam", r"daging", r"sapi", r"kambing", r"domba", r"babi",
        r"ikan", r"telur", r"udang", r"cumi", r"kerang", r"teri", r"tuna",
        r"tongkol", r"lele", r"bandeng", r"gurame", r"nila", r"mujair",
        r"patin", r"kakap", r"tenggiri", r"salmon", r"sarden", r"sardine",
        r"bebek", r"itik", r"kepiting", r"rajungan", r"keong", r"belut",
        r"hati", r"ati", r"ampela", r"babat", r"paru", r"jeroan", r"usus",
        r"sosis", r"nugget", r"kornet", r"keju", r"susu", r"yogurt",
        r"yoghurt", r"pindang", r"pempek", r"otak-otak", r"otak otak",
        r"abon", r"dendeng", r"rendang", r"empal", r"iga", r"buntut",
        r"paha", r"dada", r"sayap", r"kulit ayam", r"bakso",
    ])),
    ("protein_nabati", rx([
        r"tahu", r"tempe", r"oncom", r"kedelai", r"kacang tolo",
        r"kacang tunggak", r"kacang gude", r"kacang ercis", r"kacang bogor",
        r"kacang babi", r"kacang merah", r"kacang hijau", r"kacang tanah",
        r"kacang mete", r"kacang almond", r"kacang lebui", r"kacang mekah",
        r"kacang negara", r"kacang endel", r"kacang urei", r"koro",
        r"lamtoro", r"komak", r"wijen", r"kenari", r"kemiri", r"jengkol",
        r"petai", r"pete",
    ])),
    ("sayur", rx([
        r"kacang panjang", r"kembang kol", r"daun bawang", r"daun singkong",
        r"daun pepaya", r"daun kecipir", r"daun melinjo", r"daun katuk",
        r"daun ubi", r"daun labu", r"kecipir", r"leunca", r"lumai",
        r"eceng", r"bawang bombay", r"taoge", r"tauge", r"toge", r"rebung",
        r"oyong", r"gambas", r"pare", r"genjer", r"kangkung", r"terong",
        r"terung", r"buncis", r"selada", r"sawi", r"bayam", r"wortel",
        r"brokoli", r"kol", r"kubis", r"timun", r"ketimun", r"tomat",
        r"jamur", r"labu", r"sayur", r"capcay", r"cap cay", r"okra",
        r"umbut kelapa", r"gado-gado", r"gado gado", r"pecel", r"karedok",
        r"urap", r"lotek",
    ])),
    ("buah", rx([
        r"pisang", r"apel", r"jeruk", r"mangga", r"semangka", r"pepaya",
        r"anggur", r"melon", r"nanas", r"jambu", r"salak", r"rambutan",
        r"durian", r"alpukat", r"stroberi", r"strawberry", r"kiwi", r"pir",
        r"pear", r"kurma", r"manggis", r"duku", r"lengkeng", r"kelengkeng",
        r"markisa", r"sirsak", r"belimbing", r"sawo", r"kedondong",
        r"nangka", r"buah",
    ])),
]

# Minuman & kudapan yang bukan produk bermerek (bentuk = bahan/olahan).
PERAN_LAIN: list[tuple[str, re.Pattern]] = [
    ("minuman", rx([
        r"teh", r"tea", r"kopi", r"coffee", r"coffe", r"latte",
        r"cappuccino", r"mocha", r"mocacino", r"espresso", r"jus", r"juice",
        r"sirup", r"syrup", r"soda", r"minuman", r"drink", r"air mineral",
        r"air kelapa", r"es teh", r"es kopi", r"es cendol", r"es campur",
        r"es buah", r"es kelapa", r"wedang", r"bandrek", r"smoothie",
    ])),
    ("kudapan", rx([
        r"kue", r"bolu", r"wingko", r"bakpia", r"dodol", r"puding",
        r"pudding", r"cake", r"brownies", r"donat", r"pancake", r"apem",
        r"klepon", r"serabi", r"getuk", r"jenang", r"kembang goyang",
        r"renggi", r"coklat", r"cokelat", r"chocolate", r"marie",
        r"lapis legit", r"nastar", r"pastel", r"risol", r"lumpia",
        r"cireng", r"cilok", r"onde-onde", r"onde onde", r"bagea",
        r"nopia", r"enting-enting",
    ])),
    ("bumbu_pelengkap", rx([
        r"sambal", r"sambel", r"saus", r"saos", r"santan", r"cabai",
        r"cabe", r"garam", r"gula pasir", r"gula merah", r"bawang goreng",
    ])),
]


def tentukan_bentuk(teks: str) -> tuple[str, str | None]:
    """-> (bentuk, kategori_produk). kategori_produk hanya utk produk kemasan."""
    for kat, pola in PRODUK:
        if pola.search(teks):
            return "produk_kemasan", kat
    if HIDANGAN.search(teks):
        return "hidangan", None
    return "bahan", None


def tentukan_peran(teks: str, bentuk: str) -> str | None:
    """Peran gizi dari bahan utama pada nama. None bila tak dikenali."""
    # Buah yang dimasak sebagai sayur -> hanya bila hidangan.
    if bentuk == "hidangan" and BUAH_SEBAGAI_SAYUR.search(teks):
        return "sayur"
    for kat, pola in PERAN:
        if pola.search(teks):
            return kat
    for kat, pola in PERAN_LAIN:
        if pola.search(teks):
            return kat
    return None


def persen(n: int, total: int) -> float:
    return round(n / total * 100, 1) if total else 0.0


def main() -> None:
    if not SRC.exists():
        raise SystemExit(f"File tak ada: {SRC}")
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)

    rows = list(csv.DictReader(open(SRC, encoding="utf-8")))
    total = len(rows)
    sebelum = Counter(r["kategori"] for r in rows)

    berubah: list[dict] = []
    n1 = n2 = 0

    for r in rows:
        teks = r["nama"].lower()
        asal = r["kategori"]
        r["kategori_asal"] = asal

        bentuk, kat_produk = tentukan_bentuk(teks)
        r["bentuk"] = bentuk
        baru = kat_produk if kat_produk else tentukan_peran(teks, bentuk)

        if not baru or baru == asal:
            continue

        if asal == "lain":
            fase = "1-lain"                               # isi kategori kosong
        elif asal in BAHAN_KAT and bentuk != "bahan":
            fase = "2-hidangan/produk"                    # salah peran krn bentuk
        else:
            continue                                      # bahan mentah: jangan diutak-atik

        r["kategori"] = baru
        n1 += fase == "1-lain"
        n2 += fase != "1-lain"
        berubah.append({"nama": r["nama"], "kategori_asal": asal,
                        "kategori_baru": baru, "bentuk": bentuk,
                        "fase": fase, "sumber": r["sumber"],
                        "setuju": "", "usulan_perbaikan": ""})

    sesudah = Counter(r["kategori"] for r in rows)
    bentuk_ct = Counter(r["bentuk"] for r in rows)

    with open(OUT_DB, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    with open(OUT_REVIEW, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["nama", "kategori_asal", "kategori_baru",
                                          "bentuk", "fase", "sumber",
                                          "setuju", "usulan_perbaikan"])
        w.writeheader()
        w.writerows(berubah)

    semua = sorted(set(sebelum) | set(sesudah))
    with open(OUT_RINGKAS, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["kategori", "jumlah_sebelum", "persen_sebelum",
                    "jumlah_sesudah", "persen_sesudah", "selisih"])
        for k in semua:
            a, b = sebelum.get(k, 0), sesudah.get(k, 0)
            w.writerow([k, a, persen(a, total), b, persen(b, total), b - a])

    print(f"Total entri                 : {total}")
    print(f"FASE 1 (dari 'lain')        : {n1}")
    print(f"FASE 2 (hidangan/produk)    : {n2}")
    sisa = sesudah.get("lain", 0)
    print(f"Sisa 'lain'                 : {sisa} ({persen(sisa, total)}%)")
    print(f"\n{'kategori (PERAN GIZI)':<24}{'sebelum':>9}{'%':>7}{'sesudah':>10}{'%':>7}")
    print("-" * 57)
    for k in semua:
        a, b = sebelum.get(k, 0), sesudah.get(k, 0)
        print(f"{k:<24}{a:>9}{persen(a, total):>7}{b:>10}{persen(b, total):>7}")
    print(f"\n{'bentuk sajian':<24}{'jumlah':>9}{'%':>7}")
    print("-" * 40)
    for k, v in bentuk_ct.most_common():
        print(f"{k:<24}{v:>9}{persen(v, total):>7}")


if __name__ == "__main__":
    main()
