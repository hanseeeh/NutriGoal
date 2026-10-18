# Setup Supabase — NutriGoal

Langkah yang **harus kamu lakukan sendiri** (butuh akun), lalu sisanya sudah
disiapkan di kode.

## 1. Buat proyek

1. Daftar/masuk ke https://supabase.com
2. **New project** → beri nama (mis. `nutrigoal`), pilih region terdekat
   (Singapore paling dekat dari Indonesia), simpan **database password**.
3. Tunggu proyek selesai dibuat (~2 menit).

## 2. Jalankan skema tabel

1. Buka proyek → menu **SQL Editor** → **New query**
2. Tempel seluruh isi [`schema.sql`](schema.sql) → **Run**
3. Cek menu **Table Editor**: harus muncul 5 tabel —
   `pengguna`, `catatan_makan`, `catatan_olahraga`, `riwayat_harian`,
   `percakapan`.

## 3. Ambil kredensial

Buka **Project Settings → API**, salin dua nilai:

| Nilai | Dipakai untuk |
|---|---|
| **Project URL** | alamat proyek (`https://xxxx.supabase.co`) |
| **service_role** key | dipakai backend; **melewati RLS** |

> ⚠️ **`service_role` key bersifat rahasia penuh.** Hanya boleh ada di backend
> (`.env`). JANGAN pernah ditaruh di frontend atau di-commit ke Git.
> Kunci `anon` tidak dipakai karena seluruh akses lewat backend.

## 4. Isi `.env`

Tambahkan ke `.env` di akar proyek (berkas ini sudah di-gitignore):

```
SUPABASE_URL=https://xxxx.supabase.co
SUPABASE_SERVICE_KEY=<service_role key>
```

## 5. Uji koneksi

```bash
python scripts\cek_supabase.py
```

Keluaran yang diharapkan: daftar tabel terbaca dan jumlah barisnya (0 di awal).

---

## Catatan desain

**Kenapa semua akses lewat backend, bukan langsung dari frontend?**
Logika bisnis (NLU, rule engine, guardrail, LLM) ada di Python. Supabase di
sini murni penyimpanan. Dengan menaruh seluruh akses di backend:
- kunci rahasia tidak pernah sampai ke browser,
- perhitungan tetap terpusat di rule engine (tidak bisa diakali dari klien),
- RLS cukup dinyalakan tanpa policy publik (paling aman).

**Keterbatasan yang perlu kamu sadari (untuk skripsi).**
Data kesehatan kini disimpan di **cloud pihak ketiga**. Ini sedikit berbeda
dari argumen "LLM lokal demi privasi data kesehatan". Kalau ditanya penguji,
jawaban yang konsisten: *LLM tetap berjalan lokal sehingga isi percakapan tidak
dikirim ke penyedia model; Supabase dipakai sebagai basis data milik peneliti
sendiri dengan akses terbatas lewat backend dan RLS aktif.*

**Tabel belum mencakup autentikasi pengguna.** Prototipe memakai `pengguna.id`
(UUID) sebagai identitas sesi. Bila nanti perlu login, Supabase Auth bisa
ditambahkan dan `pengguna.id` dihubungkan ke `auth.users`.
