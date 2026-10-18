"""Evaluasi NER (IndoBERT token classification) pada test set bebas leakage.

Memakai split GROUP-AWARE yang sama persis dengan eval_nlu.py / train_intent.py:
test = kalimat ASLI yang di-hold out; varian augmentasinya dibuang dari train.
Metrik: precision/recall/F1 tingkat SPAN (standar NER, via seqeval).

PENTING — batas keabsahan:
  Label acuan pada ner_dataset.jsonl dibuat secara WEAK SUPERVISION oleh
  ekstraktor regex (scripts/build_ner_dataset.py), bukan anotasi manusia.
  Karena itu angka di bawah mengukur "seberapa baik IndoBERT menirukan
  ekstraktor regex", BUKAN ketepatan NER terhadap kebenaran sesungguhnya.
  Evaluasi NER yang sahih memerlukan test set beranotasi manual.

Jalankan: python scripts\\eval_ner.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from seqeval.metrics import classification_report, f1_score, precision_score, recall_score

from _split_nlu import muat_baris, split_group_aware
from app.nlu.ner_model import get_ner_model, tersedia

ROOT = Path(__file__).resolve().parents[1]
DATA_NER = ROOT / "data/nlu/ner_dataset.jsonl"


def muat_ner() -> list[dict]:
    if not DATA_NER.exists():
        raise SystemExit(f"File tak ada: {DATA_NER}")
    return [json.loads(l) for l in DATA_NER.read_text(encoding="utf-8").splitlines() if l.strip()]


def main() -> None:
    if not tersedia():
        raise SystemExit("Model NER belum ada di models/ner_indobert/. "
                         "Jalankan scripts/train_ner.py dulu.")

    # Split identik dengan eval_nlu.py: ambil grup test dari dataset intent,
    # lalu pilih baris NER bergrup sama (hanya kalimat asli).
    intent_rows = muat_baris()
    _, te_intent = split_group_aware(intent_rows)
    grup_test = {r["grp"] for r in te_intent}

    ner_rows = muat_ner()
    test = [r for r in ner_rows if r.get("grp") in grup_test and not r.get("aug")]
    print(f"Test set: {len(test)} kalimat asli held-out (bebas leakage)\n")

    model = get_ner_model()
    y_true: list[list[str]] = []
    y_pred: list[list[str]] = []
    lewat = 0

    for r in test:
        tokens, gold = r["tokens"], r["labels"]
        words, tags = model._tag(" ".join(tokens))
        if len(words) != len(tokens):      # tokenisasi tak sejajar -> lewati
            lewat += 1
            continue
        y_true.append(gold)
        y_pred.append(tags)

    if not y_true:
        raise SystemExit("Tidak ada kalimat yang bisa dievaluasi.")

    print("=== HASIL NER (tingkat span) ===")
    print(f"Precision : {precision_score(y_true, y_pred):.3f}")
    print(f"Recall    : {recall_score(y_true, y_pred):.3f}")
    print(f"F1-score  : {f1_score(y_true, y_pred):.3f}")
    if lewat:
        print(f"(dilewati karena tokenisasi tak sejajar: {lewat} kalimat)")

    print("\n=== Detail per entitas ===")
    print(classification_report(y_true, y_pred, digits=3, zero_division=0))

    print("CATATAN KEABSAHAN: label acuan dibuat weak supervision (regex),")
    print("bukan anotasi manusia. Angka di atas = tingkat kesesuaian IndoBERT")
    print("terhadap ekstraktor regex, bukan ketepatan NER sesungguhnya.")


if __name__ == "__main__":
    main()
