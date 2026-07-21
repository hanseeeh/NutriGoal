# NutriGoal — AI Meal Planner & Diet Coach

Prototipe chatbot berbahasa Indonesia yang berperan sebagai **meal planner + diet coach**
dua arah (cutting & bulking).

> **Prinsip inti: LLM tidak pernah menghitung angka.**
> Semua angka lahir di rule engine & database. LLM hanya merangkai angka jadi kalimat.

## Arsitektur (5 lapisan)

```
Pesan teks (Bahasa Indonesia)
  -> [1] NLU          : intent classification + entity extraction
  -> [2] Food Matcher : kamus komposit -> semantic search ke TKPI
  -> [3] Rule Engine  : hitung BMR/TDEE/target (SEMUA angka lahir di sini)
  -> [4] Guardrail    : tolak defisit/surplus ekstrem
  -> [5] Grounded LLM : rangkai angka jadi kalimat (dilarang menghitung)
  -> Balasan
```

### Percabangan rute

| Jalur | Intent | Lewat lapisan |
|-------|--------|---------------|
| A | `lapor_makanan`, `tanya_kalori` | NLU -> Food Matcher -> Rule Engine -> Guardrail -> LLM |
| B | `set_profile`, `set_goal`, `cek_progress` | NLU -> Rule Engine -> Guardrail -> LLM |
| C | `butuh_motivasi`, `fallback` | NLU -> LLM (tanpa perhitungan) |

## Tech stack

| Bagian | Teknologi |
|--------|-----------|
| Frontend | Next.js + TypeScript |
| Backend | Python + FastAPI |
| NLU | Dialogflow ES (sementara: pattern matching) |
| Semantic search | Sentence Transformers + Chroma |
| Perhitungan | Rule engine (Python murni, tanpa LLM) |
| LLM | Gemini API (hanya merangkai kalimat) |
| Database | PostgreSQL |

Repo ini **monorepo**: backend dan frontend dalam satu repository.

## Status pengerjaan

- [x] **Tahap 0** — Fondasi proyek (struktur, venv, .gitignore, scaffold Next.js)
- [ ] **Tahap 1** — Rule engine + guardrail + unit test
- [ ] **Tahap 2** — Food matcher (kamus komposit + semantic search TKPI)
- [ ] **Tahap 3** — NLU (pattern matching -> Dialogflow ES) + orkestrasi
- [ ] **Tahap 4** — Grounded LLM layer (Gemini)
- [ ] **Tahap 5** — API FastAPI + frontend Next.js
- [ ] **Tahap 6** — Evaluasi akurasi

## Struktur folder

```
NutriGoal/
├── app/                    # BACKEND (Python)
│   ├── rule_engine/        # Tahap 1 - perhitungan gizi & guardrail
│   ├── food_matcher/       # Tahap 2 - kamus komposit + semantic search
│   ├── nlu/                # Tahap 3 - intent & entity
│   ├── llm/                # Tahap 4 - grounded response (Gemini)
│   ├── api/                # Tahap 5 - endpoint FastAPI
│   └── core/               # tipe data & konstanta bersama
├── frontend/               # Tahap 5 - FRONTEND (Next.js + TypeScript)
├── data/
│   ├── raw/                # dataset mentah (TKPI dari Kaggle) - tidak masuk git
│   └── processed/          # dataset siap pakai
├── tests/                  # unit test per lapisan
└── docs/                   # catatan & referensi
```

## Setup

### Backend
```bash
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
pytest                        # jalankan test
```

### Frontend (mulai Tahap 5)
```bash
cd frontend
npm install
npm run dev
```

Saat sudah lengkap, sistem berjalan dengan **dua proses**:
`uvicorn app.api.main:app --reload` (port 8000) dan `npm run dev` (port 3000).

## Referensi

- Kirkpatrick et al. (2025) — LLM menyimpang >20% dari target kalori
- Rahmanti et al. (2022, SlimMe) — acuan arsitektur Dialogflow + rumus kalori
- TKPI Kemenkes via Kaggle: *Indonesian Food and Drink Nutrition Dataset* (1.346 entri)
