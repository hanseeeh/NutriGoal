
from __future__ import annotations
from app.core.models import (Goal, Intent, Makanan, NutritionTarget, Profile,
                             ProfilPengguna, StatusMatch)
from app.food_matcher.matcher import (KALORI_MAKS, KALORI_MIN, SUMBER_PENGGUNA,
                                      FoodMatcher, hitung_gizi_porsi)
from app.food_matcher.porsi import gram_takaran
from app.planner.mealplan import (KATEGORI_MENU, cari_di_kolam, ganti_item,
                                  kolam_peran, nama_menu, pengganti_otomatis,
                                  menu_sisa, opsi_slot, pilihan_lain,
                                  pokok_sanggup, susun_mealplan)
from app.planner.recommender import rekomendasikan
from app.llm import responder
from app.llm import templates as T
from app.llm.client import LLMError
from app.nlu.entity import (ANGKA_KATA, KATA_PORSI, _cari_porsi, cari_durasi_jam,
                            cari_takaran, ekstrak_makanan, ekstrak_olahraga,
                            pisah_makanan, pisah_takaran)
from app.nlu.nlu import analisis
from app.rule_engine.calculator import hitung_target
from app.rule_engine.exercise import (KATA_INTENSITAS, OlahragaMatcher,
                                      hitung_kalori_olahraga, saran_olahraga)
from app.rule_engine.guardrail import HasilGuardrail, periksa_asupan
from app.rule_engine.eligibility import HasilKelayakan, periksa_kelayakan
from app.rule_engine.progress import estimasi_waktu, hitung_progress

import re

KONFIRMASI_SKOR = 0.92
KATA_UNDO = (
    "salah", "batal", "bukan", "hapus", "keliru", "gajadi", "gak jadi", "ga jadi", "koreksi", "cancel", "undo"
)

KATA_TIDAK = {"tidak", "ga", "gak", "nggak", "ngga", "engga", "no", "skip", "nanti"}

KATA_YA = {
    "ya", "iya", "betul", "bener", "benar", "yoi", "yes", "yup", "iyaa"
}

KATA_SETUJU_TAMBAH = KATA_YA | {
    "oke", "ok", "okay", "boleh", "mau", "gas", "silakan", "silahkan", "tambah",
    "tambahkan", "tambahin", "simpan", "sip", "siap", "lanjut", "yuk",
}

KATA_TOLAK_TAMBAH = KATA_TIDAK | {
    "usah", "jangan", "udah", "sudah", "ga usah", "engga", "nope",
}


def _menyetujui_tambah(low: str) -> bool:
    return bool(KATA_SETUJU_TAMBAH & set(re.findall(r"[a-z]+", low)))


def _menolak_tambah(low: str) -> bool:
    return bool(KATA_TOLAK_TAMBAH & set(re.findall(r"[a-z]+", low)))

_POLA_GANTI = re.compile(
    r"\b(?:di)?gant\w*\b|\b(?:di)?tuk[ae]r\w*\b|\bubah\b|\bbosen\b|"
    r"\b(?:ga|gak|gk|nggak|ngga|tidak|tak|ndak)\s+(?:mau|suka|doyan)\b")

_POLA_PENGGANTI = re.compile(r"\b(?:jadi\w*|ke|pakai|pake|sama|dengan)\b")

ALIAS_SLOT = {"makan pagi": "sarapan", "siang": "makan siang", "malam": "makan malam"}

PERAN_DISEBUT = {
    "sayur": ("sayur",), "sayuran": ("sayur",), "sayurnya": ("sayur",),
    "buah": ("buah",), "buahan": ("buah",),
    "pokok": ("pokok",), "karbo": ("pokok",), "karbohidrat": ("pokok",),
    "protein": ("protein_hewani", "protein_nabati"),
    "lauk": ("protein_hewani", "protein_nabati"),
}

KATA_BUANG_GANTI = frozenset((
    "ganti", "gantiin", "gantinya", "diganti", "tukar", "tuker", "ditukar", "ubah",
    "aku", "saya", "gua", "gue", "gw", "ga", "gak", "gk", "nggak", "ngga", "tidak",
    "tak", "ndak", "mau", "suka", "doyan", "bosen", "aja", "saja", "deh", "dong",
    "nih", "sih", "yang", "itu", "jadi", "pengen", "pingin", "ingin",
))

MIN_POTONGAN_NAMA = 3

LAJU_MAKS_AMAN = 1.0

KATA_MEDIS = frozenset((
    "diabetes", "diabetesi", "hipertensi", "kolesterol", "maag", "gastritis",
    "tiroid", "ginjal", "kanker", "tumor", "stroke", "insulin", "obat",
    "suplemen", "penyakit", "gejala", "diagnosa", "diagnosis", "hamil",
    "menyusui", "operasi", "asam",
))

KATA_SISA_PORSI = frozenset((
    "ya", "yah", "aja", "saja", "deh", "dong", "nih", "sih", "kok", "jadi",
    "nya", "tadi", "yang", "itu", "jd", "oke", "ok",
))

_POLA_KG = re.compile(r"(\d+(?:[.,]\d+)?)\s*kg\b")
_POLA_RENTANG = re.compile(r"(\d+)\s*(minggu|bulan|hari)\b")
_MINGGU_PER = {"minggu": 1.0, "bulan": 4.345, "hari": 1.0 / 7.0}
_FRASA_WAKTU = (
    ("sehari", 1.0 / 7.0), ("per hari", 1.0 / 7.0),
    ("seminggu", 1.0), ("per minggu", 1.0),
    ("sebulan", 4.345), ("per bulan", 4.345),
    ("setahun", 52.0), ("per tahun", 52.0),
)


def _minggu_diminta(low: str) -> float | None:
    m = _POLA_RENTANG.search(low)
    if m:
        return int(m.group(1)) * _MINGGU_PER[m.group(2)]
    for frasa, minggu in _FRASA_WAKTU:
        if frasa in low:
            return minggu
    return None


def _laju_diminta(low: str) -> tuple[float, float] | None:
    m = _POLA_KG.search(low)
    minggu = _minggu_diminta(low)
    if not m or not minggu:
        return None
    kg = float(m.group(1).replace(",", "."))
    return kg, kg / minggu


def _hanya_porsi(low: str) -> float | None:
    porsi = _cari_porsi(low)
    if porsi is None:
        return None
    for kata in re.findall(r"[a-z]+", low):
        pokok = kata[:-3] if kata.endswith("nya") and len(kata) > 4 else kata
        if (pokok in KATA_PORSI or pokok in KATA_SISA_PORSI
                or pokok in ANGKA_KATA):
            continue
        return None
    return porsi

KATA_SISA_JATAH = frozenset((
    "sisa", "sisanya", "kekurangan", "memenuhi", "penuhi", "menutupi",
    "nutup", "nutupin", "tersisa",
))


def _minta_menu_sisa(low: str) -> bool:
    return bool(KATA_SISA_JATAH & set(re.findall(r"[a-z]+", low)))


KATA_SEMUA_MENU = frozenset((
    "semua", "seluruh", "sehari", "harian", "lengkap", "full", "penuh",
    "sekalian", "semuanya",
))


def _minta_semua_menu(low: str) -> bool:
    return bool(KATA_SEMUA_MENU & set(re.findall(r"[a-z]+", low)))


KATA_MENU_BARU = frozenset((
    "baru", "lain", "lainnya", "ulang", "acak", "random", "refresh",
    "semua", "seluruh",
))


