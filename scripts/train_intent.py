"""Fine-tune IndoBERT untuk klasifikasi intent NLU NutriGoal.

Baca data/nlu/dataset.jsonl -> split train/test (stratified) -> fine-tune
IndoBERT (sequence classification) -> simpan model + label ke models/intent_indobert/
-> cetak akurasi & classification report.

Jalankan: python scripts\\train_intent.py
Butuh internet sekali untuk unduh bobot IndoBERT (~500 MB)."""

import json
import random
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import accuracy_score, classification_report
from torch.utils.data import DataLoader, Dataset
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from _split_nlu import muat_baris, split_group_aware   # split bebas leakage

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/nlu/dataset.jsonl"
OUT_DIR = ROOT / "models/intent_indobert"

MODEL_NAME = "indobenchmark/indobert-base-p1"
EPOCHS = 10
BATCH = 16
LR = 2e-5
MAX_LEN = 48
TEST_SIZE = 0.2
SEED = 42


def set_seed(s: int) -> None:
    random.seed(s)
    np.random.seed(s)
    torch.manual_seed(s)


class DataIntent(Dataset):
    def __init__(self, teks, label, tokenizer):
        self.enc = tokenizer(teks, truncation=True, padding="max_length",
                             max_length=MAX_LEN, return_tensors="pt")
        self.label = torch.tensor(label)

    def __len__(self):
        return len(self.label)

    def __getitem__(self, i):
        return {"input_ids": self.enc["input_ids"][i],
                "attention_mask": self.enc["attention_mask"][i],
                "labels": self.label[i]}


def main() -> None:
    if not DATA.exists():
        raise SystemExit(f"File tak ada: {DATA}. Jalankan build_nlu_dataset.py dulu.")
    set_seed(SEED)
    device = "cuda" if torch.cuda.is_available() else "cpu"

    rows = muat_baris(DATA)
    labels = sorted({r["intent"] for r in rows})
    l2i = {l: i for i, l in enumerate(labels)}
    print(f"{len(rows)} contoh, {len(labels)} intent, device={device}")

    # Split group-aware: test = kalimat asli held-out, variannya dibuang dari train.
    tr, te = split_group_aware(rows, SEED, TEST_SIZE)
    x_tr, y_tr = [r["text"] for r in tr], [l2i[r["intent"]] for r in tr]
    x_te, y_te = [r["text"] for r in te], [l2i[r["intent"]] for r in te]
    print(f"train {len(x_tr)} (asli+varian) | test {len(x_te)} (asli saja, bebas leakage)")

    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    model = AutoModelForSequenceClassification.from_pretrained(
        MODEL_NAME, num_labels=len(labels)).to(device)

    dl = DataLoader(DataIntent(x_tr, y_tr, tokenizer), batch_size=BATCH, shuffle=True)
    opt = torch.optim.AdamW(model.parameters(), lr=LR)

    model.train()
    for ep in range(EPOCHS):
        total = 0.0
        for batch in dl:
            opt.zero_grad()
            batch = {k: v.to(device) for k, v in batch.items()}
            out = model(**batch)
            out.loss.backward()
            opt.step()
            total += out.loss.item()
        print(f"epoch {ep + 1}/{EPOCHS}  loss={total / len(dl):.4f}")

    # Evaluasi test set
    model.eval()
    with torch.no_grad():
        enc = tokenizer(x_te, truncation=True, padding=True, max_length=MAX_LEN,
                        return_tensors="pt").to(device)
        pred = model(**enc).logits.argmax(-1).cpu().numpy()
    print(f"\nAkurasi test: {accuracy_score(y_te, pred):.3f}")
    print(classification_report(y_te, pred, target_names=labels, zero_division=0))

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(OUT_DIR)
    tokenizer.save_pretrained(OUT_DIR)
    (OUT_DIR / "labels.json").write_text(json.dumps(labels, ensure_ascii=False), encoding="utf-8")
    print(f"\nModel disimpan ke {OUT_DIR}")


if __name__ == "__main__":
    main()
