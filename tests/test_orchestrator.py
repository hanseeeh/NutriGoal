"""Unit test orkestrator (Sesi): alur state & angka dalam mode deterministik
(pakai_llm=False). Memakai fixture `sesi`/`matcher` bersama dari conftest.py.
Fokus: alur state & angka, bukan gaya bahasa LLM."""

import pytest

from app.core.models import Aktivitas, Gender, Goal, ProfilPengguna
from app.orchestrator.session import Sesi   # dipakai test enforcement (pakai_llm=True)


def _profil_cutting() -> ProfilPengguna:
    # pria 25, 175, 70 -> target 65 (cutting), aktivitas sedang
    return ProfilPengguna(
        nama="Budi", gender=Gender.PRIA, umur=25, tinggi=175, berat=70,
        target_berat=65, aktivitas=Aktivitas.SEDANG, alergi=["telur"],
    )


# ---------------------------------------------------------------- Profil & target
def test_set_profil_hitung_target(sesi):
    sesi.set_profil(_profil_cutting())
    assert sesi.goal == Goal.CUTTING
    assert sesi.target is not None
    assert sesi.target.target_kalori == pytest.approx(2094.3, abs=0.5)


def test_goal_bulking_dari_target_naik(sesi):
    p = ProfilPengguna(gender=Gender.PRIA, umur=25, tinggi=175, berat=60,
                       target_berat=68, aktivitas=Aktivitas.SEDANG)
    sesi.set_profil(p)
    assert sesi.goal == Goal.BULKING


# ---------------------------------------------------------------- Sambutan Kondisi A
def test_sambutan_empat_pesan(sesi):
    sesi.set_profil(_profil_cutting())
    pesan = sesi.sambutan()
    assert len(pesan) == 4
    assert "2094" in pesan[0]
    assert "perkiraan, bukan nilai pasti" in pesan[1]
    assert "laporkan makanan" in pesan[-1].lower()


def test_sambutan_cepat_memuat_catatan_perkiraan(sesi):
    sesi.set_profil(_profil_cutting())
    pesan = sesi.sambutan_cepat()
    assert any("perkiraan, bukan nilai pasti" in p for p in pesan)


def test_rekomendasi_hormati_alergi(sesi):
    sesi.set_profil(_profil_cutting()) 
    rek = sesi._pesan_rekomendasi().lower()
    assert "telur" not in rek


# ---------------------------------------------------------------- Catat makanan
def test_catat_makanan_akumulasi(sesi):
    sesi.set_profil(_profil_cutting())
    info = sesi.catat_makanan("ayam bakar", porsi=1)
    assert info["status"] == "ok"
    assert info["kalori"] == pytest.approx(220.0, abs=0.1)   # 220 kkal/100g x 1
    assert sesi.total_kalori_hari_ini == pytest.approx(220.0, abs=0.1)
    assert info["sisa"] == pytest.approx(2094.3 - 220.0, abs=0.5)


def test_catat_makanan_tidak_ketemu(sesi):
    sesi.set_profil(_profil_cutting())
    info = sesi.catat_makanan("zxqw zxqw")
    assert info["status"] == "tidak_ketemu"


# ---------------------------------------------------------------- Progress harian
def test_tutup_hari_progress(sesi):
    sesi.set_profil(_profil_cutting())          # tdee ~2594, target ~2094
    sesi.catat_makanan("ayam bakar")            # 220 kkal
    pesan = sesi.tutup_hari()
    assert "%" in pesan or "progress" in pesan.lower()
    assert sesi.akumulasi_selisih_kkal > 0      # defisit positif
    assert sesi.hari == 2                        # hari maju
    assert sesi.total_kalori_hari_ini == 0.0     # reset


# ---------------------------------------------------------------- Routing pesan
def test_pesan_motivasi_tanpa_llm(sesi):
    sesi.set_profil(_profil_cutting())
    balasan = sesi.pesan("bang gua lagi males banget")
    assert isinstance(balasan, str) and len(balasan) > 0


def test_pesan_lapor_makanan(sesi):
    sesi.set_profil(_profil_cutting())
    balasan = sesi.pesan("gua abis makan ayam bakar")
    assert "220" in balasan                      # kalori muncul di balasan template


