# Isi folder `scripts/`

Semua skrip dijalankan dari **akar repositori**, bukan dari dalam foldernya:

```
venv/Scripts/python.exe scripts/eval/eval_nlu.py
```

| Folder | Isi | Kapan dipakai |
|---|---|---|
| `shared/` | helper yang dipakai beberapa skrip | tidak dijalankan sendiri |
| `build/` | membangun berkas di `data/processed/` dari `data/raw/` | sekali, saat data sumber berubah |
| `train/` | fine-tune IndoBERT, hasilnya ke `models/` | setelah data NLU berubah |
| `eval/` | mengukur dan mencetak angka | saat menulis hasil evaluasi |
| `ops/` | perawatan data pengguna di Supabase | saat sesi uji coba pengguna |

## shared/

| Berkas | Isi |
|---|---|
| `split_dataset.py` | split train/test group-aware, bebas kebocoran data |
| `statistik.py` | selang kepercayaan Wilson, uji tumpang-tindih |
| `gangguan.py` | lima jenis gangguan ejaan untuk uji ketahanan |

## build/

| Berkas | Keluaran |
|---|---|
| `build_food_db.py` | `data/processed/food_db.csv` |
| `build_met_db.py` | `data/processed/met.csv` |
| `build_slang_dict.py` | `data/processed/kamus_slang.csv` |
| `build_nlu_dataset.py` | `data/nlu/dataset.jsonl` |
| `build_ner_dataset.py` | `data/nlu/ner_dataset.jsonl` |

Butuh berkas mentah di `data/raw/`, yang tidak ikut repositori.

## train/

| Berkas | Keluaran |
|---|---|
| `train_intent.py` | `models/intent_indobert/` |
| `train_ner.py` | `models/ner_indobert/` |

Butuh internet sekali untuk mengunduh bobot IndoBERT.

## eval/

| Berkas | Mengukur |
|---|---|
| `eval_nlu.py` | akurasi intent, IndoBERT vs regex. `--ganggu` uji ketahanan, `--uji BERKAS` test set luar |
| `eval_ner.py` | F1 kesesuaian NER, peran NER di produksi, ketepatan setelah adjudikasi |
| `adjudikasi_ner.py` | mengumpulkan ketidaksepakatan model vs regex untuk dinilai tangan |
| `eval_matcher.py` | ketepatan pencarian makanan |
| `eval_llm.py` | tingkat grounding LLM. `--ulang N` putaran berulang |

## ops/

| Berkas | Gunanya |
|---|---|
| `ops_backup.py` | cadangkan tabel Supabase |
| `ops_export_utterances.py` | tarik ujaran peserta ke `data/nlu/ujaran_nyata.jsonl` |
| `ops_reset_participant.py` | kosongkan data satu peserta |
