"""Jalankan seluruh pipeline BUILD data dengan satu perintah (urutan terjaga).

Cakupan: data referensi + dataset latih. TIDAK termasuk train/eval (berat / butuh
Ollama) — jalankan itu manual. Berhenti pada kegagalan pertama.
Jalankan: python scripts/build_all.py"""

import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent

# Urutan penting: dataset NER butuh dataset.jsonl dari build_nlu_dataset.
URUTAN = [
    "build_food_db.py",
    "build_met_db.py",
    "build_kamus_slang.py",
    "build_nlu_dataset.py",
    "build_ner_dataset.py",
]


def main() -> None:
    for nama in URUTAN:
        print(f"\n=== {nama} ===")
        hasil = subprocess.run([sys.executable, str(SCRIPTS / nama)])
        if hasil.returncode != 0:
            raise SystemExit(f"Gagal di {nama} (kode {hasil.returncode}). Pipeline dihentikan.")
    print("\nSemua build selesai.")


if __name__ == "__main__":
    main()