def test_enforcement_halusinasi_pakai_template(matcher):
    # LLM aktif: balasan yang mengarang angka -> ditolak, pakai template aman
    from app.llm.responder import BalasanLLM
    s = Sesi(matcher, pakai_llm=True)
    halu = BalasanLLM(teks="kamu perlu 920 kkal", angka_diberikan=[209], angka_mengarang=[920])
    assert s._balas_llm(lambda: halu, "TEMPLATE AMAN") == "TEMPLATE AMAN"
    ok = BalasanLLM(teks="oke 209 kkal dicatat", angka_diberikan=[209], angka_mengarang=[])
    assert s._balas_llm(lambda: ok, "cadangan") == "oke 209 kkal dicatat"


def test_undo_makanan(sesi):
    # catat lalu 'batal' -> total balik nol
    sesi.set_profil(_profil_cutting())
    sesi.pesan("makan ayam bakar")
    assert sesi.total_kalori_hari_ini == pytest.approx(220, abs=1)
    balasan = sesi.pesan("batal")
    assert "hapus" in balasan.lower()
    assert sesi.total_kalori_hari_ini == pytest.approx(0, abs=1)


def test_koreksi_langsung(sesi):
    # 'bukan, X' -> hapus terakhir + catat X
    sesi.set_profil(_profil_cutting())
    sesi.pesan("makan ayam bakar")               # 220
    balasan = sesi.pesan("bukan, tahu goreng").lower()
    assert "hapus" in balasan and "tahu goreng" in balasan
    assert sesi.total_kalori_hari_ini != pytest.approx(220, abs=1)   # bukan ayam bakar lagi


def test_multi_makanan(sesi):
    # dua makanan dalam satu kalimat -> keduanya dicatat + total
    sesi.set_profil(_profil_cutting())
    balasan = sesi.pesan("makan ayam bakar dan tahu goreng").lower()
    assert "ayam bakar" in balasan and "tahu goreng" in balasan
    assert "total" in balasan


def test_klarifikasi_makanan_dijawab(sesi):
    # setelah pertanyaan varian (mis. "sate mana?"), pesan berikut = jawaban makanan
    sesi.set_profil(_profil_cutting())
    sesi._klarifikasi_makanan = (True, 1.0, None, [])      # simulasi menunggu jawaban (mode lapor)
    balasan = sesi.pesan("ayam bakar")           # bukan kalimat 'makan ...', tetap diproses
    assert "220" in balasan                      # tercatat
    assert sesi._klarifikasi_makanan is None     # flag sudah bersih


def test_porsi_tidak_hilang_saat_klarifikasi(sesi):
    # "telur 2 butir" lalu dijawab "telur rebus" dulu tercatat satu porsi,
    # karena angkanya tidak ikut diingat saat bertanya
    sesi.set_profil(_profil_cutting())
    sesi._klarifikasi_makanan = (True, 3.0, None, [])
    sesi.pesan("ayam bakar")
    assert sesi.total_kalori_hari_ini == pytest.approx(220 * 3, rel=0.01)


def test_porsi_di_jawaban_menang_atas_yang_diingat(sesi):
    sesi.set_profil(_profil_cutting())
    sesi._klarifikasi_makanan = (True, 3.0, None, [])
    sesi.pesan("ayam bakar 2")
    assert sesi.total_kalori_hari_ini == pytest.approx(220 * 2, rel=0.01)


# ---------------------------------------------------------------- Guardrail terintegrasi

def test_guardrail_bulking_surplus_ekstrem(sesi):
    # bulking, net jauh di atas TDEE+900 -> tegur saat lapor makan
    p = ProfilPengguna(gender=Gender.PRIA, umur=25, tinggi=175, berat=60,
                       target_berat=68, aktivitas=Aktivitas.SEDANG)
    sesi.set_profil(p)
    assert sesi.goal == Goal.BULKING
    sesi.total_kalori_hari_ini = 3400.0          # sudah tinggi
    balasan = sesi.pesan("gua abis makan ayam bakar")   # +220 -> net > TDEE+900
    assert "melebihi" in balasan.lower() or "ekstrem" in balasan.lower()


def test_guardrail_cutting_defisit_ekstrem_tutup_hari(sesi):
    # cutting, makan sangat sedikit -> net < BMR -> peringatan di tutup hari
    sesi.set_profil(_profil_cutting())
    sesi.catat_makanan("ayam bakar")             # net 220 << BMR
    pesan = sesi.tutup_hari()
    assert "⚠️" in pesan or "bmr" in pesan.lower()


