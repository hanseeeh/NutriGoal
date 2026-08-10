# NutriGoal — AI Meal Planner & Diet Coach

Chatbot berbahasa Indonesia sebagai **meal planner + diet coach** dua arah
(cutting & bulking) dengan arsitektur hybrid **rule-based + LLM**.

> **Prinsip inti: LLM tidak menghitung angka.** Semua angka gizi lahir di
> rule engine & database; LLM hanya merangkainya jadi kalimat.

## Arsitektur (5 lapisan)

```
Pesan (Bahasa Indonesia informal)
  -> [1] NLU          : intent + entity
  -> [2] Food Matcher : kamus komposit -> semantic search ke database
  -> [3] Rule Engine  : BMR/TDEE/target/makro (semua angka)
  -> [4] Guardrail    : tolak defisit/surplus ekstrem
  -> [5] Grounded LLM : rangkai angka jadi kalimat (dilarang menghitung)
  -> Balasan
```

Percabangan rute: 
**A** (`lapor_makanan`, `tanya_kalori`) lewat semua lapisan ·
**B** (`set_profile`, `set_goal`, `cek_progress`) tanpa food matcher ·
**C** (`butuh_motivasi`, `fallback`) langsung LLM.

## Tech stack

| Bagian | Teknologi |
|--------|-----------|
| NLU | pattern matching (rencana: Dialogflow ES / IndoBERT) |
| Semantic search | Sentence Transformers + Chroma (cache persisten) |
| Rule engine | Python murni |
| LLM | LLaMA lokal (Ollama) atau Gemini — dipilih via `.env` |
| Frontend (rencana) | Next.js + TypeScript |

## Dependencies

| Paket | Untuk |
|-------|-------|
| pandas | baca CSV data |
| pypdf | ekstrak PDF TKPI |
| sentence-transformers | embedding semantic search |
| chromadb | vector store + cache |
| python-dotenv | baca `.env` |
| google-genai | LLM Gemini |
| ollama | LLM LLaMA lokal |
| pytest | unit test |

## Setup

```bash
python -m venv venv
venv\Scripts\activate            
pip install pandas==2.2.3 pypdf==6.14.2 sentence-transformers==3.3.1 chromadb==0.5.23 python-dotenv==1.0.1 google-genai==2.14.0 ollama==0.6.2 pytest==8.3.4
cp .env.example .env             
pytest
```

LLM lokal (default): install [Ollama](https://ollama.com), lalu `ollama pull llama3.1:8b`.
Untuk pakai Gemini: set `LLM_PROVIDER=gemini` + `GEMINI_API_KEY` di `.env`.

## Menjalankan

```bash
python scripts\build_food_db.py     # bangun database dari data/raw (sekali)
python scripts\demo_coach.py        # demo chat end-to-end
```

## Referensi

- Kirkpatrick dkk. (2025) — LLM menyimpang >20% dari target kalori
- Rahmanti dkk. (2022, SlimMe) — acuan arsitektur
- TKPI Kemenkes 2017 (Tabel Komposisi Pangan Indonesia)