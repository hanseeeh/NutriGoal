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

## Tech stack

| Bagian | Teknologi |
|--------|-----------|
| NLU intent | **IndoBERT fine-tuned** (`indobenchmark/indobert-base-p1`); pattern matching = cadangan & baseline |
| NLU entity | **IndoBERT token classification** (format BIO); regex = cadangan |
| Semantic search | Sentence Transformers (MiniLM) + Chroma, ambang cosine 0,88 |
| Rule engine | Python murni (Mifflin-St Jeor, MET, Atwater, Wishnofsky) |
| LLM | LLaMA 3.1 8B lokal (Ollama) atau Gemini — dipilih via `.env` |
| Frontend *(rencana)* | Next.js + TypeScript |

NLU memakai model IndoBERT secara **default**. Set `NLU_MODEL=0` / `NLU_NER=0`
untuk memaksa jalur regex (dipakai saat pengujian dan sebagai baseline).

## Sumber data

| Sumber | Entri | Rujukan |
|--------|-------|---------|
| TKPI Kemenkes 2017 (PDF) | 1116 | Tabel Komposisi Pangan Indonesia |
| Resep kuliner Indonesia | 1110 | Purwanto, D. D., Wibawa, A. P., & Devi, M. (2026). *Nutritional Analysis and Macro-Micro Nutrient Profiling of Indonesian Culinary Recipes* [Data set]. Mendeley Data, V3. https://doi.org/10.17632/8b4ztns76h.3 |
| nilaigizi.com | 886 | Fritze. *Informasi Nilai Gizi Indonesia* [Data set]. Kaggle. https://www.kaggle.com/datasets/fritze/informasi-nilai-gizi-indonesia |
| Makanan umum (kurasi) | 76 | disusun peneliti, per porsi |
| Kamus slang | ~3800 | Salsabila dkk. (2018), *colloquial-indonesian-lexicon* |
| MET olahraga | 820 + 126 alias | Ainsworth dkk. (2011), *Compendium of Physical Activities* |

Seluruhnya digabung jadi `data/processed/food_db.csv` (3188 entri, per 100 g,
divalidasi Atwater) oleh `scripts/build_food_db.py`.

## Dependencies

| Paket | Untuk |
|-------|-------|
| pandas, pypdf | baca CSV, ekstrak PDF TKPI |
| torch, transformers | fine-tune & inferensi IndoBERT |
| sentence-transformers, chromadb | embedding + vector store semantic search |
| scikit-learn, seqeval | metrik evaluasi (akurasi/F1 intent, span-F1 NER) |
| python-dotenv | baca `.env` |
| google-genai, ollama | penyedia LLM |
| pytest | unit test |

## Setup

```bash
python -m venv venv
venv\Scripts\activate
pip install pandas pypdf torch transformers sentence-transformers chromadb \
            scikit-learn seqeval python-dotenv google-genai ollama pytest
copy .env.example .env
pytest
```

LLM lokal (default): install [Ollama](https://ollama.com), lalu
`ollama pull llama3.1:8b`. Untuk Gemini: set `LLM_PROVIDER=gemini` +
`GEMINI_API_KEY` di `.env`.

## Menjalankan

```bash
python scripts\build_all.py        # bangun seluruh data dari data/raw (sekali)
python scripts\train_intent.py     # fine-tune IndoBERT intent
python scripts\train_ner.py        # fine-tune IndoBERT NER
python scripts\demo_coach.py       # chat interaktif via terminal
```

### Website

Butuh Supabase (lihat [supabase/README.md](supabase/README.md)) lalu dua
proses berjalan bersamaan:

```bash
python scripts\cek_supabase.py                        # pastikan DB siap
uvicorn app.api.main:app --reload --port 8000         # backend  :8000
cd frontend && npm install && npm run dev             # frontend :3000
```

Buka http://localhost:3000 → isi data diri → chat + dashboard.

| Lapisan | Teknologi | Peran |
|---|---|---|
| Frontend | Next.js 16 + React 19 + Tailwind 4 | form onboarding, chat, dashboard |
| Backend | FastAPI | membungkus orchestrator `Sesi`, 7 endpoint |
| Basis data | Supabase (PostgreSQL) | profil, catatan harian, riwayat, percakapan |

Model berat dimuat **sekali** saat backend start. Browser tidak pernah
menghubungi Supabase langsung — service key hanya ada di backend.

Evaluasi:

```bash
python scripts\eval_nlu.py      # intent: IndoBERT vs baseline
python scripts\eval_ner.py      # NER: span-level P/R/F1
python scripts\eval_matcher.py  # food matcher: deteksi & relevansi
python scripts\eval_llm.py      # grounding rate & Hybrid vs LLM murni
```

Pemeriksaan kategori makanan (hasil ke `data/review/`, data produksi tak ditimpa):

```bash
python scripts\recat.py    # kategorisasi ulang (peran gizi + bentuk sajian)
python scripts\audit.py    # sampel uji petik untuk ahli gizi
```

## Hasil evaluasi

Pembagian train/test **group-aware** (seed 42, 20%): test = kalimat asli yang
di-hold out; varian augmentasi dari kalimat test dibuang → bebas data leakage.

| Komponen | Metrik | Hasil |
|----------|--------|-------|
| NLU Intent | Akurasi / Macro-F1 | **1,000 / 1,000** (baseline regex 0,818) |
| NLU NER | Span F1 | **0,905** (P 0,896 · R 0,915) |
| Food Matcher | Akurasi deteksi | **94,4%** · relevansi top-1 100% |
| Grounding | Grounding rate | **28/30 = 93,3%** — CI 95% [78,7 – 98,2%] |
| Hybrid vs LLM murni | Deviasi kalori | **Hybrid 0,0%** vs LLM murni 95,8% |

Dua balasan LLM yang mengarang angka **tertangkap guardrail** dan diganti
template, sehingga **angka salah tidak pernah sampai ke pengguna**.

### Keterbatasan

- Test set kecil (55 kalimat intent/NER, 30 skenario grounding) → selang
  kepercayaan lebar.
- Seluruh data uji disusun peneliti; **belum ada data pengguna nyata**.
- Label NER dibuat *weak supervision* (regex), bukan anotasi manusia —
  angka NER mengukur kesesuaian terhadap ekstraktor regex.
- Kategorisasi makanan hasil `recat.py` **menunggu validasi ahli gizi**.

## Referensi

- Mifflin, M. D. dkk. (1990) — persamaan BMR
- FAO (2003) — faktor Atwater 4-4-9
- Ainsworth, B. E. dkk. (2011) — Compendium of Physical Activities (MET)
- Wishnofsky, M. (1958) — 7700 kkal ≈ 1 kg
- WHO — klasifikasi BMI
- Salsabila, N. dkk. (2018) — kamus slang Bahasa Indonesia
- Kirkpatrick dkk. (2025) — LLM menyimpang >20% dari target kalori
- Rahmanti dkk. (2022, SlimMe) — acuan arsitektur