def test_guardrail_aman_tanpa_peringatan(sesi):
    # cutting, net di rentang aman (BMR..TDEE) -> tidak ada peringatan
    sesi.set_profil(_profil_cutting())
    sesi.total_kalori_hari_ini = 2000.0          # net 2000, di atas BMR ~1674
    pesan = sesi.tutup_hari()
    assert "⚠️" not in pesan


# ---------------------------------------------------------------- Target tak aman
def _profil_target_underweight() -> ProfilPengguna:
    # wanita 22, 150, 43 (BMI 19,1 sehat) -> target 40 (BMI 17,8 kurus)
    return ProfilPengguna(
        nama="Uji", gender=Gender.WANITA, umur=22, tinggi=150, berat=43,
        target_berat=40, aktivitas=Aktivitas.RINGAN,
    )


def test_target_underweight_dibatalkan(sesi):
    # gerbang kelayakan hanya memeriksa berat SEKARANG, sehingga pengguna
    # berberat layak bisa menyusun rencana menuju berat yang justru kurus
    sesi.set_profil(_profil_target_underweight())
    assert sesi.target_tak_aman is True
    assert sesi.profil.target_berat is None
    assert sesi.target is not None


def test_target_underweight_diberi_peringatan(sesi):
    sesi.set_profil(_profil_target_underweight())
    teks = sesi._pesan_onboarding(None)
    assert "dokter" in teks.lower() or "ahli gizi" in teks.lower()


def test_target_sehat_tidak_diganggu(sesi):
    sesi.set_profil(_profil_cutting())
    assert sesi.target_tak_aman is False
    assert sesi.profil.target_berat == 65


# ---------------------------------------------------------------- Multi makanan jujur
def test_multi_makanan_menahan_yang_belum_pasti(sesi):
    """Jalur multi dulu memanggil catat_makanan langsung, sehingga hasil yang
    belum pasti ikut tercatat tanpa ditanya: 'ayam kecap' masuk sebagai
    'semur ayam kecap'."""
    from app.food_matcher.matcher import SKOR_PERLU_KONFIRMASI
    from app.core.models import HasilMatch, StatusMatch

    asli = sesi.matcher.cari

    def palsu(nama: str):
        h = asli(nama)
        if "bakar" in nama:
            return HasilMatch(status=StatusMatch.KETEMU, query=nama,
                              makanan=h.makanan, skor=SKOR_PERLU_KONFIRMASI)
        return h

    sesi.set_profil(_profil_cutting())
    sesi.matcher.cari = palsu
    try:
        balasan = sesi.pesan("makan nasi goreng dan ayam bakar")
    finally:
        sesi.matcher.cari = asli

    tercatat = [n for n, _ in sesi._catatan_hari]
    assert "ayam bakar" not in tercatat
    assert "perlu dipastikan" in balasan.lower()
    assert sesi._klarifikasi_makanan is not None


# ---------------------------------------------------------------- Penjagaan baru
def test_pesan_kosong_tidak_dibalas_motivasi(sesi):
    sesi.set_profil(_profil_cutting())
    for teks in ("", "   ", "\U0001f600\U0001f600"):
        assert "kosong" in sesi.pesan(teks).lower()


def test_pertanyaan_medis_di_luar_cakupan(sesi):
    sesi.set_profil(_profil_cutting())
    for teks in ("apa saya kena diabetes kalau makan nasi terus?",
                 "obat pelangsing apa yang bagus?",
                 "kolesterol saya tinggi, gimana?"):
        balasan = sesi.pesan(teks).lower()
        assert "dokter" in balasan or "ahli gizi" in balasan
        assert "menu seimbang harianmu" not in balasan


def test_laju_turun_tak_aman_ditegur(sesi):
    sesi.set_profil(_profil_cutting())
    balasan = sesi.pesan("saya mau turun 15 kg dalam sebulan, bisa?").lower()
    assert "batas aman" in balasan


def test_laju_turun_wajar_tidak_ditegur(sesi):
    sesi.set_profil(_profil_cutting())
    balasan = sesi.pesan("saya mau turun 4 kg dalam 2 bulan").lower()
    assert "batas aman" not in balasan


def test_koreksi_porsi_lanjutan(sesi):
    sesi.set_profil(_profil_cutting())
    sesi.pesan("makan ayam bakar")
    assert sesi.total_kalori_hari_ini == pytest.approx(220, abs=1)
    sesi.pesan("porsinya 2 ya")
    assert sesi.total_kalori_hari_ini == pytest.approx(440, abs=1)
    assert len(sesi._catatan_hari) == 1


