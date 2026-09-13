# Fine Tune IndoBERT Klasifikasi Intent

from __future__ import annotations
import json
from functools import lru_cache
from pathlib import Path
from app.core.models import Intent

MODEL_DIR = Path(__file__).resolve().parents[2] / "models" / "intent_indobert"
MAX_LEN = 48

def tersedia(model_dir: Path = MODEL_DIR) -> bool:
    return (model_dir / "labels.json").exists()

class IntentModel:
    def __init__(self, model_dir: Path = MODEL_DIR) -> None:
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        self._torch = torch
        self.labels = json.loads((model_dir / "labels.json").read_text(encoding="utf-8"))
        self.tokenizer = AutoTokenizer.from_pretrained(str(model_dir))
        self.model = AutoModelForSequenceClassification.from_pretrained(str(model_dir))
        self.model.eval()

    def klasifikasi(self, teks: str) -> Intent:
        enc = self.tokenizer(teks, truncation=True, padding=True,
                             max_length=MAX_LEN, return_tensors="pt")
        with self._torch.no_grad():
            idx = int(self.model(**enc).logits.argmax(-1))
        return Intent(self.labels[idx])

@lru_cache(maxsize=1)
def get_intent_model() -> IntentModel:
    return IntentModel()