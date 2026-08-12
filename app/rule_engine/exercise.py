
from __future__ import annotations
from pathlib import Path
from app.core.models import Olahraga
from app.food_matcher.loader import muat_olahraga

INDEKS_ID: dict[str, str] = {
    "jalan santai": "17190", "jalan cepat": "17220", "jalan kaki": "17200", "jalan": "17200",
    "jogging": "12020", "joging": "12020", "lari santai": "12020",
    "lari cepat": "12070", "sprint": "12090", "lari": "12030", "treadmill": "12030",
    "naik tangga": "17130",
    "sepeda statis": "02010", "bersepeda": "01015", "sepeda": "01015", "gowes": "01015",
    "renang cepat": "18230", "berenang": "18310", "renang": "18310",
    "gym": "02050", "nge-gym": "02050", "ngegym": "02050", "fitness": "02050",
    "angkat beban": "02050", "latihan beban": "02050",
    "push up": "02020", "sit up": "02020", "calisthenics": "02020",
    "plank": "02022", "squat": "02052", "hiit": "02040", "circuit": "02040",
    "dayung": "02070", "lompat tali": "02068", "skipping": "02068", "elliptical": "02048",
    "senam": "03015", "aerobik": "03015", "aerobic": "03015", "zumba": "03016",
    "yoga": "02150", "pilates": "02105",
    "badminton kompetitif": "15020", "badminton": "15030",
    "futsal": "15610", "sepak bola": "15610", "basket": "15055", "voli": "15720",
    "tenis meja": "15660", "pingpong": "15660", "tenis": "15675", "golf": "15255",
    "tinju": "15110", "boxing": "15110", "muay thai": "15430", "pencak silat": "15430",
    "silat": "15430", "karate": "15430", "taekwondo": "15430", "beladiri": "15430",
    "mendaki gunung": "17080", "mendaki": "17080", "hiking": "17080",
    "berkebun": "08245", "bersih bersih": "05010", "beres beres": "05010", "menyapu": "05010",
}


def hitung_kalori_olahraga(berat_kg: float, met: float, jam: float) -> float:
    """Kalori terbakar = MET x berat badan (kg) x durasi (jam)."""
    return met * berat_kg * jam


class OlahragaMatcher:
    """Cari MET dari nama olahraga: indeks Indonesia dulu, lalu deskripsi Compendium."""

    def __init__(self, path_csv: Path | str | None = None) -> None:
        self._daftar = muat_olahraga(path_csv) if path_csv else muat_olahraga()
        self._by_kode = {o.kode: o for o in self._daftar}
        self._alias = {k: v for k, v in INDEKS_ID.items() if v in self._by_kode}
        self._alias_keys = sorted(self._alias, key=len, reverse=True)  # frasa panjang menang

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
        for o in sorted(self._daftar, key=lambda o: len(o.deskripsi)):
            if o.deskripsi and o.deskripsi in q or (len(q) > 3 and q in o.deskripsi):
                return o
        return None