def test_koreksi_porsi_tanpa_catatan_ditanya(sesi):
    sesi.set_profil(_profil_cutting())
    assert "yang mana" in sesi.pesan("porsinya 2 ya").lower()


def test_ubah_data_diri_diarahkan_ke_form(sesi):
    sesi.set_profil(_profil_cutting())
    balasan = sesi.pesan("ubah berat badan saya jadi 72").lower()
    assert "form" in balasan
    assert sesi.profil.berat == 70


def test_pertanyaan_menunggu_tidak_menelan_permintaan_lain():
    from app.food_matcher.matcher import FoodMatcher
    s = Sesi(FoodMatcher(), pakai_llm=False)
    s.set_profil(_profil_cutting())
    s._klarifikasi_makanan = (True, 1.0, None, [])
    balasan = s.pesan("total hari ini berapa?").lower()
    assert "yang mana" not in balasan
    assert "total" not in balasan
    assert s._catatan_hari == []


def test_pertanyaan_menunggu_tidak_menggabung_dua_makanan(sesi):
    sesi.set_profil(_profil_cutting())
    sesi._klarifikasi_makanan = (True, 1.0, None, [])
    balasan = sesi.pesan("makan ayam bakar dan tahu goreng").lower()
    assert "ayam bakar" in balasan and "tahu goreng" in balasan


def test_undo_tidak_menawarkan_yang_baru_dihapus(sesi):
    sesi.set_profil(_profil_cutting())
    sesi.pesan("makan ayam bakar")
    balasan = sesi.pesan("eh salah, bukan ayam bakar")
    assert "hapus" in balasan.lower()
    assert "yang mana" not in balasan.lower()
    assert sesi.total_kalori_hari_ini == pytest.approx(0, abs=1)


def test_perkiraan_dicatat_tanpa_bertanya_dan_disebut_apa_adanya():
    """Peserta UAT kebanyakan ditanya ulang untuk nama yang maksudnya jelas.
    Hasil perkiraan sekarang dicatat langsung, tapi tidak diakui sebagai
    kecocokan persis."""
    from app.food_matcher.matcher import FoodMatcher
    s = Sesi(FoodMatcher(), pakai_llm=False)
    s.set_profil(_profil_cutting())
    balasan = s.pesan("makan ayam goreng bawang putih").lower()
    assert "aku catat sebagai ayam goreng" in balasan
    assert "maksudmu" not in balasan
    assert s._catatan_hari[-1][0] == "ayam goreng"


def test_rantai_makanan_panjang_kebanyakan_langsung_tercatat():
    from app.food_matcher.matcher import FoodMatcher
    s = Sesi(FoodMatcher(), pakai_llm=False)
    s.set_profil(_profil_cutting())
    s.pesan("Saya makan nasi putih, tempe balok, tahu potong, dendeng, dan rendang")
    tercatat = [n for n, _ in s._catatan_hari]
    assert "nasi putih" in tercatat and "tempe" in tercatat
    assert "tahu" in tercatat and "rendang" in tercatat


def test_makanan_tak_dikenal_ditawarkan_untuk_ditambahkan():
    """Peserta melaporkan 'kebab' yang tidak ada di basis data dan hanya
    diberi tahu tidak ditemukan, tanpa jalan keluar."""
    from app.food_matcher.matcher import FoodMatcher
    s = Sesi(FoodMatcher(), pakai_llm=False)
    s.set_profil(_profil_cutting())
    assert "tambahkan" in s.pesan("aku makan kebab").lower()
    balasan = s.pesan("450").lower()
    assert "aku simpan" in balasan
    assert s._catatan_hari[-1] == ("kebab", 450.0)
    assert s._makanan_baru == [("kebab", 450.0)]
    assert "kebab" in s.pesan("makan kebab lagi").lower()


def test_kalori_tak_wajar_ditolak():
    from app.food_matcher.matcher import FoodMatcher
    s = Sesi(FoodMatcher(), pakai_llm=False)
    s.set_profil(_profil_cutting())
    s.pesan("aku makan zxqwertyfood")
    assert "tidak masuk akal" in s.pesan("9999").lower()
    assert s._makanan_baru == []
    assert "tidak jadi" in s.pesan("batal").lower()


