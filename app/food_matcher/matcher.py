from __future__ import annotations
from pathlib import Path
from app.core.models import HasilMatch, Makanan, StatusMatch
from app.food_matcher.embedder import Embedder, get_embedder
from app.food_matcher.loader import muat_makanan
from app.food_matcher.normalizer import normalisasi
from app.food_matcher.vector_store import VectorStore

THRESHOLD_DEFAULT = 0.88

PRIORITAS_SUMBER = ("umum", "tkpi", "nilaigizi", "masakan")


def _peringkat(m: Makanan) -> int:
    """Makin kecil makin dipercaya saat dua entri bernama sama.

    `umum` adalah daftar kurasi dengan takaran porsi nyata, `tkpi` tabel resmi,
    sedangkan `masakan` berasal dari kumpulan resep yang angkanya paling
    sering meleset — gado-gado di sana tercatat 42 kkal/100g, seperenam dari
    entri kurasinya.
    """
    try:
        return PRIORITAS_SUMBER.index(m.sumber)
    except ValueError:
        return len(PRIORITAS_SUMBER)


class FoodMatcher:
    def __init__(self, path_csv: Path | str | None = None,
                 embedder: Embedder | None = None,
                 threshold: float = THRESHOLD_DEFAULT) -> None:
        self.threshold = threshold
        self._makanan = muat_makanan(path_csv) if path_csv else muat_makanan()
        self._by_nama = {m.nama: m for m in self._makanan}
        self._by_normal = self._indeks_normal()
        self._embedder = embedder or get_embedder()
        self._store = VectorStore(self._makanan, self._embedder)

    def _indeks_normal(self) -> dict[str, Makanan]:
        """Indeks kedua memakai nama yang sudah dinormalisasi, supaya entri
        yang ditulis bertanda hubung tetap terjangkau. Bila dua entri jatuh ke
        nama yang sama, yang sumbernya lebih tepercaya yang dipakai."""
        indeks: dict[str, Makanan] = {}
        for m in self._makanan:
            kunci = normalisasi(m.nama)
            if not kunci:
                continue
            lama = indeks.get(kunci)
            if lama is None or _peringkat(m) < _peringkat(lama):
                indeks[kunci] = m
        return indeks

    @property
    def daftar_makanan(self) -> list[Makanan]:
        return self._makanan

    def cari(self, nama_mentah: str) -> HasilMatch:
        query = normalisasi(nama_mentah)
        if not query:
            return HasilMatch(status=StatusMatch.TIDAK_KETEMU, query=query)

        tepat = self._by_nama.get(query) or self._by_normal.get(query)
        if tepat is not None:
            return HasilMatch(status=StatusMatch.KETEMU, query=query,
                              makanan=tepat, skor=1.0)

        varian = cari_varian(self._makanan, query)
        if len(varian) >= 2:
            return HasilMatch(status=StatusMatch.AMBIGU, query=query,
                              klarifikasi=f"'{query}' yang mana ya?", opsi=varian)

        hasil = self._store.cari_terdekat(query)
        if hasil.skor < self.threshold:
            return HasilMatch(status=StatusMatch.TIDAK_KETEMU, query=query, skor=round(hasil.skor, 3))
        return HasilMatch(status=StatusMatch.KETEMU, query=query,
                          makanan=hasil.makanan, skor=round(hasil.skor, 3))

def cari_varian(makanan_list: list[Makanan], query: str, maks: int = 5) -> list[str]:
    if len(query.split()) > 2:
        return []
    pre = query + " "
    kand = [m for m in makanan_list if normalisasi(m.nama).startswith(pre)]
    kand.sort(key=lambda m: (_peringkat(m), len(m.nama)))
    out, seen = [], set()
    for m in kand:
        if m.nama not in seen:
            seen.add(m.nama)
            out.append(m.nama)
    return out[:maks]

def hitung_gizi_porsi(makanan: Makanan, gram: float) -> dict[str, float]:
    f = gram / 100.0
    return {
        "kalori": round(makanan.kalori * f, 1),
        "protein_g": round(makanan.protein_g * f, 1),
        "lemak_g": round(makanan.lemak_g * f, 1),
        "karbo_g": round(makanan.karbo_g * f, 1),
    }
