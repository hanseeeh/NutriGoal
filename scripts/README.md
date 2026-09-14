# scripts/ — Alat Build, Latih, & Evaluasi

Folder ini berisi **alat bantu sekali-jalan** (bukan bagian aplikasi yang berjalan).
Tugasnya: membangun data referensi, menyiapkan dataset latih, melatih model, dan
mengevaluasi. Aplikasi (`app/`) cukup membaca hasilnya di `data/processed/`,
`data/nlu/`, dan `models/`.

> Semua path di script sudah relatif ke lokasi file, jadi **bisa dijalankan dari
> folder mana pun**. Contoh: `python scripts/build_food_db.py`.

## 1. Bangun data referensi (mentah → siap pakai)

| Script | Masukan (`data/raw/`) | Keluaran | Dependensi |
|---|---|---|---|
| `build_food_db.py` | `TKPI_2017.pdf`, `data_updated_sampai_1400.json`, `nilai-gizi.csv`, `makanan_umum.csv` | `data/processed/food_db.csv` | `pypdf` |
| `build_met_db.py` | `compendium_2011.sql` | `data/processed/met.csv` | stdlib |
| `build_kamus_slang.py` | `kamus_alay.csv` | `data/processed/kamus_slang.csv` | stdlib |

## 2. Bangun dataset latih (ML)

| Script | Masukan | Keluaran | Catatan |
|---|---|---|---|
| `build_nlu_dataset.py` | (contoh kalimat di dalam script) | `data/nlu/dataset.jsonl` | data intent, tulis tangan |
| `build_ner_dataset.py` | `data/nlu/dataset.jsonl` | `data/nlu/ner_dataset.jsonl` | *weak supervision* (regex melabeli otomatis) |

## 3. Latih model (fine-tune IndoBERT)

| Script | Masukan | Keluaran | Dependensi |
|---|---|---|---|
| `train_intent.py` | `data/nlu/dataset.jsonl` | `models/intent_indobert/` | **torch, transformers** (berat) |
| `train_ner.py` | `data/nlu/ner_dataset.jsonl` | `models/ner_indobert/` | **torch, transformers, seqeval** |

Model diaktifkan di aplikasi lewat env: `NLU_MODEL=1` (intent), `NLU_NER=1` (NER).
Kalau model belum dilatih, aplikasi otomatis pakai regex (fallback).

## 4. Evaluasi & lain-lain

| Script | Fungsi | Butuh |
|---|---|---|
| `eval_nlu.py` | akurasi intent: regex vs IndoBERT | model (untuk bagian IndoBERT) |
| `eval_matcher.py` | akurasi food matcher (semantic search) | model embedder (unduh ±470 MB) |
| `eval_llm.py` | uji grounding & hybrid vs LLM murni | **Ollama/Gemini hidup** |
| `demo_coach.py` | demo chat interaktif di terminal | — |
| `eksperimen_threshold.py` | kalibrasi threshold semantic search (0.88) | model embedder |

## File mentah (`data/raw/`) — WAJIB diunduh, TIDAK masuk Git

Folder `data/raw/` di-`.gitignore` (file besar / lisensi pihak ketiga), jadi harus
diunduh sendiri sebelum menjalankan script build:

| Berkas | Sumber |
|---|---|
| `TKPI_2017.pdf` | Tabel Komposisi Pangan Indonesia — Kemenkes RI |
| `data_updated_sampai_1400.json` | Dataset resep kuliner Indonesia (Mendeley Data — verifikasi penulis/DOI) |
| `nilai-gizi.csv` | Kaggle — data nilaigizi.com (fritze) |
| `makanan_umum.csv` | Kurasi manual (menu umum + porsi) |
| `compendium_2011.sql` | 2011 Compendium of Physical Activities (Ainsworth dkk., 2011) |
| `kamus_alay.csv` | Colloquial Indonesian Lexicon / Kamus Alay (Salsabila dkk., 2018 — github.com/nasalsabila/kamus-alay) |

## Urutan menjalankan (dari awal)

```bash
# 1) Bangun data referensi
python scripts/build_food_db.py
python scripts/build_met_db.py
python scripts/build_kamus_slang.py

# 2) Bangun dataset latih
python scripts/build_nlu_dataset.py
python scripts/build_ner_dataset.py      # butuh dataset.jsonl dari langkah di atas

# 3) (Opsional) Latih model IndoBERT — butuh torch/transformers
python scripts/train_intent.py
python scripts/train_ner.py

# 4) (Opsional) Evaluasi
python scripts/eval_nlu.py
python scripts/eval_matcher.py
python scripts/eval_llm.py                # butuh Ollama/Gemini hidup
```

Aplikasi & pengujian (`pytest`) tidak butuh langkah 3–4; cukup hasil langkah 1–2.
