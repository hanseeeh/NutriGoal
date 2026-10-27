# Protokol Sesi Evaluasi

Panduan menjalankan satu sesi uji dengan satu peserta, supaya tiap sesi
berjalan sama dan datanya bisa dibandingkan.

---

## A. Sebelum sesi dimulai

Jalankan berurutan. **Jangan lewati langkah 2** — ini pelajaran mahal dari
UAT 27 Oktober 2026, ketika seluruh pengujian berjalan dengan Ollama mati
tanpa ada yang menyadarinya, sehingga semua balasan berasal dari template
dan jalur LLM sama sekali tak teruji.

**1. Nyalakan layanan**

```bash
ollama serve
```

```bash
python -m uvicorn app.api.main:app --port 8000
```

```bash
cd frontend && npm run dev
```

**2. Pastikan LLM benar-benar hidup**

Buka `http://127.0.0.1:8000/api/health`. Yang harus terlihat:

```json
{ "db": true, "matcher": true,
  "llm": { "provider": "ollama", "hidup": true } }
```

- `"hidup": false` → Ollama mati. **Berhenti, perbaiki dulu.**
- `"hidup": null` → LLM belum pernah dipanggil sejak backend menyala.
  Kirim satu pesan uji lewat aplikasi, lalu periksa ulang.
- `"provider": "gemini"` → percakapan akan dikirim ke Google. Ini
  bertentangan dengan janji privasi pada lembar persetujuan.

**3. Serahkan dan tandatangani lembar persetujuan**

Penelitian ini mengumpulkan data kesehatan: usia, tinggi, berat, alergi,
catatan makan, dan seluruh isi percakapan. Siapkan lembar persetujuan sesuai
ketentuan kampusmu, dan **jangan mulai mengambil data sebelum ditandatangani** —
data yang terlanjur diambil tanpa persetujuan umumnya tidak bisa dipakai.

**4. Siapkan akun peserta**

Peserta mendaftar sendiri dengan emailnya. Bila memakai ulang akun dari sesi
sebelumnya, bersihkan dulu:

```bash
python scripts\reset_peserta.py --email peserta@contoh.com
```

Tanpa `--hapus` perintah di atas hanya menampilkan pratinjau. Tambahkan
`--hapus` bila isinya sudah benar, dan `--profil` bila ingin peserta
melewati onboarding lagi.

---

## B. Tugas untuk peserta

Berikan satu per satu, **tanpa memberi tahu kalimat persisnya** — biarkan
peserta menyusun kalimatnya sendiri. Justru di situ letak datanya: kosakata
yang tidak terbayangkan saat membuat data latih.

Catat untuk tiap tugas: **selesai / selesai dengan bantuan / gagal**, dan
lama waktunya.

| # | Tugas | Dianggap selesai bila |
|---|---|---|
| 1 | Daftar akun dan isi data dirimu | Sampai ke ruang percakapan |
| 2 | Laporkan apa yang kamu makan tadi pagi | Kalori tercatat di panel kanan |
| 3 | Laporkan olahraga yang kamu lakukan belakangan ini | Kalori keluar bertambah |
| 4 | Batalkan catatan terakhirmu | Angka kembali seperti semula |
| 5 | Cari tahu berapa sisa jatah kalorimu | Peserta menyebut angkanya |
| 6 | Minta sistem menyusunkan menu sehari | Muncul 3 makan + 2 snack |
| 7 | Lihat catatanmu pada tanggal sebelumnya | Halaman Riwayat terbuka pada tanggal itu |

Bila peserta tersangkut lebih dari **2 menit**, bantu seperlunya dan catat
sebagai "selesai dengan bantuan". Kalimat yang membuatnya tersangkut adalah
data paling berharga dari sesi itu — catat apa adanya.

---

## C. Setelah sesi

**1. Kuesioner SUS** — lihat bagian E.

**2. Pertanyaan terbuka** (rekam atau catat):

- Bagian mana yang paling membingungkan?
- Adakah balasan yang terasa salah atau tidak masuk akal?
- Apakah kamu akan memakainya lagi? Kenapa?

**3. Cadangkan data**

```bash
python scripts\cadangkan_data.py
```

Lakukan **setiap selesai sesi**, bukan di akhir semua sesi.