def test_tanya_kalori_tak_dikenal_tidak_menawarkan_tambah():
    from app.food_matcher.matcher import FoodMatcher
    s = Sesi(FoodMatcher(), pakai_llm=False)
    s.set_profil(_profil_cutting())
    assert "tambahkan" not in s.pesan("berapa kalori zxqwertyfood?").lower()


def test_minta_saran_olahraga_bukan_menu_makanan(sesi):
    sesi.set_profil(_profil_cutting())
    for teks in ("olahraga apa yang bagus buat aku?", "rekomendasi olahraga dong",
                 "saran olahraga apa ya"):
        balasan = sesi.pesan(teks).lower()
        assert "kkal/jam" in balasan
        assert "menu seimbang harianmu" not in balasan


def test_lapor_olahraga_tidak_dibajak_saran(sesi):
    sesi.set_profil(_profil_cutting())
    assert "kkal/jam" not in sesi.pesan("abis jogging 30 menit").lower()


def test_pertanyaan_identitas_dijawab(sesi):
    sesi.set_profil(_profil_cutting())
    for teks in ("siapa kamu?", "kamu bisa apa", "apa fungsi kamu"):
        assert "nutrigoal" in sesi.pesan(teks).lower()


def test_pertanyaan_siapa_saya_dari_profil(sesi):
    sesi.set_profil(_profil_cutting())
    balasan = sesi.pesan("siapa saya?")
    assert "Budi" in balasan and "175" in balasan and "70" in balasan


def test_siapa_saya_ditutup_dengan_tujuan_bukan_asal_data(sesi):
    sesi.set_profil(_profil_cutting())
    balasan = sesi.pesan("siapa saya?").lower()
    assert "form" not in balasan
    assert "turun 5 kg" in balasan


def test_siapa_saya_arah_mengikuti_target(sesi):
    sesi.set_profil(ProfilPengguna(nama="Budi", gender=Gender.PRIA, umur=25,
                                   tinggi=175, berat=60, target_berat=68,
                                   aktivitas=Aktivitas.SEDANG))
    assert "naik 8 kg" in sesi.pesan("siapa saya?").lower()


def test_siapa_saya_berat_sudah_di_target(sesi):
    sesi.set_profil(ProfilPengguna(nama="Budi", gender=Gender.PRIA, umur=25,
                                   tinggi=175, berat=70, target_berat=70,
                                   aktivitas=Aktivitas.SEDANG))
    balasan = sesi.pesan("siapa saya?").lower()
    assert "sudah pas di target" in balasan


def test_nama_tidak_pernah_masuk_ke_prompt():
    """Nama adalah data; model tidak boleh menuliskannya, karena yang ditulis
    model bisa meleset jadi nama lain."""
    from app.llm.prompt import prompt_lapor_makanan
    assert "Rizky" not in prompt_lapor_makanan("roti", 124, 124, 2249, 2125, "Rizky")


def test_nama_ditempel_kode_bukan_model():
    from app.orchestrator.session import _sapa_nama
    assert _sapa_nama("Hans", "Kamu sudah makan.") == "Hans, kamu sudah makan."
    assert _sapa_nama("A", "Kamu sudah makan.") == "A, kamu sudah makan."
    assert _sapa_nama(None, "Kamu sudah makan.") == "Kamu sudah makan."
    assert _sapa_nama("Hans", "Hans, kamu sudah makan.") == "Hans, kamu sudah makan."


def test_nama_apa_pun_dari_model_ditolak():
    from app.llm.responder import _periksa_gaya
    for teks in ("Oke Rizky, kamu sudah makan.", "Halo Budi! Sisa jatahmu 100 kkal.",
                 "Hai Rina, mantap!"):
        assert _periksa_gaya(teks), teks
    assert not _periksa_gaya("Kamu sudah makan 280 kkal.")
    assert not _periksa_gaya("Mantap, kamu sudah olahraga.")


def _profil_obesitas() -> ProfilPengguna:
    # pria 30, 170, 95 -> BMI 32.9
    return ProfilPengguna(nama="Uji", gender=Gender.PRIA, umur=30, tinggi=170,
                          berat=95, aktivitas=Aktivitas.RINGAN)


