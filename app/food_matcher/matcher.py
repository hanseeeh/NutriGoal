
from __future__ import annotations

from pathlib import Path

from app.core.models import HasilMatch, KomponenKomposit, Makanan, StatusMatch
from app.food_matcher.embedder import Embedder, get_embedder
from app.food_matcher.loader import muat_kamus_komposit, muat_makanan
from app.food_matcher.normalizer import normalisasi
from app.food_matcher.vector_store import VectorStore

THRESHOLD_DEFAULT = 0.88


class FoodMatcher:
    """Muat data sekali, pakai berkali-kali."""

    def __init__(self, path_csv: Path | str | None = None,
                 path_komposit: Path | str | None = None,
                 embedder: Embedder | None = None,
                 threshold: float = THRESHOLD_DEFAULT) -> None:
        self.threshold = threshold
        self._makanan = muat_makanan(path_csv) if path_csv else muat_makanan()
        self._kamus = muat_kamus_komposit(path_komposit) if path_komposit else muat_kamus_komposit()
        self._by_nama = {m.nama: m for m in self._makanan}
        self._embedder = embedder or get_embedder()
        self._store = VectorStore(self._makanan, self._embedder)

    @property
    def daftar_makanan(self) -> list[Makanan]:
        return self._makanan

    def cari(self, nama_mentah: str) -> HasilMatch:
        query = normalisasi(nama_mentah)
        if not query:
            return HasilMatch(status=StatusMatch.TIDAK_KETEMU, query=query)

        # Kamus komposit dulu; kalau komponen tak lengkap -> fallback semantic.
        if query in self._kamus:
            hasil = self._proses_komposit(query)
            if hasil is not None:
                return hasil

        hasil = self._store.cari_terdekat(query)
        if hasil.skor < self.threshold:
            return HasilMatch(status=StatusMatch.TIDAK_KETEMU, query=query, skor=round(hasil.skor, 3))
        return HasilMatch(status=StatusMatch.KETEMU, query=query,
                          makanan=hasil.makanan, skor=round(hasil.skor, 3))

    def _proses_komposit(self, query: str) -> HasilMatch | None:
        """Ambigu -> klarifikasi. Dekomposisi -> None jika ada komponen tak ditemukan."""
        entri = self._kamus[query]
        if entri.get("ambigu"):
            return HasilMatch(status=StatusMatch.AMBIGU, query=query,
                              klarifikasi=entri.get("klarifikasi", "Maksudnya yang mana ya?"),
                              opsi=entri.get("opsi", []))
        komponen: list[KomponenKomposit] = []
        for komp in entri["komponen"]:
            makanan = self._by_nama.get(komp["makanan"].strip().lower())
            if makanan is None:
                return None  # fallback ke semantic search
            komponen.append(KomponenKomposit(makanan=makanan, gram=float(komp["gram"])))
        return HasilMatch(status=StatusMatch.KOMPOSIT, query=query, komponen=komponen)


def hitung_gizi_porsi(makanan: Makanan, gram: float) -> dict[str, float]:
    """Gizi untuk porsi tertentu (data = per 100 g)."""
    f = gram / 100.0
    return {
        "kalori": round(makanan.kalori * f, 1),
        "protein_g": round(makanan.protein_g * f, 1),
        "lemak_g": round(makanan.lemak_g * f, 1),
        "karbo_g": round(makanan.karbo_g * f, 1),
    }