---

## D. Setelah seluruh sesi selesai

**1. Kumpulkan ujaran nyata peserta**

```bash
python scripts\ekspor_ujaran.py
```

Label kolom `intent` pada `data/nlu/ujaran_nyata.jsonl` secara manual.

> Kalau bisa, minta **dua orang** melabeli secara terpisah lalu hitung
> tingkat kesepakatannya (Cohen's kappa). Label dari satu orang saja mudah
> dipertanyakan penguji.

**2. Ukur akurasi pada ujaran nyata**

```bash
python scripts\eval_nlu.py --uji data/nlu/ujaran_nyata.jsonl
```

**3. Jalankan evaluasi dan SIMPAN hasilnya**

Angka yang hanya tercetak di layar sama saja dengan tidak ada: begitu kode
berubah, tak ada pembanding, dan angka di naskah tak bisa ditelusuri balik.
Alihkan keluarannya ke berkas bertanggal:

```bash
venv\Scripts\python scripts\eval_nlu.py > data\eval\nlu_2026-11-01.txt
```

Lakukan hal yang sama untuk `eval_ner.py`, `eval_matcher.py`, dan
`eval_llm.py`. Contoh hasil ada di `data/eval/`.

**4. Laporkan dua angka berdampingan**

| Test set | Akurasi intent |
|---|---|
| Sintetis (pecahan dari data latih) | ... |
| Ujaran nyata peserta | ... |

Selisihnya adalah **temuan**, bukan kegagalan. Data latih ditulis tangan,
dan test set sintetis berasal dari berkas yang sama — jadi angka sintetis
mengukur seberapa baik model menirukan cara penulisnya menulis, bukan
seberapa baik sistem memahami pengguna. Contoh nyatanya: kata "mealplan"
nol kali muncul di data latih, dan tak satu pun skrip evaluasi bisa
menangkap celah itu, sementara akurasi sintetis menunjukkan 1.000.

---

## E. Kuesioner SUS (System Usability Scale)

Instrumen baku, 10 pernyataan, skala 1 (sangat tidak setuju) sampai
5 (sangat setuju). Rujukan: Brooke, J. (1996), *SUS: A quick and dirty
usability scale*.

Peserta **harus menjawab semua nomor**, dan dijawab spontan tanpa lama
berpikir.

| # | Pernyataan |
|---|---|
| 1 | Saya rasa saya akan sering memakai sistem ini |
| 2 | Saya merasa sistem ini terlalu rumit |
| 3 | Saya rasa sistem ini mudah dipakai |
| 4 | Saya rasa saya butuh bantuan orang teknis untuk bisa memakai sistem ini |
| 5 | Saya rasa berbagai fungsi dalam sistem ini menyatu dengan baik |
| 6 | Saya rasa ada terlalu banyak hal yang tidak konsisten dalam sistem ini |
| 7 | Saya membayangkan kebanyakan orang akan cepat bisa memakai sistem ini |
| 8 | Saya merasa sistem ini merepotkan untuk dipakai |
| 9 | Saya merasa percaya diri saat memakai sistem ini |
| 10 | Saya perlu belajar banyak hal dulu sebelum bisa memakai sistem ini |

### Cara menghitung

Nomor **ganjil**: nilai − 1. Nomor **genap**: 5 − nilai. Jumlahkan kedua
kelompok, lalu kali 2,5. Hasilnya 0–100 (**bukan persen**).

Arahnya mudah terbalik, dan satu kekeliruan merusak semua angka di naskah.
Di Excel, dengan jawaban di kolom B sampai K:

```
=(SUM(B1-1;D1-1;F1-1;H1-1;J1-1)+SUM(5-C1;5-E1;5-G1;5-I1;5-K1))*2,5
```

Periksa rumusmu dengan dua kasus ujung: jawaban `5 1 5 1 5 1 5 1 5 1` harus
menghasilkan **100**, dan `1 5 1 5 1 5 1 5 1 5` harus menghasilkan **0**.

### Tafsiran kasar

| Skor | Makna |
|---|---|
| < 50 | Buruk |
| 50–68 | Di bawah rata-rata |
| ≈ 68 | Rata-rata |
| 69–80 | Baik |
| > 80 | Sangat baik |
