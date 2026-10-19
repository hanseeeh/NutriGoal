"""Embedder teks -> vektor (Sentence Transformers). Lazy-load model."""

from __future__ import annotations

from functools import lru_cache

MODEL_DEFAULT = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


class Embedder:
    def __init__(self, nama_model: str = MODEL_DEFAULT) -> None:
        self.nama_model = nama_model
        self._model = None

    def _muat_model(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer(self.nama_model)
        return self._model

    def embed(self, teks: list[str]) -> list[list[float]]:
        return self._muat_model().encode(teks, normalize_embeddings=True).tolist()

    def embed_satu(self, teks: str) -> list[float]:
        return self.embed([teks])[0]


@lru_cache(maxsize=1)
def get_embedder() -> Embedder:
    """Embedder bersama (singleton)."""
    return Embedder()
