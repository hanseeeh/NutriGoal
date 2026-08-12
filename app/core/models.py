
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum

class Gender(str, Enum):
    PRIA = "pria"
    WANITA = "wanita"


class Aktivitas(str, Enum):
    RINGAN = "ringan"
    SEDANG = "sedang"
    BERAT = "berat"


class Goal(str, Enum):
    CUTTING = "cutting"
    BULKING = "bulking"

# Faktor pengali aktivitas -> TDEE.
FAKTOR_AKTIVITAS: dict[Aktivitas, float] = {
    Aktivitas.RINGAN: 1.375,
    Aktivitas.SEDANG: 1.55,
    Aktivitas.BERAT: 1.725,
}


@dataclass
class Profile:
    """Data diri untuk perhitungan BMR/TDEE."""
    gender: Gender
    umur: int          
    tinggi: float      
    berat: float
    aktivitas: Aktivitas

    def __post_init__(self) -> None:
        if self.umur <= 0 or self.umur > 120:
            raise ValueError(f"Umur tidak wajar: {self.umur}")
        if self.tinggi <= 0 or self.tinggi > 260:
            raise ValueError(f"Tinggi tidak wajar: {self.tinggi} cm")
        if self.berat <= 0 or self.berat > 400:
            raise ValueError(f"Berat tidak wajar: {self.berat} kg")

@dataclass
class NutritionTarget:
    """Hasil rule engine."""
    bmr: float
    tdee: float
    target_kalori: float
    protein_g: float
    lemak_g: float
    karbo_g: float
    goal: Goal


# ---- Food Matcher ----
@dataclass
class Makanan:
    """Satu entri makanan. Nilai gizi per 100 gram."""
    nama: str
    kalori: float
    protein_g: float
    lemak_g: float
    karbo_g: float
    alergen: list[str] = field(default_factory=list)


@dataclass
class KomponenKomposit:
    makanan: Makanan
    gram: float


# ---- Olahraga (MET) ----
@dataclass
class Olahraga:
    """Satu entri Compendium of Physical Activities 2011 (kode + MET + deskripsi)."""
    kode: str
    met: float
    kategori: str = ""
    deskripsi: str = ""


class StatusMatch(str, Enum):
    KETEMU = "ketemu"
    KOMPOSIT = "komposit"
    AMBIGU = "ambigu"
    TIDAK_KETEMU = "tidak_ketemu"


@dataclass
class HasilMatch:
    """Isi field bergantung status: KETEMU->makanan/skor, KOMPOSIT->komponen, AMBIGU->klarifikasi/opsi."""
    status: StatusMatch
    query: str
    makanan: Makanan | None = None
    skor: float | None = None
    komponen: list[KomponenKomposit] | None = None
    klarifikasi: str | None = None
    opsi: list[str] | None = None


# ---- NLU ----
class Intent(str, Enum):
    SET_PROFILE = "set_profile"      
    SET_GOAL = "set_goal"             
    LAPOR_MAKANAN = "lapor_makanan"
    LAPOR_OLAHRAGA = "lapor_olahraga"
    TANYA_KALORI = "tanya_kalori"
    CEK_PROGRESS = "cek_progress"      
    MINTA_MEALPLAN = "minta_mealplan"
    BUTUH_MOTIVASI = "butuh_motivasi"  
    FALLBACK = "fallback"             


@dataclass
class Entities:
    """Entitas dari pesan. Semua opsional; hanya terisi bila disebut."""
    gender: Gender | None = None
    umur: int | None = None
    tinggi: float | None = None
    berat: float | None = None
    target_berat: float | None = None
    aktivitas: Aktivitas | None = None
    goal: Goal | None = None
    makanan: str | None = None
    porsi: float | None = None
    olahraga: str | None = None
    durasi_jam: float | None = None


@dataclass
class NLUResult:
    intent: Intent
    entities: Entities
    teks_asli: str


# ---- Orkestrasi ----
@dataclass
class ProfilPengguna:
    """Profil sesi (lebih kaya dari Profile: + nama, alergi, target berat)."""
    nama: str | None = None
    gender: Gender | None = None
    umur: int | None = None
    tinggi: float | None = None
    berat: float | None = None 
    target_berat: float | None = None
    aktivitas: Aktivitas | None = None
    goal: Goal | None = None
    alergi: list[str] = field(default_factory=list)

    def lengkap_untuk_hitung(self) -> bool:
        return None not in (self.gender, self.umur, self.tinggi, self.berat, self.aktivitas)

    def arah_goal_dari_target(self) -> Goal | None:
        """Cutting/bulking otomatis dari berat vs target."""
        if self.berat is None or self.target_berat is None:
            return self.goal
        if self.target_berat < self.berat:
            return Goal.CUTTING
        if self.target_berat > self.berat:
            return Goal.BULKING
        return self.goal


@dataclass
class EstimasiWaktu:
    selisih_kg: float
    laju_kg_per_minggu: float
    minggu: float
    hari: int


@dataclass
class Progress:
    berat_awal: float
    berat_estimasi_sekarang: float
    target_berat: float
    persen: float
    sisa_kg: float


@dataclass
class Rekomendasi:
    makanan: Makanan
    alasan: str