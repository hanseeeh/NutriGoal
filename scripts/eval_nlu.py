"""Evaluasi NLU intent: baseline (pattern-matching) vs IndoBERT fine-tuned.

Test set = split sama seperti training (seed 42, stratified) -> held-out untuk
IndoBERT, adil untuk baseline. Metrik: akurasi + macro-F1 + classification report.
Jalankan: python scripts\\eval_nlu.py   (butuh model di models/intent_indobert/)"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import train_test_split

from app.nlu.intent import klasifikasi_intent
from app.nlu.intent_model import get_intent_model, tersedia

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/nlu/dataset.jsonl"
SEED, TEST_SIZE = 42, 0.2


def main() -> None:
    rows = [json.loads(l) for l in DATA.read_text(encoding="utf-8").splitlines() if l.strip()]
    labels = sorted({r["intent"] for r in rows})
    teks = [r["text"] for r in rows]
    y = [r["intent"] for r in rows]

    # split identik dengan train_intent.py
    _, x_te, _, y_te = train_test_split(teks, y, test_size=TEST_SIZE,
                                        stratify=y, random_state=SEED)
    print(f"Test set: {len(x_te)} kalimat ({len(labels)} intent)\n")

    # Baseline: pattern-matching
    pred_base = [klasifikasi_intent(t).value for t in x_te]
    acc_b = accuracy_score(y_te, pred_base)
    f1_b = f1_score(y_te, pred_base, labels=labels, average="macro", zero_division=0)

    # IndoBERT
    if not tersedia():
        print("Model IndoBERT belum ada (jalankan train_intent.py). Hanya baseline dilaporkan.")
        print(f"Baseline  -> akurasi {acc_b:.3f} | macro-F1 {f1_b:.3f}")
        return
    m = get_intent_model()
    pred_bert = [m.klasifikasi(t).value for t in x_te]
    acc_i = accuracy_score(y_te, pred_bert)
    f1_i = f1_score(y_te, pred_bert, labels=labels, average="macro", zero_division=0)

    print("=== PERBANDINGAN INTENT ===")
    print(f"{'Metode':<22}{'Akurasi':>10}{'Macro-F1':>10}")
    print("-" * 42)
    print(f"{'Pattern-matching':<22}{acc_b:>10.3f}{f1_b:>10.3f}")
    print(f"{'IndoBERT (fine-tune)':<22}{acc_i:>10.3f}{f1_i:>10.3f}")
    print(f"\nSelisih akurasi: +{acc_i - acc_b:.3f}  ({(acc_i - acc_b) * 100:.1f} poin)\n")

    print("=== Detail IndoBERT (per intent) ===")
    print(classification_report(y_te, pred_bert, labels=labels, zero_division=0))


if __name__ == "__main__":
    main()
