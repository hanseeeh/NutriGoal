# Named Entity Recognition (NER) Model IndoBERT

from __future__ import annotations
import json
import re
from functools import lru_cache
from pathlib import Path

from app.core.models import Entities
from app.nlu.entity import (
    KATA_AKTIVITAS,
    KATA_GENDER,
    KATA_GOAL,
    _cari_porsi,
    cari_durasi_jam,
)

MODEL_DIR = Path(__file__).resolve().parents[2] / "models" / "ner_indobert"
TOKENIZER = re.compile(r"[a-z]+(?:-[a-z]+)*|\d+(?:[.,]\d+)?|[^\sa-z\d]")
MAX_LEN = 64

def tersedia(model_dir: Path = MODEL_DIR) -> bool:
    return (model_dir / "labels.json").exists()

def _angka(teks: str) -> float | None:
    m = re.search(r"\d+(?:[.,]\d+)?", teks)
    return float(m.group().replace(",", ".")) if m else None

class NERModel:
    def __init__(self, model_dir: Path = MODEL_DIR) -> None:
        import torch
        from transformers import AutoModelForTokenClassification, AutoTokenizer

        self._torch = torch
        self.labels = json.loads((model_dir / "labels.json").read_text(encoding="utf-8"))
        self.tokenizer = AutoTokenizer.from_pretrained(str(model_dir))
        self.model = AutoModelForTokenClassification.from_pretrained(str(model_dir))
        self.model.eval()

    def _tag(self, teks: str) -> tuple[list[str], list[str]]:
        words = TOKENIZER.findall(teks.lower())
        if not words:
            return [], []
        enc = self.tokenizer(words, is_split_into_words=True, truncation=True,
                             max_length=MAX_LEN, return_tensors="pt")
        with self._torch.no_grad():
            pred = self.model(input_ids=enc["input_ids"],
                              attention_mask=enc["attention_mask"]).logits.argmax(-1)[0].tolist()
        tags: list[str | None] = [None] * len(words)
        prev = None
        for idx, wid in enumerate(enc.word_ids()):
            if wid is None or wid == prev:
                prev = wid
                continue
            tags[wid] = self.labels[pred[idx]]
            prev = wid
        return words, [t or "O" for t in tags]

    @staticmethod
    def _spans(words: list[str], tags: list[str]) -> list[tuple[str, str]]:
        spans, cur = [], None
        for w, t in zip(words, tags):
            if t.startswith("B-"):
                if cur:
                    spans.append(cur)
                cur = [t[2:], [w]]
            elif t.startswith("I-") and cur and cur[0] == t[2:]:
                cur[1].append(w)
            else:
                if cur:
                    spans.append(cur)
                cur = None
        if cur:
            spans.append(cur)
        return [(lbl, " ".join(ws)) for lbl, ws in spans]

    def prediksi(self, teks: str) -> Entities:
        words, tags = self._tag(teks)
        e = Entities()
        for lbl, span in self._spans(words, tags):
            kepala = span.split()[0]
            if lbl == "FOOD" and not e.makanan:
                e.makanan = span
            elif lbl == "ACTIVITY" and not e.olahraga:
                e.olahraga = span
            elif lbl == "QUANTITY" and e.porsi is None:
                e.porsi = _cari_porsi(span) or _angka(span)
            elif lbl == "WEIGHT" and e.berat is None:
                e.berat = _angka(span)
            elif lbl == "TARGET_WEIGHT" and e.target_berat is None:
                e.target_berat = _angka(span)
            elif lbl == "DURATION" and e.durasi_jam is None:
                e.durasi_jam = cari_durasi_jam(span)
            elif lbl == "AGE" and e.umur is None:
                n = _angka(span)
                e.umur = int(n) if n is not None else None
            elif lbl == "HEIGHT" and e.tinggi is None:
                e.tinggi = _angka(span)
            elif lbl == "GENDER" and e.gender is None:
                e.gender = KATA_GENDER.get(kepala)
            elif lbl == "ACTIVITY_LEVEL" and e.aktivitas is None:
                e.aktivitas = KATA_AKTIVITAS.get(kepala)
            elif lbl == "GOAL" and e.goal is None:
                e.goal = KATA_GOAL.get(kepala)
        return e

@lru_cache(maxsize=1)
def get_ner_model() -> NERModel:
    return NERModel()
