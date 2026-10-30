
from __future__ import annotations
from app.core.models import (Goal, Intent, Makanan, NutritionTarget, Profile,
                             ProfilPengguna, StatusMatch)
from app.food_matcher.matcher import (KALORI_MAKS, KALORI_MIN, SUMBER_PENGGUNA,
                                      FoodMatcher, hitung_gizi_porsi)
from app.food_matcher.porsi import gram_takaran
from app.planner.mealplan import (KATEGORI_MENU, cari_di_kolam, ganti_item,
                                  kolam_peran, nama_menu, pengganti_otomatis,
                                  pilihan_lain, pokok_sanggup, susun_mealplan)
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

KATA_MENU_BARU = frozenset((
    "baru", "lain", "lainnya", "ulang", "acak", "random", "refresh",
    "semua", "seluruh",
))


_POLA_IKUT_MENU = re.compile(
    r"(?:sesuai|ikut|sama seperti|seperti)[^.!?]{0,30}"
    r"(?:rekomendasi|menu|saran|yang kamu|kamu beri|kamu kasih)")


KATA_OLAHRAGA = frozenset((
    "olahraga", "olah", "raga", "workout", "latihan", "kardio", "cardio",
    "gerak", "senam",
))

KATA_SARAN = frozenset((
    "apa", "apaan", "saran", "rekomendasi", "rekomendasiin", "bagus", "enak",
    "enaknya", "cocok", "sebaiknya", "baiknya", "pilihan",
))

POLA_SIAPA_KAMU = re.compile(
    r"\b(?:siapa\s+(?:kamu|km|kau|anda)|kamu\s+siapa|nama\s*(?:mu|kamu)\s*siapa)\b"
    r"|\b(?:apa|buat apa)\s+(?:fungsi|gunanya|kegunaan|guna)\s*(?:mu|kamu|nya)?\b"
    r"|\bkamu\s+(?:bisa|buat)\s+apa\b|\bbisa\s+apa\s+(?:aja|saja)\b")

POLA_SIAPA_SAYA = re.compile(
    r"\b(?:siapa\s+(?:saya|aku|gua|gue|gw)|(?:saya|aku|gua|gue|gw)\s+siapa)\b"
    r"|\bnama\s*(?:ku|saya|aku)\s*siapa\b|\bdata\s*(?:ku|saya|aku)\s*apa\b")


