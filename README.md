# NutriGoal — AI Meal Planner & Diet Coach

Chatbot berbahasa Indonesia sebagai **meal planner + diet coach** dua arah
(cutting & bulking) dengan arsitektur hybrid **rule-based + ML + LLM generatif**.

> **Prinsip inti: LLM tidak menghitung angka.** Semua angka gizi lahir di
> rule engine & database; LLM hanya merangkainya jadi kalimat. Balasan yang
> memuat angka di luar data diverifikasi dan diganti template.

## Arsitektur (5 lapisan)

```
Pesan (Bahasa Indonesia informal)
  -> [1] NLU          : intent + entity (IndoBERT fine-tuned, regex = cadangan)
  -> [2] Food Matcher : normalisasi -> exact match -> semantic search (cosine)
  -> [3] Rule Engine  : BMR/TDEE/target/makro/MET/progress (semua angka)
  -> [4] Guardrail    : batas aman asupan (sebelum LLM)
  -> [5] Grounded LLM : rangkai angka jadi kalimat (dilarang menghitung)
  -> Guardrail grounding : verifikasi angka; bila mengarang -> template
  -> Balasan
```

### Percabangan rute

| Jalur | Intent | Lapisan yang dilewati |
|-------|--------|----------------------|
| **A** Lapor Makanan | `lapor_makanan`, `tanya_kalori` | semua lapisan |
| **B** Cek Progress | `cek_progress` | tanpa food matcher |
| **C** Meal Plan | `minta_mealplan` | planner + database, tanpa food matcher |
| **D** Lapor Olahraga | `lapor_olahraga` | Matcher MET (alias) + rule engine |
| **E** Ngobrol | `butuh_motivasi`, `fallback` | langsung LLM, tanpa angka |

**Gerbang Kelayakan** berjalan saat pengisian data diri: umur < 18 / ≥ 60,
BMI < 18,5 / ≥ 30 → dirujuk ke dokter, sistem tidak menghitung target.

## Struktur repositori

```
app/              kode aplikasi
  api/            FastAPI: endpoint, skema, pembatas laju
  core/           model data bersama
  db/             Supabase: klien, repositori, autentikasi
  food_matcher/   normalisasi, exact match, semantic search
  llm/            klien LLM, prompt, responder, template cadangan
  nlu/            intent & entity (IndoBERT + regex)
  orchestrator/   Sesi: merangkai kelima lapisan
  planner/        meal plan, rekomendasi, kategorisasi
  rule_engine/    BMR/TDEE, MET, guardrail, kelayakan, progress
frontend/         Next.js 16 + React 19 + Tailwind 4
scripts/
  shared/         helper dipakai beberapa skrip (split, statistik, gangguan)
  build/          membangun berkas data dari sumber mentah
  train/          fine-tune IndoBERT (intent & NER)
  eval/           mengukur NLU, NER, matcher, grounding LLM
  ops/            cadangan, ekspor ujaran, reset peserta
tests/            pytest
data/processed/   keluaran build (ikut repo)
data/raw/         sumber mentah (gitignore)
```

## Tech stack

| Bagian | Teknologi |
|--------|-----------|
| NLU intent | **IndoBERT fine-tuned** (`indobenchmark/indobert-base-p1`); pattern matching = cadangan & baseline |
| NLU entity | **IndoBERT token classification** (format BIO); regex = cadangan |
| Semantic search | Sentence Transformers (MiniLM) + Chroma, ambang cosine 0,88 |
| Rule engine | Python murni (Mifflin-St Jeor, MET, Atwater, Wishnofsky) |
| LLM | LLaMA 3.1 8B lokal via Ollama (bawaan) atau Gemini — dipilih via `.env` |
| Frontend | Next.js 16 + React 19 + Tailwind 4 |
| Backend | FastAPI |
| Basis data | Supabase (PostgreSQL) |

NLU memakai model IndoBERT secara **default**. Set `NLU_MODEL=0` / `NLU_NER=0`
untuk memaksa jalur regex (dipakai saat pengujian dan sebagai baseline).

Model berat dimuat **sekali** saat backend start. Browser tidak pernah
menghubungi Supabase langsung — service key hanya ada di backend.

## Sumber data