_POLA_IKUT_MENU = re.compile(
    r"(?:sesuai|ikut\w*|samain|sama\s+(?:kayak|kaya|seperti|spt|dengan)|"
    r"kayak|kaya|seperti|spt)[^.!?]{0,40}"
    r"(?:rekomendasi\w*|menu\w*|saran\w*|list\w*|daftar\w*|"
    r"yang\s+(?:kamu|km|lu|kau)|kamu\s+(?:beri|kasih|sebut|bilang|tulis|buat))")

KATA_CATAT = frozenset((
    "catat", "catet", "catatin", "catatkan", "simpan", "simpen", "masukin",
    "masukkan", "log", "input", "hitung", "itung",
))

KATA_SETUJU_MENU = KATA_YA | {
    "oke", "ok", "okay", "oce", "sip", "siap", "gas", "boleh", "mau", "lanjut",
    "setuju", "deal", "aku", "saya", "gue", "gua", "itu", "ini", "yang", "aja",
    "saja", "deh", "dong", "sih", "nya", "yaudah", "udah", "dia", "makan",
    "makannya", "semua", "semuanya", "ambil", "pilih", "itulah", "sesuai",
}


def _satu(ditawarkan: list[int]) -> int | None:
    return ditawarkan[0] if len(ditawarkan) == 1 else None


def _minta_catat_menu(low: str) -> bool:
    kata = set(re.findall(r"[a-z]+", low))
    if not kata:
        return False
    if kata & KATA_CATAT:
        return True
    return kata <= KATA_SETUJU_MENU


KATA_OLAHRAGA = frozenset((
    "olahraga", "olah", "raga", "workout", "latihan", "kardio", "cardio",
    "gerak", "senam",
))

STEM_OLAHRAGA = (
    "olahraga", "olah", "raga", "workout", "latihan", "latih", "kardio",
    "cardio", "gerak", "senam", "aktivitas", "aktifitas", "aktiviti",
    "fisik", "gym", "fitness", "fitnes", "sport", "exercise", "bergerak",
)

FRASA_OLAHRAGA = ("olah raga", "work out", "bakar kalori", "bakar kkal",
                  "buang kalori", "aktivitas fisik")

KATA_MINTA_DAFTAR = frozenset((
    "rekomendasi", "rekomendasiin", "rekomendasikan", "saran", "sarankan",
    "saranin", "pilihan", "opsi",
))

KATA_KONTEKS_MAKANAN = frozenset((
    "makan", "makanan", "makanannya", "menu", "menunya", "sarapan", "cemilan",
    "camilan", "snack", "minum", "minuman", "gizi", "lauk", "porsi",
))


def _soal_olahraga(low: str) -> bool:
    if any(f in low for f in FRASA_OLAHRAGA):
        return True
    return any(k.startswith(a) for k in re.findall(r"[a-z]+", low)
               for a in STEM_OLAHRAGA)


def _soal_makanan(low: str) -> bool:
    return bool(KATA_KONTEKS_MAKANAN & set(re.findall(r"[a-z]+", low)))


def _minta_daftar(low: str) -> bool:
    return bool(KATA_MINTA_DAFTAR & set(re.findall(r"[a-z]+", low)))

KATA_LAIN = frozenset((
    "lain", "lainnya", "lagi", "selain", "beda", "berbeda", "alternatif",
    "opsi", "pilihan", "baru",
))


KATA_JAWABAN_PENDEK = (KATA_YA | KATA_TIDAK | set(KATA_UNDO) | {
    "dulu", "deh", "aja", "saja", "dong", "sih", "ya", "yah", "oke", "ok",
    "nanti", "entar", "ntar", "lain", "kali",
})


def _hanya_kata_jawaban(low: str) -> bool:
    """Pesan yang isinya cuma kata jawaban, mis. "skip" atau "ga dulu deh".

    "skip" adalah penolakan, tapi juga nama olahraga lompat tali, sehingga
    menolak sesuatu sempat dibaca sebagai melaporkan olahraga.
    """
    kata = set(re.findall(r"[a-z]+", low))
    return bool(kata) and kata <= KATA_JAWABAN_PENDEK


def _opsi_dipilih(teks: str, opsi: list[str] | None) -> str | None:
    """Jawaban yang persis salah satu pilihan dipakai apa adanya.

    Nama di basis data memuat koma, mis. "ayam goreng kentucky, paha", dan
    koma itu juga pemisah antar makanan. Jawaban seperti itu dulu dipecah jadi
    dua makanan yang dua-duanya ambigu, sehingga pertanyaannya terulang terus.
    """
    jawab = " ".join(str(teks).lower().split())
    for n in opsi or ():
        if " ".join(str(n).lower().split()) == jawab:
            return n
    return None


def _minta_yang_lain(low: str) -> bool:
    return bool(KATA_LAIN & set(re.findall(r"[a-z]+", low)))


KATA_SARAN = frozenset((
    "apa", "apaan", "saran", "rekomendasi", "rekomendasiin", "bagus", "enak",
    "enaknya", "cocok", "sebaiknya", "baiknya", "pilihan",
))

POLA_TAMBAH_DATABASE = re.compile(
    r"\b(?:tambah\w*|nambah\w*|daftar\w*|input)\b[^.!?]{0,24}"
    r"\b(?:database|databasenya|basis\s+data|data|db)\b"
    r"|\b(?:database|basis\s+data)\b[^.!?]{0,24}"
    r"\b(?:tambah\w*|nambah\w*|baru|gimana|caranya)\b")

POLA_SIAPA_KAMU = re.compile(
    r"\b(?:siapa\s+(?:kamu|km|kau|anda)|kamu\s+siapa|nama\s*(?:mu|kamu)\s*siapa)\b"
    r"|\b(?:apa|buat apa)\s+(?:fungsi|gunanya|kegunaan|guna)\s*(?:mu|kamu|nya)?\b"
    r"|\bkamu\s+(?:bisa|buat)\s+apa\b|\bbisa\s+apa\s+(?:aja|saja)\b")

POLA_SIAPA_SAYA = re.compile(
    r"\b(?:siapa\s+(?:saya|aku|gua|gue|gw)|(?:saya|aku|gua|gue|gw)\s+siapa)\b"
    r"|\bnama\s*(?:ku|saya|aku)\s*siapa\b|\bdata\s*(?:ku|saya|aku)\s*apa\b")


KATA_TANYA_OLAHRAGA = frozenset((
    "kalau", "kalo", "gimana", "gmn", "bagaimana", "ya", "yah", "nih", "sih",
    "dong", "aku", "saya", "gua", "gue", "gw", "itu", "juga", "untuk", "buat",
    "berapa", "kalori", "kalorinya", "makan", "makanan", "kkal", "hari", "ini",
    "ada", "adakah", "punya", "gak", "ga", "gk", "nggak", "ngga", "tidak",
    "apakah", "emang", "emangnya", "bisa", "boleh",
))

KATA_TANYA = frozenset(("gimana", "gmn", "bagaimana", "berapa", "apakah",
                        "ada", "adakah", "punya"))


def _sapa_nama(nama: str | None, teks: str) -> str:
    bersih = (nama or "").strip()
    if not bersih or not teks:
        return teks
    if re.match(rf"{re.escape(bersih)}\b", teks, re.I):
        return teks
    awal = teks[0].lower() if teks[0].isupper() else teks[0]
    return f"{bersih}, {awal}{teks[1:]}"


def _tanya_soal_olahraga(low: str) -> bool:
    kata = set(re.findall(r"[a-z]+", low))
    return bool(kata & KATA_TANYA) or bool(kata & KATA_SARAN)


def _minta_saran_olahraga(low: str) -> bool:
    kata = set(re.findall(r"[a-z]+", low))
    return _soal_olahraga(low) and bool(kata & KATA_SARAN)


