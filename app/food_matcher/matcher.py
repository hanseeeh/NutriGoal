from __future__ import annotations
import re
from pathlib import Path
from app.core.models import HasilMatch, Makanan, StatusMatch
from app.food_matcher.embedder import Embedder, get_embedder
from app.food_matcher.loader import muat_makanan
from app.food_matcher.normalizer import normalisasi
from app.food_matcher.vector_store import VectorStore

THRESHOLD_DEFAULT = 0.88

PRIORITAS_SUMBER = ("umum", "tkpi", "nilaigizi", "masakan")


def _peringkat(m: Makanan) -> int:
    """Makin kecil makin dipercaya saat dua entri bernama sama."""
    try:
        return PRIORITAS_SUMBER.index(m.sumber)
    except ValueError:
        return len(PRIORITAS_SUMBER)


GIZI_MINIMUM = 1.0

SUMBER_PENGGUNA = "pengguna"
KALORI_MIN, KALORI_MAKS = 1.0, 1500.0

MAKS_KATA_TAMBAHAN = 1

SKOR_PERLU_KONFIRMASI = 0.90

SKOR_PERKIRAAN = 0.80
MIN_TOKEN_BAGIAN = 1

MIN_TOKEN_AWALAN = 4
MAKS_SELISIH_AWALAN = 2
MAKS_OPSI_AWALAN = 8


def _serupa(kata: str, token: str) -> bool:
    if kata == token:
        return True
    if abs(len(kata) - len(token)) > MAKS_SELISIH_AWALAN:
        return False
    return token.startswith(kata) or kata.startswith(token)

_TOKEN = re.compile(r"[a-z0-9]+")


def _bergizi(m: Makanan) -> bool:
    """Baris yang nol di ketiga makronya bukan data makanan melainkan impor
    gagal, mis. `rendang simple` tercatat 0 kkal. Dikeluarkan dari pencarian
    supaya tidak pernah jadi jawaban, tanpa dibuang dari berkasnya."""
    return (m.protein_g + m.lemak_g + m.karbo_g) >= GIZI_MINIMUM


def _token(teks: str) -> list[str]:
    return _TOKEN.findall(normalisasi(teks))