| Sumber | Entri | Rujukan |
|--------|-------|---------|
| TKPI Kemenkes 2017 (PDF) | 1116 | Tabel Komposisi Pangan Indonesia (terbit 2018) |
| Resep kuliner Indonesia | 1110 | Purwanto, D. D., Wibawa, A. P., & Devi, M. (2026). *Nutritional Analysis and Macro-Micro Nutrient Profiling of Indonesian Culinary Recipes* [Data set]. Mendeley Data, V3. https://doi.org/10.17632/8b4ztns76h.3 |
| nilaigizi.com | 886 | Fritze. *Informasi Nilai Gizi Indonesia* [Data set]. Kaggle. https://www.kaggle.com/datasets/fritze/informasi-nilai-gizi-indonesia |
| Makanan umum (kurasi) | 76 | disusun peneliti, per porsi |
| Kamus slang | ~3800 | Salsabila dkk. (2018), *colloquial-indonesian-lexicon* |
| MET olahraga | 820 + 126 alias | Ainsworth dkk. (2011), *Compendium of Physical Activities* |

Seluruhnya digabung jadi `data/processed/food_db.csv` (3188 entri, per 100 g,
divalidasi Atwater) oleh `scripts/build/build_food_db.py`.

## Setup

```bash
python -m venv venv
venv\Scripts\activate
pip install pandas pypdf torch transformers sentence-transformers chromadb \
            scikit-learn seqeval python-dotenv google-genai ollama pytest \
            fastapi uvicorn supabase httpx
copy .env.example .env
pytest
```