def _minta_menu_baru(teks: str) -> bool:
    return bool(KATA_MENU_BARU & set(re.findall(r"[a-z]+", teks.lower())))


def _kata_sebut(low: str) -> set[str]:
    kata = set(re.findall(r"[a-z]+", low))
    return kata | {k[:-3] for k in kata if k.endswith("nya") and len(k) > 5}


def _potongan_nama(nama: str) -> set[str]:
    return {w for w in nama.lower().split() if len(w) >= MIN_POTONGAN_NAMA}

def _belah_ganti(low: str) -> tuple[str, str]:
    m = _POLA_PENGGANTI.search(low)
    return (low[:m.start()], low[m.end():]) if m else (low, "")

def _sisa_koreksi(teks: str) -> str:
    t = teks.lower()
    for k in (*KATA_UNDO, "makan", "harusnya", "maksudnya", "yang", "itu"):
        t = t.replace(k, " ")
    t = re.sub(r"[,.!?-]", " ", t)
    return " ".join(t.split()).strip()

class Sesi:
    def __init__(self, matcher: FoodMatcher, pakai_llm: bool = True,
                 matcher_olahraga: OlahragaMatcher | None = None) -> None:
        self.matcher = matcher
        self.matcher_olahraga = matcher_olahraga or OlahragaMatcher()
        self.pakai_llm = pakai_llm
        self.profil = ProfilPengguna()
        self._profile: Profile | None = None
        self.target: NutritionTarget | None = None
        self.goal: Goal | None = None
        self.perlu_dokter = False
        self.rujuk: HasilKelayakan | None = None
        self.target_tak_aman: bool = False
        self._klarifikasi_makanan: tuple | None = None
        self._konfirmasi_makanan: tuple | None = None
        self._olahraga_menunggu: tuple | None = None
        self._mealplan = None
        self._ganti_menunggu: tuple | None = None
        self._slot_dicatat: set[str] = set()
        self._menu_ditawarkan: list[int] = []
        self._tanya_slot_menu = False
        self._saran_olahraga_lalu: list[str] = []
        self._sisa_ditawarkan = None
        self.opsi_balasan: list[str] = []
        self._tanya_slot_catat = False
        self._tambah_makanan: tuple | None = None
        self._makanan_baru: list[tuple[str, float]] = []
        self._makanan_pribadi: dict[str, Makanan] = {}
        self._catatan_hari: list[tuple[str, float]] = []
        self._olahraga_hari: list[tuple[str, float, float]] = []
        self.total_kalori_hari_ini = 0.0
        self.total_olahraga_hari_ini = 0.0
        self.akumulasi_selisih_kkal = 0.0
        self.hari = 1

    @property
    def net_kalori_hari_ini(self) -> float:
        return self.total_kalori_hari_ini - self.total_olahraga_hari_ini

    def _sisa_jatah(self) -> float | None:
        return (self.target.target_kalori - self.net_kalori_hari_ini) if self.target else None

    def set_profil(self, profil: ProfilPengguna) -> None:
        self.profil = profil
        self.goal = profil.arah_goal_dari_target() or profil.goal or Goal.CUTTING
        if profil.lengkap_untuk_hitung():
            self.rujuk = periksa_kelayakan(profil.umur, profil.berat, profil.tinggi)
            self.perlu_dokter = not self.rujuk.layak
            if self.rujuk.layak:
                self.target_tak_aman = self._target_tak_aman(profil)
                if self.target_tak_aman:
                    profil.target_berat = None
                self._profile = Profile(profil.gender, profil.umur, profil.tinggi, profil.berat, profil.aktivitas)
                self.target = hitung_target(self._profile, self.goal)

    def _target_tak_aman(self, profil: ProfilPengguna) -> bool:
        """Gerbang kelayakan hanya memeriksa berat SEKARANG. Tanpa pemeriksaan
        ini, pengguna ber-BMI sehat bisa menyusun rencana menuju berat yang
        justru underweight dan sistem diam saja."""
        if not (profil.target_berat and profil.tinggi and profil.umur):
            return False
        return not periksa_kelayakan(profil.umur, profil.target_berat,
                                     profil.tinggi).layak

    def _pesan_rujuk_dokter(self) -> str:
        kategori = self.rujuk.kategori if self.rujuk else "khusus"
        alasan = self.rujuk.alasan if self.rujuk else "kondisi khusus"
        return self._balas_llm(lambda: responder.balas_rujuk_dokter(kategori),
                               T.rujuk_dokter(alasan))

    def _cek_guardrail(self) -> HasilGuardrail | None:
        if not (self._profile and self.goal and self.target):
            return None
        return periksa_asupan(self._profile, self.goal, self.net_kalori_hari_ini)

    def _balas_guardrail(self, g: HasilGuardrail) -> str:
        return self._balas_llm(lambda: responder.balas_penolakan(g.alasan, g.batas_bawah, g.batas_atas),
                               T.guardrail(g.alasan, g.batas_bawah, g.batas_atas))

    def sambutan(self) -> list[str]:
        if self.perlu_dokter:
            return [self._pesan_rujuk_dokter()]
        if not self.target:
            return [T.butuh_data()]
        return [
            self._pesan_onboarding(None),
            T.catatan_perkiraan(),
            self._pesan_rekomendasi(),
            T.ajakan_mulai(),
        ]

    def sambutan_cepat(self) -> list[str]:
        if self.perlu_dokter:
            return [self._pesan_rujuk_dokter()]
        if not self.target:
            return [T.butuh_data()]
        return [self._pesan_onboarding(None), T.catatan_perkiraan(),
                T.ajakan_mulai()]

    def saran_makanan(self) -> str:
        return self._pesan_rekomendasi()

    def pesan(self, teks: str) -> str:
        low = teks.lower().strip()
        if not re.search(r"[a-z0-9]", low):
            return T.pesan_kosong()
        if self.perlu_dokter:
            return self._pesan_rujuk_dokter()
        self.opsi_balasan = []
        ditawarkan, self._menu_ditawarkan = self._menu_ditawarkan, []
        sisa_ditawarkan, self._sisa_ditawarkan = self._sisa_ditawarkan, None
        tanya_slot, self._tanya_slot_catat = self._tanya_slot_catat, False
        tanya_menu, self._tanya_slot_menu = self._tanya_slot_menu, False

        if tanya_menu:
            jawab = self._jawaban_pilih_menu(low)
            if jawab is not None:
                return jawab

        porsi_baru = _hanya_porsi(low)
        if porsi_baru is not None:
            self._klarifikasi_makanan = None
            self._konfirmasi_makanan = None
            if not self._catatan_hari:
                return T.porsi_tanpa_catatan()
            return self._koreksi_porsi(porsi_baru)

        hasil = analisis(teks)

        if self._tambah_makanan is not None:
            balasan = self._lanjut_tambah_makanan(teks, low)
            if balasan is not None:
                return balasan

        if self._klarifikasi_makanan is not None:
            lapor, porsi_ingat, satuan_ingat, opsi_ingat = self._klarifikasi_makanan
            self._klarifikasi_makanan = None
            dipilih = _opsi_dipilih(teks, opsi_ingat)
            if dipilih is not None:
                return self._proses_makanan_nama(dipilih, porsi_ingat, lapor,
                                                 paksa=True, satuan=satuan_ingat)
            if self._masih_soal_makanan(teks, hasil):
                takaran = cari_takaran(low)
                return self._proses_makanan_nama(
                    ekstrak_makanan(teks) or teks.strip(),
                    takaran[0] if takaran else porsi_ingat, lapor,
                    satuan=takaran[1] if takaran else satuan_ingat)

        if self._olahraga_menunggu is not None:
            balasan = self._lanjut_olahraga(teks)
            if balasan is not None:
                return balasan

        if self._ganti_menunggu is not None:
            balasan = self._lanjut_ganti(teks)
            if balasan is not None:
                return balasan

        if self._mealplan is not None and _POLA_GANTI.search(low):
            balasan = self._pesan_ganti_menu(teks)
            if balasan is not None:
                return balasan

        if _POLA_IKUT_MENU.search(low):
            if self._mealplan is None:
                return self._pesan_mealplan(teks)
            return self._pesan_ikut_menu(teks, _satu(ditawarkan))

        if self._konfirmasi_makanan is not None:
            nama, porsi, satuan, saran = self._konfirmasi_makanan
            self._konfirmasi_makanan = None
            if low in KATA_YA or _opsi_dipilih(teks, [saran]) is not None:
                return self._proses_makanan_nama(saran, porsi, True, paksa=True,
                                                 satuan=satuan)
            if self._masih_soal_makanan(teks, hasil):
                koreksi = _sisa_koreksi(teks) or teks.strip()
                takaran = cari_takaran(koreksi.lower())
                return self._proses_makanan_nama(
                    ekstrak_makanan(koreksi) or koreksi,
                    takaran[0] if takaran else porsi, True,
                    satuan=takaran[1] if takaran else satuan)

        if self._catatan_hari and any(k in low for k in KATA_UNDO):
            return self._undo_lalu_koreksi(teks)

        if sisa_ditawarkan is not None and _minta_catat_menu(low):
            return self._catat_menu_sisa(sisa_ditawarkan)

        if ditawarkan and _minta_catat_menu(low):
            return self._pesan_ikut_menu(teks, _satu(ditawarkan))

        if tanya_slot and self._slot_disebut(low) is not None:
            return self._pesan_ikut_menu(teks)

        if POLA_TAMBAH_DATABASE.search(low):
            return T.cara_tambah_makanan()

        if POLA_SIAPA_KAMU.search(low):
            return f"{T.siapa_kamu()}\n\n{T.bisa_apa()}"

        if POLA_SIAPA_SAYA.search(low):
            return T.siapa_saya(self.profil)

        if (self.profil.berat and _tanya_soal_olahraga(low)
                and not _soal_makanan(low) and not _minta_daftar(low)):
            satu = self._olahraga_ditanya(low)
            if satu is not None:
                return satu

        if self.profil.berat and _minta_saran_olahraga(low):
            return self._pesan_saran_olahraga(_minta_yang_lain(low))

        if (self.profil.berat and self._saran_olahraga_lalu
                and _minta_yang_lain(low) and not _soal_makanan(low)):
            return self._pesan_saran_olahraga(True)

        if (_minta_menu_sisa(low) and _soal_makanan(low)
                and not _soal_olahraga(low)):
            return self._pesan_menu_sisa()

        if KATA_MEDIS & set(re.findall(r"[a-z]+", low)):
            return T.luar_cakupan()

        laju = _laju_diminta(low)
        if laju and laju[1] > LAJU_MAKS_AMAN:
            return T.laju_tak_aman(laju[0], laju[1], LAJU_MAKS_AMAN)

        intent = hasil.intent

        if intent in (Intent.BUTUH_MOTIVASI, Intent.FALLBACK):
            kegiatan = self._coba_kegiatan(hasil)
            if kegiatan is not None:
                return kegiatan
            return self._balas_llm(lambda: responder.balas_motivasi(teks), T.motivasi())

        if intent == Intent.MINTA_MEALPLAN:
            if self.profil.berat and _soal_olahraga(low) and not _soal_makanan(low):
                return self._pesan_saran_olahraga(_minta_yang_lain(low))
            return self._pesan_mealplan(teks)

        if intent == Intent.CEK_PROGRESS:
            return self.progress_hari_ini()

        if intent == Intent.LAPOR_OLAHRAGA:
            return self._proses_olahraga(hasil)

        if intent in (Intent.LAPOR_MAKANAN, Intent.TANYA_KALORI):
            if (intent == Intent.LAPOR_MAKANAN and self._mealplan is None
                    and _POLA_GANTI.search(low)):
                return T.ganti_menu_belum_ada()
            return self._proses_makanan(hasil, lapor=(intent == Intent.LAPOR_MAKANAN))

        if intent in (Intent.SET_PROFILE, Intent.SET_GOAL):
            if not self.target:
                return T.lengkapi_via_form()
            if self._bawa_data_diri(hasil.entities, low):
                return f"{T.ubah_profil_via_form()}\n\n{self._pesan_onboarding(None)}"
            return self._pesan_onboarding(None)
        return T.tidak_paham()

    def _lanjut_tambah_makanan(self, teks: str, low: str) -> str | None:
        nama, porsi, satuan, ditanya = self._tambah_makanan
        if any(k in low for k in KATA_UNDO) or _menolak_tambah(low):
            self._tambah_makanan = None
            return T.tambah_batal(nama)
        angka = re.search(r"\d+(?:[.,]\d+)?", low)
        if angka is None:
            if not ditanya and _menyetujui_tambah(low):
                self._tambah_makanan = (nama, porsi, satuan, True)
                return T.tanya_kalori_tambah(nama)
            self._tambah_makanan = None
            return None
        nilai = float(angka.group(0).replace(",", "."))
        if not KALORI_MIN <= nilai <= KALORI_MAKS:
            return T.tambah_tak_wajar(nilai, KALORI_MIN, KALORI_MAKS)
        self._tambah_makanan = None
        self.tambah_makanan_pribadi(nama, nilai)
        self._makanan_baru.append((nama, nilai))
        lanjut = self._proses_makanan_nama(nama, porsi, True, paksa=True, satuan=satuan)
        return f"{T.tambah_tersimpan(nama, nilai)}\n{lanjut}"

    def _pesan_saran_olahraga(self, lanjut: bool) -> str:
        """Saran olahraga, dengan yang sudah disodorkan tidak diulang.

        Permintaan "ada saran lain" dulu dijawab daftar yang persis sama,
        karena tidak ada yang mengingat apa yang sudah disebut.
        """
        if not lanjut:
            self._saran_olahraga_lalu = []
        daftar = saran_olahraga(self.matcher_olahraga, self.profil.berat,
                                kecuali=set(self._saran_olahraga_lalu))
        if not daftar:
            return T.saran_olahraga_habis()
        self._saran_olahraga_lalu.extend(n for n, _, _ in daftar)
        self.opsi_balasan = [n for n, _, _ in daftar]
        return T.saran_olahraga(self.profil.nama, daftar, self.profil.berat)

    def _olahraga_ditanya(self, low: str) -> str | None:
        kata = [w for w in re.findall(r"[a-z]+", low)
                if w not in KATA_SARAN and w not in KATA_TANYA_OLAHRAGA]
        for n in range(2, 0, -1):
            for i in range(len(kata) - n + 1):
                frasa = " ".join(kata[i:i + n])
                o = self.matcher_olahraga.cari(frasa)
                if o is not None and frasa not in KATA_OLAHRAGA:
                    kkal = hitung_kalori_olahraga(self.profil.berat, o.met, 1.0)
                    return T.olahraga_info(frasa, kkal, self.profil.nama)
        return None

    def _bawa_data_diri(self, ent, low: str) -> bool:
        if any(getattr(ent, k) is not None for k in
               ("berat", "tinggi", "umur", "target_berat", "gender", "aktivitas")):
            return True
        return bool(re.search(r"\d", low))

    def _koreksi_porsi(self, porsi: float) -> str:
        nama, _ = self._catatan_hari[-1]
        self._undo_makanan()
        return self._proses_makanan_nama(nama, porsi, True, paksa=True)

    def catat_makanan(self, nama: str, porsi: float = 1.0,
                      satuan: str | None = None) -> dict:
        info = self._lihat_makanan(nama, porsi, satuan)
        if info["status"] == "ok":
            self.total_kalori_hari_ini += info["kalori"]
            self._catatan_hari.append((info["nama"], info["kalori"]))
            info["sisa"] = self._sisa_jatah()
        return info

    def catat_olahraga(self, nama: str, jam: float) -> dict:
        o = self.matcher_olahraga.cari(nama)
        if o is None:
            return {"status": "tidak_ketemu", "query": nama}
        if not self.profil.berat:
            return {"status": "tanpa_berat", "nama": nama}
        kalori = round(hitung_kalori_olahraga(self.profil.berat, o.met, jam), 1)
        self.total_olahraga_hari_ini += kalori
        self._olahraga_hari.append((nama, jam, kalori))
        return {"status": "ok", "nama": nama, "met": o.met, "deskripsi": o.deskripsi,
                "jam": jam, "kalori": kalori, "sisa": self._sisa_jatah()}

    def tutup_hari(self) -> str:
        g = self._cek_guardrail()
        peringatan = None if (g is None or g.aman) else g.alasan
        if self.target:
            self.akumulasi_selisih_kkal += (self.target.tdee - self.net_kalori_hari_ini)
        pesan = self.progress_hari_ini()
        if peringatan:
            pesan = T.dengan_peringatan(peringatan, pesan)
        self.total_kalori_hari_ini = 0.0
        self.total_olahraga_hari_ini = 0.0
        self._catatan_hari.clear()
        self._olahraga_hari.clear()
        self._mealplan = None
        self._ganti_menunggu = None
        self._slot_dicatat.clear()
        self._menu_ditawarkan = []
        self._tanya_slot_catat = False
        self.hari += 1
        return pesan

    def _status_kalori(self) -> str | None:
        if not self.target:
            return None
        return T.status_kalori(self.total_kalori_hari_ini, self.total_olahraga_hari_ini,
                               self.net_kalori_hari_ini, self._sisa_jatah(),
                               self.target.target_kalori)

    def progress_hari_ini(self) -> str:
        status = self._status_kalori()
        if not (self.target and self.profil.target_berat and self.profil.berat):
            return status or T.progress_belum_lengkap()
        prog = hitung_progress(self.profil.berat, self.profil.target_berat, self.akumulasi_selisih_kkal)
        berat = self._balas_llm(lambda: responder.balas_progress(prog, self.goal), T.progress(prog, self.goal))
        return f"{status}\n{berat}"

    def _proses_makanan(self, hasil, lapor: bool) -> str:
        segmen = pisah_takaran(hasil.teks_asli)
        if len(segmen) >= 2:
            return self._proses_multi_makanan(segmen, lapor)
        nama = hasil.entities.makanan or ekstrak_makanan(hasil.teks_asli)
        if not nama:
            return T.makanan_belum_disebut()
        takaran = cari_takaran(hasil.teks_asli.lower())
        porsi = takaran[0] if takaran else (hasil.entities.porsi or 1.0)
        satuan = takaran[1] if takaran else None
        return self._proses_makanan_nama(nama, porsi, lapor, satuan=satuan)

    def _proses_multi_makanan(self, segmen: list, lapor: bool) -> str:
        """Satu pesan berisi beberapa makanan.

        Jalur ini dulu memakai `catat_makanan` langsung, sehingga hasil yang
        belum pasti ikut tercatat tanpa ditanya: `ayam kecap` masuk sebagai
        `semur ayam kecap`. Yang belum pasti sekarang ditahan, bukan dicatat.
        """
        dicatat, perlu_pastikan, gagal = [], [], []
        for nama, porsi, satuan in segmen:
            info = self._lihat_makanan(nama, porsi, satuan)
            if info["status"] == "tidak_ketemu":
                gagal.append(nama)
            elif info["status"] == "ambigu":
                perlu_pastikan.append((nama, info["opsi"], porsi, satuan))
            elif info["skor"] < KONFIRMASI_SKOR and not info["perkiraan"]:
                perlu_pastikan.append((nama, [info["nama"]], porsi, satuan))
            else:
                if lapor:
                    self._simpan(info["nama"], info["kalori"])
                dicatat.append((info["nama"], info["kalori"]))
        if not dicatat and not perlu_pastikan:
            return T.multi_kosong()
        if perlu_pastikan:
            self._klarifikasi_makanan = (lapor, perlu_pastikan[0][2],
                                         perlu_pastikan[0][3],
                                         list(perlu_pastikan[0][1]))
            self.opsi_balasan = list(perlu_pastikan[0][1])
        rincian = ", ".join(f"{n} ({k:.0f} kkal)" for n, k in dicatat)
        total = sum(k for _, k in dicatat)
        pakai_target = lapor and self.target is not None and dicatat
        return T.multi_makanan(
            rincian, total,
            self._sisa_jatah() if pakai_target else None,
            self.target.target_kalori if pakai_target else None,
            gagal, [(n, o) for n, o, _, _ in perlu_pastikan])

    def _simpan(self, nama: str, kalori: float) -> None:
        self.total_kalori_hari_ini += kalori
        self._catatan_hari.append((nama, kalori))

    def _proses_makanan_nama(self, nama: str, porsi: float, lapor: bool,
                             paksa: bool = False, satuan: str | None = None) -> str:
        info = self._lihat_makanan(nama, porsi, satuan)

        if info["status"] == "tidak_ketemu":
            if lapor:
                self._tambah_makanan = (info["query"], porsi, satuan, False)
                self.opsi_balasan = list(T.JAWAB_TAMBAH)
                return T.tawarkan_tambah(info["query"])
            return self._balas_llm(lambda: responder.balas_tidak_ketemu(info["query"]),
                                   T.makanan_tidak_ketemu(info["query"]))
        if info["status"] == "ambigu":
            self._klarifikasi_makanan = (lapor, porsi, satuan, list(info["opsi"]))
            self.opsi_balasan = list(info["opsi"])
            return T.makanan_ambigu(info["klarifikasi"], info["opsi"])
        if not lapor:
            return T.cek_kalori(info["nama"], info["kalori"])

        if not paksa and not info["perkiraan"] and info["skor"] < KONFIRMASI_SKOR:
            self._konfirmasi_makanan = (nama, porsi, satuan, info["nama"])
            self.opsi_balasan = [info["nama"]]
            return T.konfirmasi(info["nama"], info["kalori"])

        self._simpan(info["nama"], info["kalori"])
        sisa = self._sisa_jatah()
        if sisa is None:
            return T.lapor_makanan_tanpa_target(info["nama"], info["kalori"])
        if info["perkiraan"]:
            return T.lapor_makanan_perkiraan(info["nama"], info["kalori"], sisa,
                                             self.target.target_kalori)
        if self.goal == Goal.BULKING:
            g = self._cek_guardrail()
            if g and not g.aman:
                return self._balas_guardrail(g)
        return self._balas_llm(
            lambda: responder.balas_lapor_makanan(
                info["nama"], info["kalori"], self.net_kalori_hari_ini,
                self.target.target_kalori, sisa),
            T.lapor_makanan(info["nama"], info["kalori"], sisa, self.target.target_kalori))

    def _undo_makanan(self) -> tuple[str, str]:
        nama, kalori = self._catatan_hari.pop()
        self.total_kalori_hari_ini -= kalori
        return nama, T.undo(nama, kalori, self._sisa_jatah() if self.target else None)

    def _undo_lalu_koreksi(self, teks: str) -> str:
        dihapus, balasan = self._undo_makanan()
        koreksi = _sisa_koreksi(teks)
        nama = ekstrak_makanan(koreksi) if koreksi else None
        if not nama or nama == dihapus.lower():
            return balasan
        return f"{balasan}\n{self._proses_makanan_nama(nama, 1.0, True)}"

    def _masih_soal_makanan(self, teks: str, hasil) -> bool:
        if len(pisah_makanan(teks)) >= 2:
            return False
        if hasil.intent not in (Intent.LAPOR_MAKANAN, Intent.TANYA_KALORI,
                                Intent.FALLBACK):
            return False
        nama = ekstrak_makanan(teks) or teks.strip()
        return self.matcher.cari(nama).status is not StatusMatch.TIDAK_KETEMU

    def _proses_olahraga(self, hasil) -> str:
        nama = hasil.entities.olahraga
        jam = hasil.entities.durasi_jam
        if not nama:
            return T.olahraga_minta_jenis()
        nama = self._lengkapi_intensitas(nama, hasil.teks_asli)
        opsi = self.matcher_olahraga.varian(nama)
        if opsi:
            self._olahraga_menunggu = (nama, jam)
            self.opsi_balasan = list(opsi)
            return T.olahraga_minta_varian(nama, opsi)
        return self._olahraga_lanjutkan(nama, jam)

    def _lanjut_olahraga(self, teks: str) -> str | None:
        """Jawaban atas pertanyaan intensitas atau durasi olahraga.

        Dulu pertanyaan durasi tidak menyimpan apa pun, jadi dijawab '30 menit'
        pun jenis olahraganya sudah hilang dan bot bertanya lagi dari awal.

        Kembalikan None bila pesannya ternyata bukan jawaban sama sekali,
        supaya pengguna yang ganti topik tidak dipaksa menjawab dulu.
        """
        nama, jam = self._olahraga_menunggu
        self._olahraga_menunggu = None
        sisa = ekstrak_olahraga(teks)
        if self._olahraga_lain(nama, sisa):
            return None
        jam_baru = cari_durasi_jam(teks)
        pilihan = self._varian_dijawab(nama, sisa)
        if jam_baru is None and pilihan is None:
            return None
        return self._olahraga_lanjutkan(pilihan or nama, jam_baru or jam)

    def _olahraga_lain(self, nama: str, sisa: str | None) -> bool:
        """Jawaban yang dibuka nama olahraga lain berarti ganti topik.

        Diperiksa sebelum durasi, karena "abis voli" lalu "gua abis lari cepat
        1 jam" sempat mencatat voli selama 1 jam: durasinya terbaca sementara
        nama olahraganya masih yang lama. Kata intensitas tidak pernah menamai
        olahraga sendirian, jadi "pantai" atau "cepat" tetap dibaca sebagai
        jawaban.
        """
        if not sisa:
            return False
        awal = sisa.split()[0]
        if awal in KATA_INTENSITAS:
            return False
        return awal != nama.split()[0] and self.matcher_olahraga.cari(awal) is not None

    def _lengkapi_intensitas(self, nama: str, teks: str) -> str:
        """Kembalikan kata intensitas yang ditulis pengguna tapi dibuang NLU.

        Pengenal entitas memotong nama olahraga di kata pertama, sehingga
        "sepeda cepat 30 menit" masuk sebagai "sepeda" dan dihitung MET 7,5
        alih-alih 14,0. Diperbaiki di sini supaya lapisan NLU tidak berubah.
        """
        lengkap = ekstrak_olahraga(teks) or ""
        if not lengkap.startswith(nama + " "):
            return nama
        tambahan = lengkap[len(nama):].split()
        return lengkap if any(k in KATA_INTENSITAS for k in tambahan) else nama

    def _varian_dijawab(self, nama: str, sisa: str | None) -> str | None:
        """Nama olahraga hasil menggabung pertanyaan dengan jawabannya.

        Pencocokan olahraga memakai substring, jadi 'sepeda' apa pun selalu
        ketemu dan jawaban ngawur seperti 'makan nasi goreng' sempat jadi nama
        olahraga 'sepeda makan nasi goreng'. Jawaban hanya diterima kalau
        menyebut intensitas, atau memang menunjuk kode MET yang berbeda.
        """
        if not sisa:
            return None
        kata = sisa.split()
        dasar = nama.split()[0]
        punya_intensitas = any(k in KATA_INTENSITAS for k in kata)
        gabung = sisa if kata[0] == dasar else f"{dasar} {sisa}"
        baru = self.matcher_olahraga.cari(gabung)
        if baru is None:
            return None
        if punya_intensitas:
            return gabung
        asal = self.matcher_olahraga.cari(nama)
        return gabung if asal is None or baru.kode != asal.kode else None

    def _coba_kegiatan(self, hasil) -> str | None:
        """Laporan kegiatan yang tidak dikenali penggolong niat.

        Penggolong hanya hafal kosakata olahraga, sehingga "abis nyetrika 1
        jam" jatuh ke obrolan biasa. Nama yang benar-benar ada di Compendium
        tetap diperlakukan sebagai laporan kegiatan.
        """
        low = " ".join(hasil.teks_asli.lower().split())
        if "?" in hasil.teks_asli or _tanya_soal_olahraga(low):
            return None
        if _hanya_kata_jawaban(low):
            return None
        nama = ekstrak_olahraga(hasil.teks_asli)
        if not nama or self.matcher_olahraga.cari(nama) is None:
            return None
        hasil.entities.olahraga = nama
        hasil.entities.durasi_jam = cari_durasi_jam(hasil.teks_asli)
        return self._proses_olahraga(hasil)

    def _kegiatan_olahraga(self, nama: str) -> bool:
        """Compendium memuat kegiatan sehari-hari seperti membaca dan menyetrika,
        bukan olahraga saja. Menyebutnya olahraga membuat balasannya salah."""
        o = self.matcher_olahraga.cari(nama)
        return o is None or self.matcher_olahraga.olahraga_betulan(o)

    def _olahraga_lanjutkan(self, nama: str, jam: float | None) -> str:
        if not self._kegiatan_olahraga(nama):
            return T.kegiatan_bukan_olahraga(nama)
        if not jam:
            self._olahraga_menunggu = (nama, None)
            return T.olahraga_minta_durasi(nama, self._kegiatan_olahraga(nama))
        info = self.catat_olahraga(nama, jam)
        if info["status"] == "tidak_ketemu":
            return T.olahraga_tidak_ketemu(info["query"])
        if info["status"] == "tanpa_berat":
            return T.olahraga_tanpa_berat(nama)
        kalori, net = info["kalori"], self.net_kalori_hari_ini

        if self.target and net < self.target.bmr:
            return self._balas_llm(
                lambda: responder.balas_peringatan_olahraga(
                    nama, kalori, net, self.target.bmr, self.target.target_kalori),
                T.olahraga_peringatan(nama, kalori, net, self.target.bmr))
        if info["sisa"] is None:
            return T.olahraga_tanpa_sisa(nama, kalori)
        return self._balas_llm(
            lambda: responder.balas_lapor_olahraga(
                nama, kalori, net, self.target.target_kalori, info["sisa"],
                self.profil.nama),
            T.olahraga_lapor(nama, kalori, net, info["sisa"], self.target.target_kalori))

    def tambah_makanan_pribadi(self, nama: str, kalori: float,
                               porsi_gram: float = 100.0) -> None:
        """Makanan tambahan hanya berlaku di akun yang menambahkannya.

        Dulu makanan ini disuntikkan ke pencocok bersama, sehingga data yang
        ditulis satu orang ikut terbaca semua pengguna lain.
        """
        bersih = " ".join(str(nama).lower().split())
        if not bersih:
            return
        self._makanan_pribadi[bersih] = Makanan(
            nama=bersih, kalori=float(kalori), protein_g=0.0, lemak_g=0.0,
            karbo_g=0.0, sumber=SUMBER_PENGGUNA, porsi_gram=porsi_gram)

    def _cari_pribadi(self, nama: str) -> Makanan | None:
        q = " ".join(str(nama).lower().split())
        if not q:
            return None
        tepat = self._makanan_pribadi.get(q)
        if tepat is not None:
            return tepat
        cocok = [m for n, m in self._makanan_pribadi.items() if n in q]
        return max(cocok, key=lambda m: len(m.nama)) if cocok else None

    def _lihat_makanan(self, nama: str, porsi: float,
                       satuan: str | None = None) -> dict:
        pribadi = self._cari_pribadi(nama)
        if pribadi is not None:
            gram = gram_takaran(porsi, satuan, pribadi.nama, pribadi.porsi_gram)
            return {"status": "ok", "nama": pribadi.nama,
                    "kalori": hitung_gizi_porsi(pribadi, gram)["kalori"],
                    "skor": 1.0, "sisa": None, "query": pribadi.nama,
                    "perkiraan": False}
        m = self.matcher.cari(nama)
        if m.status == StatusMatch.TIDAK_KETEMU:
            return {"status": "tidak_ketemu", "query": m.query}
        if m.status == StatusMatch.AMBIGU:
            return {"status": "ambigu", "klarifikasi": m.klarifikasi, "opsi": m.opsi}
        gram = gram_takaran(porsi, satuan, m.makanan.nama, m.makanan.porsi_gram)
        kalori = hitung_gizi_porsi(m.makanan, gram)["kalori"]
        return {"status": "ok", "nama": m.makanan.nama, "kalori": kalori,
                "skor": m.skor or 1.0, "sisa": None, "query": m.query,
                "perkiraan": m.perkiraan}

    def _pesan_onboarding(self, est) -> str:
        t = self.target
        if est is None and self.profil.target_berat and self.profil.berat:
            est = estimasi_waktu(self.profil.berat, self.profil.target_berat, self.goal)
        teks = None
        if self.pakai_llm and est:
            try:
                b = responder.balas_onboarding(self.profil.nama, t, est)
                if b.terverifikasi:
                    teks = b.teks
            except LLMError:
                pass
        if teks is None:
            teks = T.onboarding(self.profil.nama, t, est)
        if self.target_tak_aman:
            teks += "\n\n" + T.target_tak_aman()
        return teks

    def _pesan_rekomendasi(self) -> str:
        goal = self.goal or Goal.CUTTING
        rek = rekomendasikan(self.matcher.daftar_makanan, goal, self.profil.alergi, jumlah=3)
        if not rek:
            return T.rekomendasi_kosong()
        if self.pakai_llm:
            try:
                b = responder.balas_rekomendasi(rek, goal)
                if b.terverifikasi:   
                    return b.teks
            except LLMError:
                pass
        return T.rekomendasi(rek)

    def _pesan_mealplan(self, teks: str = "") -> str:
        if not self.target:
            return T.mealplan_belum_lengkap()
        if self._mealplan is not None and not _minta_menu_baru(teks):
            return self._tampil_mealplan(teks)
        mp = susun_mealplan(self.matcher.daftar_makanan, self.target, self.profil.alergi)
        if mp is None:
            return T.mealplan_gagal()
        self._mealplan = mp
        return self._tampil_mealplan(teks)

    def _jawaban_pilih_menu(self, low: str) -> str | None:
        """Jawaban atas tawaran menu per waktu makan.

        Pertanyaannya bernomor, jadi angka diterima selain nama waktu makan,
        dan pilihan terakhir selalu sisa jatah hari ini.
        """
        pilihan = [sl.nama for sl in self._mealplan.slots] + [T.LABEL_SISA_JATAH]
        nomor = re.fullmatch(r"\s*(\d+)\s*[.)]?\s*", low)
        if nomor:
            k = int(nomor.group(1))
            if not 1 <= k <= len(pilihan):
                return None
            if k == len(pilihan):
                return self._pesan_menu_sisa()
            return self._tampil_slot(k - 1)
        if _minta_menu_sisa(low):
            return self._pesan_menu_sisa()
        i = self._slot_disebut(low)
        if i is not None:
            return self._tampil_slot(i)
        if _minta_semua_menu(low):
            return self._tampil_semua_menu()
        return None

    def _opsi(self, slot):
        return opsi_slot(self.matcher.daftar_makanan, slot, self.profil.alergi)

    def _pesan_menu_sisa(self) -> str:
        sisa = self._sisa_jatah()
        if sisa is None:
            return T.menu_sisa_tanpa_target()
        slot = menu_sisa(self.matcher.daftar_makanan, sisa, self.profil.alergi)
        if slot is None:
            return T.menu_sisa_habis(sisa)
        self._sisa_ditawarkan = slot
        return T.menu_sisa(slot, self._opsi(slot), sisa)

    def _catat_menu_sisa(self, slot) -> str:
        """Menyetujui menu penutup sisa jatah berarti memakannya.

        Menu ini tidak punya waktu makan di rencana harian, jadi tidak bisa
        lewat jalur "ikut menu" yang mencatat per waktu makan."""
        for it in slot.items:
            self._simpan(it.nama, it.kalori)
        sisa = self._sisa_jatah()
        return T.menu_sisa_dicatat(slot.items, slot.total_kalori, sisa,
                                   self.target.target_kalori if sisa is not None else None)

    def _tampil_mealplan(self, teks: str) -> str:
        low = " ".join(teks.lower().split())
        i = self._slot_disebut(low)
        if i is not None:
            return self._tampil_slot(i)
        if _minta_semua_menu(low):
            return self._tampil_semua_menu()
        return self._tawarkan_pilihan_menu()

    def _tawarkan_pilihan_menu(self) -> str:
        """Menu sehari penuh ada empat pesan sekaligus, padahal yang ditanya
        sering hanya satu waktu makan. Tawarkan dulu, jangan langsung tumpah."""
        pilihan = [sl.nama for sl in self._mealplan.slots] + [T.LABEL_SISA_JATAH]
        self._tanya_slot_menu = True
        self.opsi_balasan = pilihan
        return T.mealplan_pilih(pilihan, self._sisa_jatah())

    def _tampil_semua_menu(self) -> str:
        self._menu_ditawarkan = list(range(len(self._mealplan.slots)))
        return T.mealplan_opsi(self._mealplan,
                               [self._opsi(sl) for sl in self._mealplan.slots])

    def _tampil_slot(self, i: int) -> str:
        self._menu_ditawarkan = [i]
        slot = self._mealplan.slots[i]
        return T.slot_opsi(slot, self._opsi(slot))

    def _pesan_ikut_menu(self, teks: str, bawaan: int | None = None) -> str:
        slots = self._mealplan.slots
        i = self._slot_disebut(" ".join(teks.lower().split()))
        if i is None:
            i = bawaan
        if i is None:
            self._tanya_slot_catat = True
            self.opsi_balasan = [sl.nama for sl in slots]
            return T.ikut_menu_slot_mana([sl.nama for sl in slots])
        slot = slots[i]
        self._menu_ditawarkan = [i]
        if slot.nama in self._slot_dicatat:
            return T.ikut_menu_sudah(slot.nama)
        self._slot_dicatat.add(slot.nama)
        for it in slot.items:
            self._simpan(it.nama, it.kalori)
        sisa = self._sisa_jatah()
        return T.ikut_menu(slot.nama, slot.items, slot.total_kalori, sisa,
                           self.target.target_kalori if sisa is not None else None)

    def _slot_disebut(self, low: str) -> int | None:
        nama_slot = {s.nama.lower(): i for i, s in enumerate(self._mealplan.slots)}
        for nama in sorted(nama_slot, key=len, reverse=True):
            if nama in low:
                return nama_slot[nama]
        for kata in sorted(ALIAS_SLOT, key=len, reverse=True):
            if kata in low and ALIAS_SLOT[kata] in nama_slot:
                return nama_slot[ALIAS_SLOT[kata]]
        return None

    def _item_disebut(self, teks: str, i_slot: int | None) -> list[tuple[int, int]]:
        slots = self._mealplan.slots
        indeks = range(len(slots)) if i_slot is None else (i_slot,)
        pasangan = [(i, j) for i in indeks for j in range(len(slots[i].items))]
        low = " ".join(teks.lower().split())

        urut = sorted({slots[i].items[j].nama.lower() for i, j in pasangan},
                      key=len, reverse=True)
        for n in urut:
            if n in low:
                return [(i, j) for i, j in pasangan
                        if slots[i].items[j].nama.lower() == n]

        kata = _kata_sebut(low)
        sebagian = [(i, j) for i, j in pasangan
                    if kata & _potongan_nama(slots[i].items[j].nama)]
        if sebagian:
            return sebagian

        for k in kata:
            kel = PERAN_DISEBUT.get(k)
            if not kel:
                continue
            peran = [(i, j) for i, j in pasangan
                     if slots[i].items[j].kategori in kel]
            if peran:
                return peran
        return []

    def _pilihan_ganti(self, temuan: list[tuple[int, int]]) -> list[tuple[str, str]]:
        slots = self._mealplan.slots
        return [(slots[i].nama, slots[i].items[j].nama) for i, j in temuan]

    def _pesan_ganti_menu(self, teks: str) -> str | None:
        low = " ".join(teks.lower().split())
        kiri, kanan = _belah_ganti(low)
        i_slot = self._slot_disebut(low)
        temuan = self._item_disebut(kiri, i_slot)
        if not temuan:
            pesan = self._pesan_bukan_di_menu(kiri, i_slot)
            if pesan or i_slot is None:
                return pesan
            temuan = [(i_slot, j)
                      for j in range(len(self._mealplan.slots[i_slot].items))]
        if len(temuan) > 1:
            self._ganti_menunggu = (temuan, kanan)
            return self._tanya_mana_diganti(temuan)
        i, j = temuan[0]
        return self._lakukan_ganti(i, j, kanan)

    def _tanya_mana_diganti(self, temuan: list[tuple[int, int]]) -> str:
        """Kalau semua kandidat ada di satu waktu makan, nama waktunya diulang
        tiga kali tanpa guna; yang membedakan justru bahannya."""
        slots = self._mealplan.slots
        slot_unik = {i for i, _ in temuan}
        if len(slot_unik) == 1:
            i = temuan[0][0]
            isi = [slots[i].items[j].nama for _, j in temuan]
            self.opsi_balasan = isi
            return T.ganti_item_mana(slots[i].nama, isi)
        pilihan = self._pilihan_ganti(temuan)
        dilihat: list[str] = []
        for nama_slot, _ in pilihan:
            if nama_slot not in dilihat:
                dilihat.append(nama_slot)
        self.opsi_balasan = dilihat
        return T.ganti_slot_mana(pilihan)

    def _pesan_bukan_di_menu(self, kiri: str, i_slot: int | None) -> str | None:
        slots = self._mealplan.slots
        buang = set(KATA_BUANG_GANTI)
        for sl in slots:
            buang |= set(sl.nama.lower().split())
        buang |= {w for frasa in ALIAS_SLOT for w in frasa.split()}
        sisa = " ".join(w for w in kiri.split() if w not in buang).strip()
        if not sisa:
            return None
        if self.matcher.cari(sisa).status is StatusMatch.TIDAK_KETEMU:
            return None
        acuan = [i_slot] if i_slot is not None else range(len(slots))
        ada = [it.nama for i in acuan for it in slots[i].items]
        return T.ganti_bukan_di_menu(sisa, ada)

    def _lanjut_ganti(self, teks: str) -> str | None:
        temuan, kanan_lama = self._ganti_menunggu
        slots = self._mealplan.slots
        low = " ".join(teks.lower().split())
        i_slot = self._slot_disebut(low)
        cocok = [(i, j) for i, j in temuan if i_slot is None or i == i_slot]
        if i_slot is None:
            cocok = [(i, j) for i, j in temuan
                     if slots[i].items[j].nama.lower() in low]
        if not cocok:
            self._ganti_menunggu = None
            return None
        self._ganti_menunggu = None
        _, kanan = _belah_ganti(low)
        i, j = cocok[0]
        return self._lakukan_ganti(i, j, kanan or kanan_lama)

    def _kategori_lain(self, teks: str, kecuali: tuple[str, ...]) -> tuple[str, str] | None:
        for kel in KATEGORI_MENU:
            if kel in kecuali:
                continue
            m = cari_di_kolam(teks, kolam_peran(self.matcher.daftar_makanan, kel,
                                                self.profil.alergi))
            if m is not None and m.kategori == kel:
                return nama_menu(m), kel
        return None

    def _lakukan_ganti(self, i: int, j: int, teks_pengganti: str) -> str:
        slot = self._mealplan.slots[i]
        lama = slot.items[j]
        kolam = kolam_peran(self.matcher.daftar_makanan, lama.kategori,
                            self.profil.alergi)
        dipakai = {it.nama.lower() for it in slot.items}
        opsi = pilihan_lain(kolam, dipakai)
        if teks_pengganti.strip():
            baru = cari_di_kolam(teks_pengganti, kolam)
            if baru is None:
                salah = self._kategori_lain(teks_pengganti,
                                            tuple({m.kategori for m in kolam}))
                if salah:
                    return T.ganti_beda_kategori(lama.nama, lama.kategori,
                                                 salah[0], salah[1], opsi)
                return T.ganti_pengganti_asing(teks_pengganti.strip(), opsi)
        else:
            pilihan = kolam
            if lama.kategori == "pokok":
                sisa = slot.target_kalori - sum(it.kalori for k, it in enumerate(slot.items)
                                                if k != j)
                sanggup = pokok_sanggup(kolam, sisa)
                pilihan = sanggup if pilihan_lain(sanggup, dipakai) else kolam
            baru = pengganti_otomatis(pilihan, dipakai)
            if baru is None:
                return T.ganti_tak_ada_pengganti(lama.nama)
        mp = ganti_item(self._mealplan, i, j, baru)
        self._mealplan = mp
        return T.ganti_berhasil(lama.nama, nama_menu(baru), mp.slots[i], mp)

    def _balas_llm(self, fn, cadangan: str) -> str:
        if not self.pakai_llm:
            return _sapa_nama(self.profil.nama, cadangan)
        try:
            balasan = fn()
        except LLMError:
            return _sapa_nama(self.profil.nama, cadangan)
        teks = balasan.teks if balasan.terverifikasi else cadangan
        return _sapa_nama(self.profil.nama, teks)