def _minta_saran_olahraga(low: str) -> bool:
    kata = set(re.findall(r"[a-z]+", low))
    return bool(kata & KATA_OLAHRAGA) and bool(kata & KATA_SARAN)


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
        self._tambah_makanan: tuple | None = None
        self._makanan_baru: list[tuple[str, float]] = []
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
            self._pesan_rekomendasi(),
            T.ajakan_mulai(),
        ]

    def sambutan_cepat(self) -> list[str]:
        if self.perlu_dokter:
            return [self._pesan_rujuk_dokter()]
        if not self.target:
            return [T.butuh_data()]
        return [self._pesan_onboarding(None), T.ajakan_mulai()]

    def saran_makanan(self) -> str:
        return self._pesan_rekomendasi()

    def pesan(self, teks: str) -> str:
        low = teks.lower().strip()
        if not re.search(r"[a-z0-9]", low):
            return T.pesan_kosong()
        if self.perlu_dokter:
            return self._pesan_rujuk_dokter()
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
            lapor, porsi_ingat, satuan_ingat = self._klarifikasi_makanan
            self._klarifikasi_makanan = None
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

        if self._mealplan is not None and _POLA_IKUT_MENU.search(low):
            return self._pesan_ikut_menu(teks)

        if self._konfirmasi_makanan is not None:
            nama, porsi, satuan = self._konfirmasi_makanan
            self._konfirmasi_makanan = None
            if low in KATA_YA:
                return self._proses_makanan_nama(nama, porsi, True, paksa=True,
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

        if POLA_SIAPA_KAMU.search(low):
            return f"{T.siapa_kamu()}\n\n{T.bisa_apa()}"

        if POLA_SIAPA_SAYA.search(low):
            return T.siapa_saya(self.profil)

        if self.profil.berat and _minta_saran_olahraga(low):
            return T.saran_olahraga(self.profil.nama,
                                    saran_olahraga(self.matcher_olahraga,
                                                   self.profil.berat),
                                    self.profil.berat)

        if KATA_MEDIS & set(re.findall(r"[a-z]+", low)):
            return T.luar_cakupan()

        laju = _laju_diminta(low)
        if laju and laju[1] > LAJU_MAKS_AMAN:
            return T.laju_tak_aman(laju[0], laju[1], LAJU_MAKS_AMAN)

        intent = hasil.intent

        if intent in (Intent.BUTUH_MOTIVASI, Intent.FALLBACK):
            return self._balas_llm(lambda: responder.balas_motivasi(teks), T.motivasi())

        if intent == Intent.MINTA_MEALPLAN:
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
        nama, porsi, satuan = self._tambah_makanan
        if any(k in low for k in KATA_UNDO) or low in KATA_TIDAK:
            self._tambah_makanan = None
            return T.tambah_batal(nama)
        angka = re.search(r"\d+(?:[.,]\d+)?", low)
        if angka is None:
            self._tambah_makanan = None
            return None
        nilai = float(angka.group(0).replace(",", "."))
        if not KALORI_MIN <= nilai <= KALORI_MAKS:
            return T.tambah_tak_wajar(nilai, KALORI_MIN, KALORI_MAKS)
        self._tambah_makanan = None
        self.matcher.tambah(Makanan(nama=nama, kalori=nilai, protein_g=0.0,
                                    lemak_g=0.0, karbo_g=0.0,
                                    sumber=SUMBER_PENGGUNA, porsi_gram=100.0))
        self._makanan_baru.append((nama, nilai))
        lanjut = self._proses_makanan_nama(nama, porsi, True, paksa=True, satuan=satuan)
        return f"{T.tambah_tersimpan(nama, nilai)}\n{lanjut}"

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
        berat = self._balas_llm(lambda: responder.balas_progress(prog, self.goal), T.progress(prog))
        return f"{status}\n{berat}"

    def _proses_makanan(self, hasil, lapor: bool) -> str:
        segmen = pisah_takaran(hasil.teks_asli)
        if len(segmen) >= 2:
            return self._proses_multi_makanan(segmen, lapor)
        nama = hasil.entities.makanan or hasil.teks_asli
        takaran = cari_takaran(hasil.teks_asli.lower())
        porsi = hasil.entities.porsi or (takaran[0] if takaran else 1.0)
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
                                         perlu_pastikan[0][3])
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
                self._tambah_makanan = (info["query"], porsi, satuan)
                return T.tawarkan_tambah(info["query"])
            return self._balas_llm(lambda: responder.balas_tidak_ketemu(info["query"]),
                                   T.makanan_tidak_ketemu(info["query"]))
        if info["status"] == "ambigu":
            self._klarifikasi_makanan = (lapor, porsi, satuan)
            return T.makanan_ambigu(info["klarifikasi"], info["opsi"])
        if not lapor:
            return T.cek_kalori(info["nama"], info["kalori"])

        if not paksa and not info["perkiraan"] and info["skor"] < KONFIRMASI_SKOR:
            self._konfirmasi_makanan = (nama, porsi, satuan)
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

    def _olahraga_lanjutkan(self, nama: str, jam: float | None) -> str:
        if not jam:
            self._olahraga_menunggu = (nama, None)
            return T.olahraga_minta_durasi(nama)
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

    def _lihat_makanan(self, nama: str, porsi: float,
                       satuan: str | None = None) -> dict:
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

    def _tampil_mealplan(self, teks: str) -> str:
        i = self._slot_disebut(" ".join(teks.lower().split()))
        if i is None:
            return T.mealplan(self._mealplan)
        return T.mealplan_slot(self._mealplan.slots[i], self._mealplan)

    def _pesan_ikut_menu(self, teks: str) -> str:
        slots = self._mealplan.slots
        i = self._slot_disebut(" ".join(teks.lower().split()))
        if i is None:
            return T.ikut_menu_slot_mana([sl.nama for sl in slots])
        slot = slots[i]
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
            return T.ganti_slot_mana(self._pilihan_ganti(temuan))
        i, j = temuan[0]
        return self._lakukan_ganti(i, j, kanan)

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
        low = " ".join(teks.lower().split())
        i_slot = self._slot_disebut(low)
        cocok = [(i, j) for i, j in temuan if i_slot is None or i == i_slot]
        if i_slot is None or not cocok:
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
                pilihan = pokok_sanggup(kolam, sisa) or kolam
            baru = pengganti_otomatis(pilihan, dipakai)
            if baru is None:
                return T.ganti_tak_ada_pengganti(lama.nama)
        mp = ganti_item(self._mealplan, i, j, baru)
        self._mealplan = mp
        return T.ganti_berhasil(lama.nama, nama_menu(baru), mp.slots[i], mp)

    def _balas_llm(self, fn, cadangan: str) -> str:
        if not self.pakai_llm:
            return cadangan
        try:
            balasan = fn()
        except LLMError:
            return cadangan
        return balasan.teks if balasan.terverifikasi else cadangan
