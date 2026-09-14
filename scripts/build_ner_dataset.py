"""Bangun dataset NER (BIO) dari data/nlu/dataset.jsonl secara weak supervision:
ekstraktor regex (entity.py) dipakai untuk melabeli tiap token otomatis.
Output: data/nlu/ner_dataset.jsonl  ->  {"tokens": [...], "labels": [...]}
Jalankan: python scripts\\build_ner_dataset.py"""

import collections
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.nlu.entity import ANGKA_KATA, KATA_AKTIVITAS, KATA_GENDER, KATA_GOAL, KATA_PORSI
from app.nlu.nlu import analisis

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data/nlu/dataset.jsonl"
OUT = ROOT / "data/nlu/ner_dataset.jsonl"

TOKENIZER = re.compile(r"[a-z]+(?:-[a-z]+)*|\d+(?:[.,]\d+)?|[^\sa-z\d]")
NUM = re.compile(r"^\d+(?:[.,]\d+)?$")
KG, CM, THN, MNT, JAM = {"kg"}, {"cm"}, {"tahun", "thn", "th"}, {"menit", "mnt", "min"}, {"jam", "jm"}


def tokenize(teks: str) -> list[str]:
    return TOKENIZER.findall(teks.lower())


def _num(tok: str) -> float:
    return float(tok.replace(",", "."))


def _set(labels: list[str], i: int, j: int, label: str) -> None:
    """Set BIO untuk token [i, j) hanya bila masih 'O'."""
    if any(labels[k] != "O" for k in range(i, j)):
        return
    labels[i] = f"B-{label}"
    for k in range(i + 1, j):
        labels[k] = f"I-{label}"


def _cari_frasa(tokens: list[str], frasa: str) -> tuple[int, int] | None:
    pt = tokenize(frasa)
    if not pt:
        return None
    for i in range(len(tokens) - len(pt) + 1):
        if tokens[i:i + len(pt)] == pt:
            return i, i + len(pt)
    return None


def label_kalimat(teks: str) -> tuple[list[str], list[str]]:
    tokens = tokenize(teks)
    labels = ["O"] * len(tokens)
    e = analisis(teks).entities

    # 1. FOOD & ACTIVITY (frasa) lebih dulu
    if e.makanan:
        span = _cari_frasa(tokens, e.makanan)
        if span:
            _set(labels, *span, "FOOD")
    if e.olahraga:
        span = _cari_frasa(tokens, e.olahraga)
        if span:
            _set(labels, *span, "ACTIVITY")

    # 2. Angka + satuan
    for i, tok in enumerate(tokens):
        if not NUM.match(tok):
            continue
        nxt = tokens[i + 1] if i + 1 < len(tokens) else ""
        prv = tokens[i - 1] if i > 0 else ""
        val = _num(tok)
        label, end = None, i + 1
        if nxt in KG or prv in {"berat", "bb", "bobot"} or (e.berat == val or e.target_berat == val):
            if e.target_berat == val and e.berat != val:
                label = "TARGET_WEIGHT"
            elif e.berat == val:
                label = "WEIGHT"
            elif "target" in (prv, tokens[i - 2] if i > 1 else "") or prv in {"jadi", "ke"}:
                label = "TARGET_WEIGHT"
            else:
                label = "WEIGHT"
            if nxt in KG:
                end = i + 2
        elif nxt in CM or prv == "tinggi":
            label, end = "HEIGHT", (i + 2 if nxt in CM else i + 1)
        elif nxt in THN or prv in {"umur", "usia"}:
            label, end = "AGE", (i + 2 if nxt in THN else i + 1)
        elif nxt in MNT or nxt in JAM:
            label, end = "DURATION", i + 2
        elif nxt in KATA_PORSI:
            label, end = "QUANTITY", i + 2
        if label:
            _set(labels, i, end, label)

    # 3. QUANTITY & DURATION berbasis kata
    for i, tok in enumerate(tokens):
        nxt = tokens[i + 1] if i + 1 < len(tokens) else ""
        if tok in ANGKA_KATA and nxt in KATA_PORSI:
            _set(labels, i, i + 2, "QUANTITY")
        elif tok.startswith("se") and tok[2:] in KATA_PORSI:   # sepiring, seporsi
            _set(labels, i, i + 1, "QUANTITY")
        elif tok == "sejam":
            _set(labels, i, i + 1, "DURATION")
        elif tok == "setengah" and nxt == "jam":
            _set(labels, i, i + 2, "DURATION")

    # 4. Kategorikal (gender/aktivitas/goal) hanya bila entitas terdeteksi
    def tag_kategori(kamus, nilai, label):
        if nilai is None:
            return
        for i, tok in enumerate(tokens):
            if kamus.get(tok) == nilai and labels[i] == "O":
                _set(labels, i, i + 1, label)
                return

    tag_kategori(KATA_GENDER, e.gender, "GENDER")
    tag_kategori(KATA_AKTIVITAS, e.aktivitas, "ACTIVITY_LEVEL")
    tag_kategori(KATA_GOAL, e.goal, "GOAL")

    return tokens, labels


def main() -> None:
    if not SRC.exists():
        raise SystemExit(f"File tak ada: {SRC}. Jalankan build_nlu_dataset.py dulu.")
    rows = [json.loads(l) for l in SRC.read_text(encoding="utf-8").splitlines() if l.strip()]
    hasil, stat = [], collections.Counter()
    for r in rows:
        tokens, labels = label_kalimat(r["text"])
        hasil.append({"tokens": tokens, "labels": labels})
        for lb in labels:
            if lb != "O":
                stat[lb[2:]] += 1

    OUT.write_text("\n".join(json.dumps(h, ensure_ascii=False) for h in hasil) + "\n", encoding="utf-8")
    print(f"ner_dataset.jsonl: {len(hasil)} kalimat")
    print("token entitas per label:")
    for k, v in stat.most_common():
        print(f"  {k:16} {v}")


if __name__ == "__main__":
    main()