LLM lokal (bawaan): pasang [Ollama](https://ollama.com), lalu
`ollama pull llama3.1:8b`. Untuk Gemini: set `LLM_PROVIDER=gemini` +
`GEMINI_API_KEY` di `.env`.

### Supabase

1. Buat proyek di https://supabase.com (region Singapore paling dekat).
2. Lewat **SQL Editor**, buat enam tabel: `pengguna`, `catatan_makan`,
   `catatan_olahraga`, `riwayat_harian`, `percakapan`, `masukan`.
   Aktifkan RLS tanpa policy publik — seluruh akses lewat backend.
3. **Project Settings → API**, salin *Project URL* dan *service_role key*
   ke `.env`:

```
SUPABASE_URL=https://xxxx.supabase.co
SUPABASE_SERVICE_KEY=<service_role key>
```

> ⚠️ **`service_role` key melewati RLS dan bersifat rahasia penuh.** Hanya
> boleh ada di `.env` backend. Jangan pernah ditaruh di frontend atau
> di-commit. Kunci `anon` tidak dipakai.

## Menjalankan

Tiga proses, masing-masing di terminal sendiri:

```bash
ollama serve
venv\Scripts\python -m uvicorn app.api.main:app --port 8000
cd frontend && npm install && npm run dev
```

Buka http://localhost:3000.

Sebelum dipakai, pastikan rantainya hidup lewat
http://127.0.0.1:8000/api/health — harus memuat
`"llm":{"provider":"ollama","hidup":true}`. Bila `hidup` bernilai `false`,
Ollama mati dan seluruh balasan akan jatuh ke template.

### Akses dari perangkat lain (tunnel)

Untuk sesi uji di mana peserta memakai perangkatnya sendiri, aplikasi tetap
berjalan di komputer peneliti dan dijangkau lewat satu tunnel. Backend tidak
ikut diekspos: permintaan `/api` diteruskan Next.js ke `127.0.0.1:8000`,
sehingga frontend dan API berada pada satu asal dan CORS tidak diperlukan.

1. Pada `.env`, isi `MODE_PUBLIK=1`. Pembatas laju akan membaca
   `X-Forwarded-For` supaya tiap peserta dihitung sendiri, dan detail galat
   internal disembunyikan.
2. Pada `frontend/.env.local`, kosongkan alamat API supaya memakai asal yang
   sama: `NEXT_PUBLIC_API_URL=`
3. Jalankan ketiga layanan seperti biasa, lalu arahkan tunnel ke port **3000
   saja**.
4. Pertimbangkan menyalakan CAPTCHA (`NEXT_PUBLIC_TURNSTILE_SITE_KEY`), karena
   tautan tunnel dapat diakses siapa pun yang memilikinya.

Komputer peneliti harus menyala dan terhubung internet selama sesi
berlangsung. Setelah selesai, kembalikan `MODE_PUBLIK=0`.

## Perintah

```bash
# Membangun data dari data/raw (sekali)
python scripts\build_food_db.py
python scripts\build_met_db.py
python scripts\build_slang_dict.py
python scripts\scripts/build/build_nlu_dataset.py
python scripts\build_ner_dataset.py

# Melatih model
python scripts\train_intent.py
python scripts\train_ner.py

# Evaluasi
python scripts\eval_nlu.py        # intent: IndoBERT vs baseline regex
python scripts\eval_ner.py        # NER: span-level P/R/F1
python scripts\eval_matcher.py    # food matcher: deteksi & relevansi
python scripts\eval_llm.py        # grounding rate & hybrid vs LLM murni

# Operasional sesi uji
python scripts\ops_reset_participant.py --email peserta@contoh.com
python scripts\ops_backup.py
python scripts\ops_export_utterances.py
```

`eval_nlu.py` menerima `--uji <berkas.jsonl>` untuk mengevaluasi test set dari
luar, misalnya ujaran nyata peserta hasil `ops_export_utterances.py`.

## Hasil evaluasi

Pembagian train/test **group-aware** (seed 42, 20%): test = kalimat asli yang
di-hold out; varian augmentasi dari kalimat test dibuang → bebas data leakage.

| Komponen | Metrik | Hasil |
|----------|--------|-------|
| NLU Intent | Akurasi / Macro-F1 | **1,000 / 1,000** (baseline regex 0,818) |
| NLU NER | Span F1 | **0,905** (P 0,896 · R 0,915) |
| Food Matcher | Akurasi deteksi | **94,4%** · relevansi top-1 100% |
| Grounding | Grounding rate | **29/30 = 96,7%** — CI 95% [83,3 – 99,4%] |
| Hybrid vs LLM murni | Deviasi kalori | **Hybrid 0,0%** vs LLM murni 105,7% |

LLM murni meleset > 20% pada 6 dari 8 makanan uji. Balasan LLM yang mengarang
angka **tertangkap guardrail** dan diganti template, sehingga angka salah tidak
pernah sampai ke pengguna.

### Keterbatasan

- Test set kecil (55 kalimat intent/NER, 30 skenario grounding) → selang
  kepercayaan lebar.
- Data latih NLU disusun peneliti, dan test set berasal dari berkas yang sama,
  sehingga angka di atas mengukur kesesuaian terhadap gaya penulisnya. Gunakan
  `ops_export_utterances.py` untuk membangun test set dari ujaran nyata.
- Label NER dibuat *weak supervision* (regex), bukan anotasi manusia — angka
  NER mengukur kesesuaian terhadap ekstraktor regex.
- Kategorisasi makanan otomatis **menunggu validasi ahli gizi**; bahan yang
  ditawarkan sistem dibatasi daftar kurasi sampai validasi itu selesai.

## Referensi

- Mifflin, M. D. dkk. (1990) — persamaan BMR
- FAO (2003) — faktor Atwater 4-4-9
- Ainsworth, B. E. dkk. (2011) — Compendium of Physical Activities (MET)
- Wishnofsky, M. (1958) — 7700 kkal ≈ 1 kg
- WHO — klasifikasi BMI
- Salsabila, N. dkk. (2018) — kamus slang Bahasa Indonesia
- Kirkpatrick dkk. (2025) — LLM menyimpang >20% dari target kalori
- Rahmanti dkk. (2022, SlimMe) — acuan arsitektur

## Lisensi

Hak Cipta (c) 2026 hanseehhh. Seluruh hak dilindungi.

Repositori ini dipublikasikan secara terbuka agar dapat diakses dan ditinjau,
bukan untuk digunakan kembali. Menyalin, mengubah, mendistribusikan ulang, atau
memakainya untuk keperluan apa pun memerlukan izin tertulis dari pemegang hak
cipta. Selengkapnya di [LICENSE](LICENSE).

NutriGoal adalah perangkat lunak hasil penelitian akademik, bukan alat
diagnosis maupun pengganti nasihat tenaga kesehatan.
