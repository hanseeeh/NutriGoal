
from __future__ import annotations
from app.core.models import Goal, Intent, NutritionTarget, Profile, ProfilPengguna, StatusMatch
from app.food_matcher.matcher import FoodMatcher, hitung_gizi_porsi
from app.planner.mealplan import susun_mealplan
from app.planner.recommender import rekomendasikan
from app.llm import responder
from app.llm import templates as T
from app.llm.client import LLMError
from app.nlu.entity import (_cari_porsi, cari_durasi_jam, ekstrak_makanan,
                            ekstrak_olahraga, pisah_makanan)
from app.nlu.nlu import analisis
from app.rule_engine.calculator import hitung_target
from app.rule_engine.exercise import KATA_INTENSITAS, OlahragaMatcher, hitung_kalori_olahraga
from app.rule_engine.guardrail import HasilGuardrail, periksa_asupan
from app.rule_engine.eligibility import HasilKelayakan, periksa_kelayakan
from app.rule_engine.progress import estimasi_waktu, hitung_progress

import re

KONFIRMASI_SKOR = 0.92
KATA_UNDO = (
    "salah", "batal", "bukan", "hapus", "keliru", "gajadi", "gak jadi", "ga jadi", "koreksi", "cancel", "undo"
)

KATA_YA = {
    "ya", "iya", "betul", "bener", "benar", "yoi", "yes", "yup", "iyaa"
}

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
        self._klarifikasi_makanan: bool | None = None
        self._konfirmasi_makanan: tuple | None = None
        self._olahraga_menunggu: tuple | None = None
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
        if self._klarifikasi_makanan is not None:
            lapor, porsi_ingat = self._klarifikasi_makanan
            self._klarifikasi_makanan = None
            return self._proses_makanan_nama(
                ekstrak_makanan(teks) or teks.strip(),
                _cari_porsi(low) or porsi_ingat, lapor)

        if self._olahraga_menunggu is not None:
            balasan = self._lanjut_olahraga(teks)
            if balasan is not None:
                return balasan

        if self._konfirmasi_makanan is not None:
            nama, porsi = self._konfirmasi_makanan
            self._konfirmasi_makanan = None
            if low in KATA_YA:
                return self._proses_makanan_nama(nama, porsi, True, paksa=True)
            koreksi = _sisa_koreksi(teks) or teks.strip()
            return self._proses_makanan_nama(
                ekstrak_makanan(koreksi) or koreksi,
                _cari_porsi(koreksi.lower()) or porsi, True)
        
        if self._catatan_hari and any(k in low for k in KATA_UNDO):
            balasan = self._undo_makanan()
            koreksi = _sisa_koreksi(teks)
            if koreksi:
                return f"{balasan}\n{self._proses_makanan_nama(koreksi, 1.0, True)}"
            return balasan

        hasil = analisis(teks)
        intent = hasil.intent

        if intent in (Intent.BUTUH_MOTIVASI, Intent.FALLBACK):
            return self._balas_llm(lambda: responder.balas_motivasi(teks), T.motivasi())
        
        if self.perlu_dokter:
            return self._pesan_rujuk_dokter()

        if intent == Intent.MINTA_MEALPLAN:
            return self._pesan_mealplan()

        if intent == Intent.CEK_PROGRESS:
            return self.progress_hari_ini()

        if intent == Intent.LAPOR_OLAHRAGA:
            return self._proses_olahraga(hasil)

        if intent in (Intent.LAPOR_MAKANAN, Intent.TANYA_KALORI):
            return self._proses_makanan(hasil, lapor=(intent == Intent.LAPOR_MAKANAN))

        if intent in (Intent.SET_PROFILE, Intent.SET_GOAL):
            return self._pesan_onboarding(None) if self.target else T.lengkapi_via_form()
        return T.tidak_paham()

    def catat_makanan(self, nama: str, porsi: float = 1.0) -> dict:
        info = self._lihat_makanan(nama, porsi)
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
        segmen = pisah_makanan(hasil.teks_asli)        
        if len(segmen) >= 2:
            return self._proses_multi_makanan(segmen, lapor)
        nama = hasil.entities.makanan or hasil.teks_asli
        porsi = hasil.entities.porsi or 1.0
        return self._proses_makanan_nama(nama, porsi, lapor)

    def _proses_multi_makanan(self, segmen: list, lapor: bool) -> str:
        """Satu pesan berisi beberapa makanan.

        Jalur ini dulu memakai `catat_makanan` langsung, sehingga hasil yang
        belum pasti ikut tercatat tanpa ditanya: `ayam kecap` masuk sebagai
        `semur ayam kecap`. Yang belum pasti sekarang ditahan, bukan dicatat.
        """
        dicatat, perlu_pastikan, gagal = [], [], []
        for nama, porsi in segmen:
            info = self._lihat_makanan(nama, porsi)
            if info["status"] == "tidak_ketemu":
                gagal.append(nama)
            elif info["status"] == "ambigu":
                perlu_pastikan.append((nama, info["opsi"], porsi))
            elif info["skor"] < KONFIRMASI_SKOR:
                perlu_pastikan.append((nama, [info["nama"]], porsi))
            else:
                if lapor:
                    self._simpan(info["nama"], info["kalori"])
                dicatat.append((info["nama"], info["kalori"]))
        if not dicatat and not perlu_pastikan:
            return T.multi_kosong()
        if perlu_pastikan:
            # tanpa ini, jawaban "tempe" sesudahnya tidak dibaca sebagai
            # laporan makanan dan malah jatuh ke jalur obrolan biasa
            self._klarifikasi_makanan = (lapor, perlu_pastikan[0][2])
        rincian = ", ".join(f"{n} ({k:.0f} kkal)" for n, k in dicatat)
        total = sum(k for _, k in dicatat)
        pakai_target = lapor and self.target is not None and dicatat
        return T.multi_makanan(
            rincian, total,
            self._sisa_jatah() if pakai_target else None,
            self.target.target_kalori if pakai_target else None,
            gagal, [(n, o) for n, o, _ in perlu_pastikan])

    def _simpan(self, nama: str, kalori: float) -> None:
        self.total_kalori_hari_ini += kalori
        self._catatan_hari.append((nama, kalori))

    def _proses_makanan_nama(self, nama: str, porsi: float, lapor: bool, paksa: bool = False) -> str:
        info = self._lihat_makanan(nama, porsi)

        if info["status"] == "tidak_ketemu":
            return self._balas_llm(lambda: responder.balas_tidak_ketemu(info["query"]),
                                   T.makanan_tidak_ketemu(info["query"]))
        if info["status"] == "ambigu":
            # jumlah porsi diingat: "telur 2 butir" lalu dijawab "telur rebus"
            # dulu tercatat satu porsi karena angkanya hilang saat klarifikasi
            self._klarifikasi_makanan = (lapor, porsi)
            return T.makanan_ambigu(info["klarifikasi"], info["opsi"])
        if not lapor:
            return T.cek_kalori(info["nama"], info["kalori"])

        if not paksa and info.get("skor", 1.0) < KONFIRMASI_SKOR:
            self._konfirmasi_makanan = (nama, porsi)
            return T.konfirmasi(info["nama"], info["kalori"])

        self._simpan(info["nama"], info["kalori"])
        sisa = self._sisa_jatah()
        if sisa is None:
            return T.lapor_makanan_tanpa_target(info["nama"], info["kalori"])
        if self.goal == Goal.BULKING:
            g = self._cek_guardrail()
            if g and not g.aman:
                return self._balas_guardrail(g)
        return self._balas_llm(
            lambda: responder.balas_lapor_makanan(
                info["nama"], info["kalori"], self.net_kalori_hari_ini,
                self.target.target_kalori, sisa),
            T.lapor_makanan(info["nama"], info["kalori"], sisa, self.target.target_kalori))

    def _undo_makanan(self) -> str:
        nama, kalori = self._catatan_hari.pop()
        self.total_kalori_hari_ini -= kalori
        return T.undo(nama, kalori, self._sisa_jatah() if self.target else None)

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
                nama, kalori, net, self.target.target_kalori, info["sisa"]),
            T.olahraga_lapor(nama, kalori, net, info["sisa"], self.target.target_kalori))

    def _lihat_makanan(self, nama: str, porsi: float) -> dict:
        m = self.matcher.cari(nama)
        if m.status == StatusMatch.TIDAK_KETEMU:
            return {"status": "tidak_ketemu", "query": m.query}
        if m.status == StatusMatch.AMBIGU:
            return {"status": "ambigu", "klarifikasi": m.klarifikasi, "opsi": m.opsi}
        kalori = hitung_gizi_porsi(m.makanan, porsi * m.makanan.porsi_gram)["kalori"]
        return {"status": "ok", "nama": m.makanan.nama, "kalori": kalori,
                "skor": m.skor or 1.0, "sisa": None}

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

    def _pesan_mealplan(self) -> str:
        if not self.target:
            return T.mealplan_belum_lengkap()
        mp = susun_mealplan(self.matcher.daftar_makanan, self.target, self.profil.alergi)
        if mp is None:
            return T.mealplan_gagal()
        # Menu SELALU memakai template, tidak lewat LLM. Penjagaan grounding
        # hanya menolak angka yang dikarang, bukan data yang dibuang, sehingga
        # model pernah menyajikan menu dengan makan siang dan malam hilang
        # sama sekali. Urutan dan kelengkapan slot tidak boleh bergantung
        # pada model.
        return T.mealplan(mp)

    def _balas_llm(self, fn, cadangan: str) -> str:
        if not self.pakai_llm:
            return cadangan
        try:
            balasan = fn()
        except LLMError:
            return cadangan
        return balasan.teks if balasan.terverifikasi else cadangan
