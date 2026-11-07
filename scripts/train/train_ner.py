"""Fine-tune IndoBERT untuk NER (token classification) entitas NutriGoal.

Baca data/nlu/ner_dataset.jsonl (token + BIO) -> split -> fine-tune IndoBERT
token classification -> simpan ke models/ner_indobert/ -> cetak entity-level F1.

Jalankan: python scripts/train/train_ner.py
Butuh internet sekali untuk unduh IndoBERT (bila belum ter-cache)."""

import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np
import torch
from seqeval.metrics import classification_report as seq_report
from seqeval.metrics import f1_score as seq_f1
from torch.utils.data import DataLoader, Dataset
from transformers import AutoModelForTokenClassification, AutoTokenizer

from scripts.shared.split_dataset import muat_baris, split_group_aware

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/nlu/ner_dataset.jsonl"
OUT_DIR = ROOT / "models/ner_indobert"

MODEL_NAME = "indobenchmark/indobert-base-p1"
EPOCHS = 12
BATCH = 16
LR = 3e-5
MAX_LEN = 64
TEST_SIZE = 0.2
SEED = 42


def set_seed(s: int) -> None:
    random.seed(s)
    np.random.seed(s)
    torch.manual_seed(s)


class DataNER(Dataset):
    def __init__(self, rows, tokenizer, label2id):
        self.items = []
        for r in rows:
            enc = tokenizer(r["tokens"], is_split_into_words=True, truncation=True,
                            max_length=MAX_LEN, padding="max_length")
            prev, lab_ids = None, []
            for wid in enc.word_ids():
                if wid is None:
                    lab_ids.append(-100)
                elif wid != prev:
                    lab_ids.append(label2id[r["labels"][wid]])
                else:
                    lab_ids.append(-100)
                prev = wid
            self.items.append({
                "input_ids": torch.tensor(enc["input_ids"]),
                "attention_mask": torch.tensor(enc["attention_mask"]),
                "labels": torch.tensor(lab_ids),
            })

    def __len__(self):
        return len(self.items)

    def __getitem__(self, i):
        return self.items[i]


def main() -> None:
    if not DATA.exists():
        raise SystemExit(f"File tak ada: {DATA}. Jalankan build_ner_dataset.py dulu.")
    set_seed(SEED)
    device = "cuda" if torch.cuda.is_available() else "cpu"

    rows = [json.loads(l) for l in DATA.read_text(encoding="utf-8").splitlines() if l.strip()]
    labels = sorted({lb for r in rows for lb in r["labels"]})
    if "O" in labels:
        labels.remove("O")
        labels = ["O"] + labels
    l2i = {l: i for i, l in enumerate(labels)}
    i2l = {i: l for l, i in l2i.items()}
    print(f"{len(rows)} kalimat, {len(labels)} label BIO, device={device}")

    _, uji_intent = split_group_aware(muat_baris(), SEED, TEST_SIZE)
    grup_uji = {r["grp"] for r in uji_intent}
    tr = [r for r in rows if r.get("grp") not in grup_uji]
    te = [r for r in rows if r.get("grp") in grup_uji and not r.get("aug")]
    print(f"latih {len(tr)} baris | uji {len(te)} kalimat asli (bebas leakage)")
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
    model = AutoModelForTokenClassification.from_pretrained(
        MODEL_NAME, num_labels=len(labels), id2label=i2l, label2id=l2i).to(device)

    dl = DataLoader(DataNER(tr, tokenizer, l2i), batch_size=BATCH, shuffle=True)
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

    model.eval()
    ds_te = DataNER(te, tokenizer, l2i)
    y_true, y_pred = [], []
    with torch.no_grad():
        for item in ds_te:
            ids = item["input_ids"].unsqueeze(0).to(device)
            mask = item["attention_mask"].unsqueeze(0).to(device)
            pred = model(input_ids=ids, attention_mask=mask).logits.argmax(-1)[0].cpu().numpy()
            gold = item["labels"].numpy()
            t, p = [], []
            for g, pr in zip(gold, pred):
                if g == -100:
                    continue
                t.append(i2l[int(g)])
                p.append(i2l[int(pr)])
            y_true.append(t)
            y_pred.append(p)

    print(f"\nEntity-level F1 (micro): {seq_f1(y_true, y_pred):.3f}")
    print(seq_report(y_true, y_pred, zero_division=0))

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(OUT_DIR)
    tokenizer.save_pretrained(OUT_DIR)
    (OUT_DIR / "labels.json").write_text(json.dumps(labels, ensure_ascii=False), encoding="utf-8")
    print(f"\nModel disimpan ke {OUT_DIR}")


if __name__ == "__main__":
    main()
