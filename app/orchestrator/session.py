"""
Orkestrator sesi: NLU -> (matcher/rule engine/guardrail/recommender/progress)
-> LLM grounded -> balasan. State per pengguna.

pakai_llm=True -> balasan dirangkai LLM; False -> template deterministik
(untuk test & fallback kuota). Angka selalu dari rule engine/database.
"""

from __future__ import annotations

from app.core.models import Goal, Intent, NutritionTarget, Profile, ProfilPengguna, StatusMatch
from app.food_matcher.matcher import FoodMatcher, hitung_gizi_porsi
from app.food_matcher.recommender import rekomendasikan
from app.llm import responder
from app.llm.client import LLMError
from app.nlu.nlu import analisis
from app.rule_engine.calculator import hitung_target
from app.rule_engine.progress import estimasi_waktu, hitung_progress


class Sesi:
    def __init__(self, matcher: FoodMatcher, pakai_llm: bool = True) -> None:
        self.matcher = matcher
        self.pakai_llm = pakai_llm
        self.profil = ProfilPengguna()
        self.target: NutritionTarget | None = None
        self.goal: Goal | None = None
        self.total_kalori_hari_ini = 0.0
        self.akumulasi_selisih_kkal = 0.0  # + defisit total, - surplus total
        self.hari = 1

    # ---- Kondisi A: profil dari form 2 langkah ----
    def set_profil(self, profil: ProfilPengguna) -> None:
        self.profil = profil
        self.goal = profil.arah_goal_dari_target() or profil.goal or Goal.CUTTING
        if profil.lengkap_untuk_hitung():
            p = Profile(profil.gender, profil.umur, profil.tinggi, profil.berat, profil.aktivitas)
            self.target = hitung_target(p, self.goal)

    def sambutan(self) -> list[str]:
        """[target+waktu, rekomendasi, ajakan mulai]."""
        if not self.target:
            return ["Aku masih butuh data dirimu dulu ya sebelum bisa mulai."]
        return [
            self._pesan_onboarding(None),
            self._pesan_rekomendasi(),
            "Silakan mulai laporkan makanan yang sudah kamu makan hari ini ya! 🍽️",
        ]

    # ---- Percakapan berjalan ----
    def pesan(self, teks: str) -> str:
        hasil = analisis(teks)
        intent = hasil.intent
        if intent in (Intent.BUTUH_MOTIVASI, Intent.FALLBACK):
            return self._balas_llm(lambda: responder.balas_motivasi(teks).teks,
                                   "Aku di sini buat dukung kamu ya. Tetap semangat! 💪")
        if intent == Intent.MINTA_MEALPLAN:
            return self._pesan_rekomendasi()
        if intent == Intent.CEK_PROGRESS:
            return self.progress_hari_ini()
        if intent in (Intent.LAPOR_MAKANAN, Intent.TANYA_KALORI):
            return self._proses_makanan(hasil, lapor=(intent == Intent.LAPOR_MAKANAN))
        if intent in (Intent.SET_PROFILE, Intent.SET_GOAL):
            return self._pesan_onboarding(None) if self.target else "Yuk lengkapi dulu data dirimu lewat form ya."
        return "Hmm, aku belum paham. Bisa ulangi dengan kalimat lain?"

    def catat_makanan(self, nama: str, porsi: float = 1.0) -> dict:
        """Cari makanan, hitung kalori porsi, tambah ke total (tanpa LLM)."""
        info = self._lihat_makanan(nama, porsi)
        if info["status"] == "ok":
            self.total_kalori_hari_ini += info["kalori"]
            info["sisa"] = (self.target.target_kalori - self.total_kalori_hari_ini) if self.target else None
        return info

    def tutup_hari(self) -> str:
        if self.target:
            self.akumulasi_selisih_kkal += (self.target.tdee - self.total_kalori_hari_ini)
        pesan = self.progress_hari_ini()
        self.total_kalori_hari_ini = 0.0
        self.hari += 1
        return pesan

    def progress_hari_ini(self) -> str:
        if not (self.target and self.profil.target_berat and self.profil.berat):
            return "Aku belum bisa hitung progress; pastikan target berat sudah diisi ya."
        prog = hitung_progress(self.profil.berat, self.profil.target_berat, self.akumulasi_selisih_kkal)
        return self._balas_llm(
            lambda: responder.balas_progress(prog, self.goal).teks,
            f"Progress kamu {prog.persen:.0f}%. Estimasi berat sekarang "
            f"{prog.berat_estimasi_sekarang:.1f} kg dari awal {prog.berat_awal:.1f} kg "
            f"menuju {prog.target_berat:.1f} kg (sisa {prog.sisa_kg:.1f} kg).",
        )

    # ---- Helper ----
    def _proses_makanan(self, hasil, lapor: bool) -> str:
        nama = hasil.entities.makanan or hasil.teks_asli
        porsi = hasil.entities.porsi or 1.0
        info = self.catat_makanan(nama, porsi) if lapor else self._lihat_makanan(nama, porsi)

        if info["status"] == "tidak_ketemu":
            return self._balas_llm(lambda: responder.balas_tidak_ketemu(info["query"]).teks,
                                   f"Waduh, aku belum punya data buat '{info['query']}'. Coba nama lain ya.")
        if info["status"] == "ambigu":
            return f"{info['klarifikasi']} (pilihan: {', '.join(info['opsi'])})"
        if not lapor:
            return f"{info['nama']} sekitar {info['kalori']:.0f} kkal ya."
        if info["sisa"] is None:
            return f"Oke, {info['nama']} {info['kalori']:.0f} kkal aku catat. Lengkapi profilmu ya."
        return self._balas_llm(
            lambda: responder.balas_lapor_makanan(
                info["nama"], info["kalori"], self.total_kalori_hari_ini,
                self.target.target_kalori, info["sisa"]).teks,
            f"{info['nama']} {info['kalori']:.0f} kkal dicatat. Sisa jatah "
            f"{info['sisa']:.0f} kkal dari target {self.target.target_kalori:.0f}.",
        )

    def _lihat_makanan(self, nama: str, porsi: float) -> dict:
        """Cari makanan tanpa menambah total. Kembalikan info terstruktur."""
        m = self.matcher.cari(nama)
        if m.status == StatusMatch.TIDAK_KETEMU:
            return {"status": "tidak_ketemu", "query": m.query}
        if m.status == StatusMatch.AMBIGU:
            return {"status": "ambigu", "klarifikasi": m.klarifikasi, "opsi": m.opsi}
        if m.status == StatusMatch.KOMPOSIT:
            kalori = sum(hitung_gizi_porsi(k.makanan, k.gram)["kalori"] for k in m.komponen)
            return {"status": "ok", "nama": m.query, "kalori": kalori, "sisa": None}
        kalori = hitung_gizi_porsi(m.makanan, porsi * 100)["kalori"]
        return {"status": "ok", "nama": m.makanan.nama, "kalori": kalori, "sisa": None}

    def _pesan_onboarding(self, est) -> str:
        t = self.target
        if est is None and self.profil.target_berat and self.profil.berat:
            est = estimasi_waktu(self.profil.berat, self.profil.target_berat, self.goal)
        if self.pakai_llm and est:
            try:
                return responder.balas_onboarding(self.profil.nama, t, est).teks
            except LLMError:
                pass
        nama = self.profil.nama or "kamu"
        dasar = (f"Halo {nama}! Kebutuhan normalmu sekitar {t.tdee:.0f} kkal/hari. "
                 f"Untuk {t.goal.value}, targetmu jadi {t.target_kalori:.0f} kkal/hari "
                 f"(protein {t.protein_g:.0f}g, lemak {t.lemak_g:.0f}g, karbo {t.karbo_g:.0f}g).")
        if est and est.minggu:
            dasar += (f" Perkiraan {est.minggu:.0f} minggu untuk {est.selisih_kg:.1f} kg "
                      f"({est.laju_kg_per_minggu:.2f} kg/minggu).")
        return dasar

    def _pesan_rekomendasi(self) -> str:
        goal = self.goal or Goal.CUTTING
        rek = rekomendasikan(self.matcher.daftar_makanan, goal, self.profil.alergi, jumlah=3)
        if not rek:
            return "Maaf, aku belum nemu menu yang cocok & aman dari alergimu."
        if self.pakai_llm:
            try:
                return responder.balas_rekomendasi(rek, goal).teks
            except LLMError:
                pass
        daftar = ", ".join(f"{r.makanan.nama} ({r.makanan.kalori:.0f} kkal)" for r in rek)
        return f"Rekomendasi menu buat kamu: {daftar}."

    def _balas_llm(self, fn, cadangan: str) -> str:
        if not self.pakai_llm:
            return cadangan
        try:
            return fn()
        except LLMError:
            return cadangan