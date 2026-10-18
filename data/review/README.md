# data/review — Berkas Pemeriksaan Kategori

Folder ini **bukan data produksi**. Program tidak membaca apa pun dari sini.
Isinya hasil `scripts/recat.py` dan `scripts/audit.py` untuk diperiksa manusia
(ahli gizi / penguji) sebelum perubahan diberlakukan ke `data/processed/`.

## Dua kolom, dua dimensi

Kategorisasi dipisah menjadi dua kolom karena mencampurnya membuat modul
rencana makan kehilangan informasi yang dibutuhkan:

| Kolom | Isi | Dipakai untuk |
|---|---|---|
| `kategori` | **peran gizi**: pokok, protein_hewani, protein_nabati, sayur, buah, minuman, kudapan, bumbu_pelengkap, makanan_siap_saji, lain | **modul rencana makan** — menentukan sumber karbo/protein/sayur tiap waktu makan |
| `bentuk` | **bentuk sajian**: bahan, hidangan, produk_kemasan | ketelusuran & audit; bisa dipakai memilih bahan mentah lebih dulu |

Contoh:

| nama | kategori (peran) | bentuk |
|---|---|---|
| `rendang sapi, masakan` | protein_hewani | hidangan |
| `daging sapi, segar` | protein_hewani | bahan |
| `gulai nangka` | sayur | hidangan |
| `nangka masak, segar` | buah | bahan |
| `bamboe bumbu rawon` | bumbu_pelengkap | produk_kemasan |

## Urutan penentuan

```
PRODUK KEMASAN  >  NAMA HIDANGAN  >  NAMA BAHAN
```

1. **Produk kemasan menang duluan** — `bamboe bumbu rawon` adalah produk bumbu,
   bukan hidangan rawon.
2. **Nama hidangan menang atas nama bahan** — `gulai nangka` adalah hidangan,
   bukan buah; `soto betawi kuah susu` bukan minuman.
3. **Peran gizi** lalu ditentukan dari bahan utama pada nama, berlaku untuk
   hidangan maupun bahan mentah — sehingga `rendang sapi` tetap terbaca sebagai
   lauk oleh modul rencana makan.
4. Buah yang **dimasak sebagai sayur** (nangka muda, jantung pisang) diberi
   peran `sayur` bila bentuknya hidangan.

## Berkas

| Berkas | Isi | Dipakai untuk |
|---|---|---|
| `food_db_recat.csv` | 3188 entri + kolom `kategori_asal` & `bentuk` | **usulan** pengganti `food_db.csv` (belum aktif) |
| `review_kategori.csv` | baris yang kategorinya berubah, ada kolom `fase` | diisi ahli gizi: `setuju`, `usulan_perbaikan` |
| `sampel_periksa.csv` | 30 acak per kategori (seed 42) | uji petik ketepatan |
| `ringkasan_kategori.csv` | jumlah & persen tiap kategori sebelum–sesudah | lampiran tabel skripsi |

Kolom `fase` pada `review_kategori.csv`:
- `1-lain` — mengisi entri yang dulu berkategori `lain`
- `2-hidangan/produk` — membetulkan hidangan/produk yang salah masuk kategori bahan

## Alur kerja

```
data/processed/food_db.csv   (produksi, TIDAK ditimpa)
        |  scripts/recat.py
        v
data/review/food_db_recat.csv  (usulan)
        |  scripts/audit.py  -> sampel_periksa.csv
        v
  diperiksa ahli gizi (isi kolom setuju / usulan_perbaikan)
        |
        v
  perbaiki aturan di recat.py, jalankan ulang
        |
        v
  bila disetujui -> barulah menggantikan data/processed/food_db.csv
```

## Catatan

- Seed acak **42** (tetap), supaya sampel bisa diulang dan dilaporkan.
- Pencocokan memakai batas kata (`\b`), bukan substring, supaya
  "kacang panjang" tidak tertangkap aturan kacang-kacangan.
- Nama tak dikenali (mis. "kadada katembe") dibiarkan `lain` — lebih baik
  jujur tak terkategori daripada salah kategori.
- Nilai gizi, porsi, sumber, dan alergen **tidak pernah diubah**.
