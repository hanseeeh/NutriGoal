"""Vector store (Chroma) untuk semantic search cosine, dengan cache persisten."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path

from app.core.models import Makanan
from app.food_matcher.embedder import Embedder

logging.getLogger("chromadb.telemetry").setLevel(logging.CRITICAL)


@dataclass
class HasilPencarian:
    makanan: Makanan
    skor: float 


class VectorStore:
    CACHE_DIR = Path(__file__).resolve().parents[2] / "storage" / "chroma"

    def __init__(self, makanan: list[Makanan], embedder: Embedder,
                 pakai_cache: bool = True) -> None:
        self._embedder = embedder
        self._makanan_by_nama = {m.nama: m for m in makanan}
        nama_list = [m.nama for m in makanan]

        import chromadb
        from chromadb.config import Settings

        settings = Settings(anonymized_telemetry=False)
        model_name = getattr(embedder, "nama_model", None)

        if pakai_cache and model_name:
            import hashlib

            kunci = hashlib.md5(
                (model_name + "|" + "|".join(nama_list)).encode("utf-8")
            ).hexdigest()[:16]
            client = chromadb.PersistentClient(path=str(self.CACHE_DIR), settings=settings)
            nama_koleksi = f"food_{kunci}"
            self._collection = client.get_or_create_collection(
                name=nama_koleksi, metadata={"hnsw:space": "cosine"}
            )
            if self._collection.count() == len(nama_list):
                return
            if self._collection.count() > 0:
                client.delete_collection(nama_koleksi)
                self._collection = client.create_collection(
                    name=nama_koleksi, metadata={"hnsw:space": "cosine"}
                )
        else:
            import uuid

            client = chromadb.EphemeralClient(settings=settings)
            self._collection = client.create_collection(
                name=f"makanan_{uuid.uuid4().hex}", metadata={"hnsw:space": "cosine"}
            )

        self._collection.add(
            ids=nama_list, embeddings=self._embedder.embed(nama_list), documents=nama_list
        )

    def cari_teratas(self, query: str, n: int = 3) -> list[HasilPencarian]:
        """Beberapa kandidat terdekat, bukan cuma satu.

        Dipakai saat pencarian semantik perlu MENAWARKAN pilihan alih-alih
        memutuskan sendiri: skor cosine ternyata tidak bisa memisahkan
        makanan yang benar dari makanan yang keliru, hanya makanan dari
        bukan-makanan.
        """
        qvec = self._embedder.embed_satu(query)
        res = self._collection.query(query_embeddings=[qvec], n_results=n)
        out = []
        for nama, jarak in zip(res["ids"][0], res["distances"][0]):
            skor = max(0.0, min(1.0, 1.0 - jarak))
            out.append(HasilPencarian(makanan=self._makanan_by_nama[nama], skor=skor))
        return out

    def cari_terdekat(self, query: str) -> HasilPencarian:
        return self.cari_teratas(query, n=1)[0]