# Pencocok makanan
class FoodMatcher:
    def __init__(self, path_csv: Path | str | None = None,
                 embedder: Embedder | None = None,
                 threshold: float = THRESHOLD_DEFAULT) -> None:
        self.threshold = threshold
        self._makanan = muat_makanan(path_csv) if path_csv else muat_makanan()
        self._pool = [m for m in self._makanan
                      if _bergizi(m) or m.sumber == SUMBER_PENGGUNA]
        self._by_nama = {m.nama: m for m in self._pool}
        self._by_normal = self._indeks_normal()
        self._token_pool = [(m, set(_token(m.nama))) for m in self._pool]
        self._embedder = embedder or get_embedder()
        self._store = VectorStore(self._pool, self._embedder)

    def _indeks_normal(self) -> dict[str, Makanan]:
        """Indeks kedua memakai nama yang sudah dinormalisasi, supaya entri
        yang ditulis bertanda hubung tetap terjangkau. Bila dua entri jatuh ke
        nama yang sama, yang sumbernya lebih tepercaya yang dipakai."""
        indeks: dict[str, Makanan] = {}
        for m in self._pool:
            kunci = normalisasi(m.nama)
            if not kunci:
                continue
            lama = indeks.get(kunci)
            if lama is None or _peringkat(m) < _peringkat(lama):
                indeks[kunci] = m
        return indeks

    def _cocok_kata(self, query: str) -> list[Makanan]:
        """Cari entri yang memuat SELURUH kata pada query.

        Pencarian semantik gagal untuk nama berformat TKPI: "buah durian"
        malah mengembalikan "buah kelor" karena terpaku pada kata "buah",
        padahal "durian, segar" ada di basis data. Pencocokan per kata
        menemukannya karena katanya memang ada di sana.

        Kembalikan satu entri bila ada pemenang tunggal, atau beberapa bila
        seri supaya pengguna yang memilih — bukan sistem yang menebak.
        """
        kata = set(_token(query))
        if not kata:
            return []
        kand = [m for m, tok in self._token_pool
                if kata <= tok and len(tok - kata) <= MAKS_KATA_TAMBAHAN]
        if not kand:
            return []
        kand.sort(key=lambda m: (_peringkat(m),
                                 len(set(_token(m.nama)) - kata),
                                 len(m.nama)))
        kunci = lambda m: (_peringkat(m), len(set(_token(m.nama)) - kata))
        teratas = kunci(kand[0])
        seri = [m for m in kand if kunci(m) == teratas]
        return [kand[0]] if len(seri) == 1 else seri

    def _cocok_bagian(self, query: str) -> Makanan | None:
        kata = _token(query)
        if len(kata) < 2:
            return None
        urut = {k: i for i, k in enumerate(kata)}
        terbaik = None
        nilai_terbaik = None
        pakai = set(kata)
        for m, tok_set in self._token_pool:
            if len(tok_set) < MIN_TOKEN_BAGIAN or not tok_set <= pakai:
                continue
            tok = _token(m.nama)
            posisi = [urut[t] for t in tok]
            if sorted(posisi) != list(range(min(posisi), min(posisi) + len(tok))):
                continue
            nilai = (-len(tok), min(posisi), _peringkat(m), len(m.nama))
            if nilai_terbaik is None or nilai < nilai_terbaik:
                terbaik, nilai_terbaik = m, nilai
        return terbaik

    def tambah(self, makanan: Makanan) -> None:
        self._makanan.append(makanan)
        self._pool.append(makanan)
        self._by_nama[makanan.nama] = makanan
        self._by_normal = self._indeks_normal()
        self._token_pool.append((makanan, set(_token(makanan.nama))))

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

        kand = self._cocok_kata(query)
        if kand:
            return self._tawarkan(query, [m.nama for m in kand], kand[0])

        bagian = self._cocok_bagian(query)
        if bagian is not None:
            return HasilMatch(status=StatusMatch.KETEMU, query=query,
                              makanan=bagian, skor=SKOR_PERKIRAAN, perkiraan=True)

        varian = cari_varian(self._pool, query)
        if len(varian) >= 2:
            return HasilMatch(status=StatusMatch.AMBIGU, query=query,
                              klarifikasi=f"'{query}' yang mana ya?", opsi=varian)

        awalan = self._cocok_awalan(query)
        if awalan:
            return self._tawarkan(query, [m.nama for m in awalan], awalan[0])

        return self._tawarkan_semantik(query)

    def _cocok_awalan(self, query: str) -> list[Makanan]:
        kata = _token(query)
        if not kata or any(len(k) < MIN_TOKEN_AWALAN for k in kata):
            return []
        kand = [m for m, tok in self._token_pool
                if all(any(_serupa(k, t) for t in tok) for k in kata)]
        kand.sort(key=lambda m: (_peringkat(m), len(m.nama)))
        return kand[:MAKS_OPSI_AWALAN]

    def _tawarkan(self, query: str, nama_opsi: list[str],
                  tunggal: Makanan) -> HasilMatch:
        """Hasil yang bukan cocok persis selalu dikonfirmasi dulu.

        Nama di basis data sering menambah satu kata di luar yang ditulis
        pengguna, dan kata itu bisa mengubah makanannya: `ayam kecap` menjadi
        `semur ayam kecap`, `alpukat` menjadi `jus alpukat`, `bakso sapi`
        menjadi `sop bakso sapi`. Semuanya dulu dicatat begitu saja.

        Satu kandidat dikembalikan dengan skor di bawah ambang konfirmasi,
        sehingga orkestrator menanyakannya lebih dulu; lebih dari satu
        dikembalikan sebagai pilihan.
        """
        if len(nama_opsi) == 1:
            return HasilMatch(status=StatusMatch.KETEMU, query=query,
                              makanan=tunggal, skor=SKOR_PERLU_KONFIRMASI)
        return HasilMatch(status=StatusMatch.AMBIGU, query=query,
                          klarifikasi=f"'{query}' yang mana ya?",
                          opsi=nama_opsi[:5])

    def _tawarkan_semantik(self, query: str) -> HasilMatch:
        """Pencarian semantik MENAWARKAN kandidat, tidak memutuskan sendiri.

        Skor cosine memisahkan makanan dari bukan-makanan dengan baik (bukan
        pangan jatuh di 0,35-0,78) tetapi tidak memisahkan makanan yang benar
        dari yang keliru: `ayam kecap` -> `ayam bacem` justru menempel di
        0,985, sedangkan cocok persis pun hanya 1,000. Tidak ada nilai ambang
        yang bisa menerima yang satu dan menolak yang lain.

        Maka lapisan ini tidak lagi menjawab seolah yakin. Kandidatnya
        disodorkan untuk dipilih pengguna, sehingga penggantian yang keliru
        tidak pernah masuk catatan tanpa sepengetahuannya.
        """
        teratas = self._store.cari_teratas(query, n=3)
        layak = [h for h in teratas if h.skor >= self.threshold]
        if not layak:
            skor = round(teratas[0].skor, 3) if teratas else 0.0
            return HasilMatch(status=StatusMatch.TIDAK_KETEMU, query=query, skor=skor)
        return self._tawarkan(query, [h.makanan.nama for h in layak], layak[0].makanan)

# Pembantu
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
