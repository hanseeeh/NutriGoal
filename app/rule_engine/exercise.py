
from __future__ import annotations
import csv
import difflib
import re
from pathlib import Path
from app.core.models import Olahraga
from app.food_matcher.loader import muat_olahraga

AMBANG_FUZZY = 0.85
PANJANG_MIN_FUZZY = 4

SELISIH_MET_TANYA = 3.0

KATA_INTENSITAS: tuple[str, ...] = (
    "santai", "pelan", "lambat", "ringan", "biasa", "sedang", "cepat", "kencang",
    "berat", "kompetitif", "pantai", "gunung", "statis", "indoor", "bebas",
)
_PERINGKAT_INTENSITAS = {k: i for i, k in enumerate(KATA_INTENSITAS)}

PILIHAN_SARAN = (
    "jalan kaki", "jalan cepat", "sepeda santai", "yoga", "renang",
    "badminton", "jogging", "basket", "futsal", "senam", "naik tangga",
    "skipping",
)

JUMLAH_SARAN = 5
MET_RINGAN, MET_BERAT = 4.5, 7.5

PATH_ALIAS = Path(__file__).resolve().parents[2] / "data" / "processed" / "olahraga_alias.csv"

def _muat_alias(path: Path | str = PATH_ALIAS) -> dict[str, str]:
    path = Path(path)
    if not path.exists():
        return {}
    with open(path, encoding="utf-8") as f:
        return {r["alias"].strip().lower(): r["kode"].strip()
                for r in csv.DictReader(f) if r.get("alias")}

INDEKS_ID = _muat_alias()

def hitung_kalori_olahraga(berat_kg: float, met: float, jam: float) -> float:
    return met * berat_kg * jam


def _label_varian(dasar: str, alias: list[str]) -> str:
    """Nama yang paling menjelaskan intensitas di antara alias satu kode.

    Satu kode bisa punya beberapa alias, mis. 15720 dipanggil "voli", "voli
    indoor", dan "voli santai". Yang dipilih adalah yang menyebut intensitas,
    karena itu yang sedang ditanyakan; kalau tak ada, pakai nama dasarnya.
    """
    def peringkat(a: str) -> int:
        return min((_PERINGKAT_INTENSITAS[k] for k in a.split()
                    if k in _PERINGKAT_INTENSITAS), default=len(KATA_INTENSITAS))

    terbaik = min(alias, key=lambda a: (peringkat(a), len(a)))
    return terbaik if peringkat(terbaik) < len(KATA_INTENSITAS) else f"{dasar} biasa"

class OlahragaMatcher:
    def __init__(self, path_csv: Path | str | None = None) -> None:
        self._daftar = muat_olahraga(path_csv) if path_csv else muat_olahraga()
        self._by_kode = {o.kode: o for o in self._daftar}
        self._alias = {k: v for k, v in INDEKS_ID.items() if v in self._by_kode}
        self._alias_keys = sorted(self._alias, key=len, reverse=True)
        self._alias_1kata = [k for k in self._alias if " " not in k]

    @property
    def daftar(self) -> list[Olahraga]:
        return self._daftar

    def cari(self, nama_mentah: str) -> Olahraga | None:
        q = " ".join(str(nama_mentah).lower().split())
        if not q:
            return None
        for kata in self._alias_keys:
            if kata in q:
                return self._by_kode[self._alias[kata]]
        pola = re.compile(rf"\b{re.escape(q)}\b")
        for o in sorted(self._daftar, key=lambda o: len(o.deskripsi)):
            if not o.deskripsi:
                continue
            if o.deskripsi in q or (len(q) > 3 and pola.search(o.deskripsi)):
                return o
        kode = self._fuzzy(q)
        return self._by_kode[kode] if kode else None

    def varian(self, nama_mentah: str, maks: int = 5) -> list[str]:
        """Pilihan intensitas untuk olahraga yang MET-nya berbeda jauh.

        Satu kata seperti "sepeda" menutupi MET 4,0 sampai 14,0 di Compendium,
        jadi menebak sendiri berarti selisih ratusan kalori per jam. Kembalikan
        daftar pilihan supaya intensitasnya ditanyakan, dan kosong bila
        pengguna sudah menyebut intensitasnya atau rentangnya memang sempit.
        """
        kata = str(nama_mentah).lower().split()
        if not kata or any(k in _PERINGKAT_INTENSITAS for k in kata):
            return []
        dasar = kata[0]
        per_kode: dict[str, list[str]] = {}
        for alias, kode in self._alias.items():
            if alias.split()[0] == dasar:
                per_kode.setdefault(kode, []).append(alias)
        if len(per_kode) < 2:
            return []
        mets = [self._by_kode[k].met for k in per_kode]
        if max(mets) - min(mets) < SELISIH_MET_TANYA:
            return []
        urut = sorted(per_kode.items(), key=lambda kv: self._by_kode[kv[0]].met)
        return [_label_varian(dasar, alias) for _, alias in urut][:maks]

    def _fuzzy(self, q: str) -> str | None:
        """Cocokkan nama olahraga secara longgar bila tidak ada padanan persis."""
        cocok = difflib.get_close_matches(q, self._alias_keys, n=1, cutoff=AMBANG_FUZZY)
        if cocok:
            return self._alias[cocok[0]]
        for kata in q.split():
            if len(kata) < PANJANG_MIN_FUZZY:
                continue
            cocok = difflib.get_close_matches(kata, self._alias_1kata, n=1,
                                              cutoff=AMBANG_FUZZY)
            if cocok:
                return self._alias[cocok[0]]
        return None


def saran_olahraga(matcher: "OlahragaMatcher", berat_kg: float,
                   jam: float = 1.0, maks: int = JUMLAH_SARAN) -> list[tuple[str, float, float]]:
    hasil = []
    dipakai = set()
    for nama in PILIHAN_SARAN:
        o = matcher.cari(nama)
        if o is None or o.kode in dipakai:
            continue
        dipakai.add(o.kode)
        hasil.append((nama, o.met, round(hitung_kalori_olahraga(berat_kg, o.met, jam), 0)))
    hasil.sort(key=lambda x: x[1])
    ringan = [x for x in hasil if x[1] < MET_RINGAN]
    sedang = [x for x in hasil if MET_RINGAN <= x[1] < MET_BERAT]
    berat = [x for x in hasil if x[1] >= MET_BERAT]
    campur = []
    for kelompok in (ringan, sedang, berat):
        campur.extend(kelompok[:2])
    sisa = [x for x in hasil if x not in campur]
    return (campur + sisa)[:maks]
