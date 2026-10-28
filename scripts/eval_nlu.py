"""Evaluasi NLU intent: baseline (pattern-matching) vs IndoBERT fine-tuned.

Test set = split sama seperti training (seed 42, stratified) -> held-out untuk
IndoBERT, adil untuk baseline. Metrik: akurasi + macro-F1 + classification report.
Jalankan: python scripts\\eval_nlu.py   (butuh model di models/intent_indobert/)"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sklearn.metrics import accuracy_score, classification_report, f1_score

from _split_dataset import muat_baris, split_group_aware
from app.nlu.intent import klasifikasi_intent
from app.nlu.intent_model import get_intent_model, tersedia

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/nlu/dataset.jsonl"
SEED, TEST_SIZE = 42, 0.2


def _muat_uji_luar(jalur: Path) -> list[dict]:
    """Test set dari luar dipakai UTUH, tanpa split: berkasnya memang sudah
    berisi ujaran nyata peserta yang tak pernah ikut melatih model."""
    with open(jalur, encoding="utf-8") as f:
        baris = [json.loads(b) for b in f if b.strip()]
    terlabel = [r for r in baris if r.get("intent")]
    if not terlabel:
        raise SystemExit(
            f"{jalur} belum punya label. Isi kolom \"intent\" tiap baris dulu "
            f"(lihat scripts/ops_export_utterances.py).")
    kosong = len(baris) - len(terlabel)
    if kosong:
        print(f"CATATAN: {kosong} baris belum berlabel, dilewati.\n")
    return terlabel


def main() -> None:
    p = argparse.ArgumentParser(description="Evaluasi klasifikasi intent.")
    p.add_argument("--uji", help="test set dari luar (mis. ujaran nyata "
                                 "peserta); dipakai utuh tanpa split")
    a = p.parse_args()

    rows = muat_baris(DATA)
    labels = sorted({r["intent"] for r in rows})

    if a.uji:
        te = _muat_uji_luar(Path(a.uji))
        x_te, y_te = [r["text"] for r in te], [r["intent"] for r in te]
        labels = sorted(set(labels) | set(y_te))
        print(f"Test set LUAR: {len(x_te)} ujaran dari {a.uji}")
        print("Dipakai utuh; tak satu pun ikut melatih model.\n")
    else:
        tr, te = split_group_aware(rows, SEED, TEST_SIZE)
        x_te, y_te = [r["text"] for r in te], [r["intent"] for r in te]
        print(f"Test set: {len(x_te)} kalimat asli held-out ({len(labels)} intent) "
              f"| train: {len(tr)} baris\n")

    pred_base = [klasifikasi_intent(t).value for t in x_te]
    acc_b = accuracy_score(y_te, pred_base)
    f1_b = f1_score(y_te, pred_base, labels=labels, average="macro", zero_division=0)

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