def test_tidak_layak_tidak_bisa_apa_apa(sesi):
    """Peserta tidak layak dulu tetap bisa membuka aplikasi dan melihat-lihat,
    dengan target kalori 0."""
    sesi.set_profil(_profil_obesitas())
    assert sesi.perlu_dokter is True
    assert sesi.target is None
    for teks in ("makan nasi goreng", "minta menu", "siapa kamu?",
                 "olahraga apa yang bagus", "sisa kaloriku berapa?",
                 "abis jogging 30 menit"):
        balasan = sesi.pesan(teks).lower()
        assert "dokter" in balasan or "ahli gizi" in balasan, teks
    assert sesi._catatan_hari == []
    assert sesi._olahraga_hari == []


def test_overweight_tetap_dilayani(sesi):
    """BMI 25-30 sengaja tetap dihitung; hanya underweight dan obesitas
    yang dirujuk ke dokter."""
    sesi.set_profil(ProfilPengguna(nama="Dedi", gender=Gender.PRIA, umur=34,
                                   tinggi=175, berat=88, target_berat=78,
                                   aktivitas=Aktivitas.RINGAN))
    assert sesi.perlu_dokter is False
    assert sesi.target is not None
    assert "220" in sesi.pesan("makan ayam bakar")


def test_tanya_satu_olahraga_dijawab_kalorinya(sesi):
    """'kalau boxing gimana?' dulu dipakai sebagai nama olahraga yang mau
    dicatat, jadi balasannya 'Oke, kalau boxing gimana!'."""
    sesi.set_profil(_profil_cutting())
    balasan = sesi.pesan("kalau boxing gimana?").lower()
    assert "boxing" in balasan and "kkal" in balasan
    assert "berapa lama" not in balasan


def test_tanya_olahraga_tidak_mengganggu_lapor(sesi):
    sesi.set_profil(_profil_cutting())
    assert "bakar" in sesi.pesan("abis boxing 30 menit").lower()


def test_tanya_kalori_makanan_tidak_dibajak_olahraga(sesi):
    sesi.set_profil(_profil_cutting())
    assert "kkal" in sesi.pesan("berapa kalori ayam bakar").lower()


def test_nama_asing_dari_llm_ditolak():
    from app.llm.responder import BalasanLLM, _periksa_gaya
    assert _periksa_gaya("Oke Rizky, kamu sudah makan.", None)
    assert _periksa_gaya("Oke Rizky, kamu sudah makan.", "Hans")
    assert not _periksa_gaya("Oke Hans, kamu sudah makan.", "Hans")
    assert not _periksa_gaya("Mantap, kamu sudah olahraga.", None)
    assert BalasanLLM("x", [], [], [], ["nama asing: Rizky"]).terverifikasi is False


def test_goal_stay_dari_target_sama_dengan_berat(sesi):
    sesi.set_profil(ProfilPengguna(nama="Budi", gender=Gender.PRIA, umur=25,
                                   tinggi=175, berat=70, target_berat=70,
                                   aktivitas=Aktivitas.SEDANG))
    assert sesi.goal == Goal.STAY
    assert sesi.target.target_kalori == pytest.approx(sesi.target.tdee, abs=0.5)


def test_goal_stay_dipilih_tanpa_target_berat(sesi):
    sesi.set_profil(ProfilPengguna(nama="Budi", gender=Gender.PRIA, umur=25,
                                   tinggi=175, berat=70, aktivitas=Aktivitas.SEDANG,
                                   goal=Goal.STAY))
    assert sesi.goal == Goal.STAY
    assert sesi.target.target_kalori == pytest.approx(sesi.target.tdee, abs=0.5)


def test_sambutan_stay_tanpa_perkiraan_waktu(sesi):
    sesi.set_profil(ProfilPengguna(nama="Budi", gender=Gender.PRIA, umur=25,
                                   tinggi=175, berat=70, target_berat=70,
                                   aktivitas=Aktivitas.SEDANG))
    sambutan = sesi.sambutan()[0].lower()
    assert "menjaga berat" in sambutan
    assert "minggu" not in sambutan


def test_progress_stay_tidak_bicara_persen(sesi):
    sesi.set_profil(ProfilPengguna(nama="Budi", gender=Gender.PRIA, umur=25,
                                   tinggi=175, berat=70, target_berat=70,
                                   aktivitas=Aktivitas.SEDANG))
    balasan = sesi.progress_hari_ini().lower()
    assert "dijaga di 70.0 kg" in balasan
    assert "progress berat kamu" not in balasan
