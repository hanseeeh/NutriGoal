"""Unit test meal plan seimbang + kategorisasi makanan."""

import pytest

from app.core.models import Aktivitas, Gender, Goal, Profile
from app.planner.categorizer import kategori_makanan
from app.food_matcher.loader import muat_makanan
from app.planner.mealplan import (JUMLAH_SNACK, JUMLAH_UTAMA, SLOT,
                                  susun_mealplan)
from app.rule_engine.calculator import hitung_target


@pytest.fixture(scope="module")
def db():
    return muat_makanan()


def _target(goal=Goal.CUTTING):
    return hitung_target(Profile(Gender.PRIA, 25, 175, 70, Aktivitas.SEDANG), goal)


# ---------------------------------------------------------------- Kategorisasi
@pytest.mark.parametrize("nama,kel", [
    ("pisang ambon, segar", "buah"),
    ("bayam, segar", "sayur"),
    ("tempe kedelai murni", "protein_nabati"),
    ("dada ayam", "protein_hewani"),
    ("nasi putih", "pokok"),
    ("garam dapur", "lain"),
])
def test_kategori(nama, kel):
    assert kategori_makanan(nama) == kel


# ---------------------------------------------------------------- Meal plan
def test_mealplan_struktur(db):
    mp = susun_mealplan(db, _target())
    assert mp is not None
    assert len(mp.slots) == len(SLOT)
    utama = [s for s in mp.slots if len(s.items) == 3]
    snack = [s for s in mp.slots if len(s.items) == 1]
    assert len(utama) == JUMLAH_UTAMA and len(snack) == JUMLAH_SNACK
    for s in utama:                                  # makan utama seimbang
        kats = {it.kategori for it in s.items}
        assert "pokok" in kats and "sayur" in kats
        assert any(k.startswith("protein") for k in kats)
    for s in snack:                                  # snack = buah
        assert s.items[0].kategori == "buah"


def test_mealplan_hormati_alergi(db):
    mp = susun_mealplan(db, _target(), alergi=["telur"])
    semua = " ".join(it.nama for s in mp.slots for it in s.items)
    assert "telur" not in semua


def test_mealplan_total_masuk_akal(db):
    t = _target()
    mp = susun_mealplan(db, t)
    assert 0.7 * t.target_kalori <= mp.total_kalori <= 1.1 * t.target_kalori


def test_mealplan_data_kurang_none():
    # data dummy tak punya kategori lengkap -> tak bisa disusun
    from app.core.models import Makanan
    dummy = [Makanan("nasi putih", 180, 3, 0.3, 40, [], "tkpi")]
    assert susun_mealplan(dummy, _target()) is None


# ---------------------------------------------------------------- Selalu template
URUTAN_SLOT = [nama for nama, _, _ in SLOT]


def test_templat_mealplan_menampilkan_semua_slot_berurutan(db):
    from app.llm import templates as T
    teks = T.mealplan(susun_mealplan(db, _target()))
    posisi = [teks.find(n) for n in URUTAN_SLOT]
    assert all(p >= 0 for p in posisi), "ada slot yang tidak muncul"
    assert posisi == sorted(posisi), "urutan slot berubah"


def test_templat_mealplan_mencantumkan_gram_dan_kalori_tiap_item(db):
    from app.llm import templates as T
    mp = susun_mealplan(db, _target())
    teks = T.mealplan(mp)
    for s in mp.slots:
        for it in s.items:
            assert f"{it.nama} {it.gram:.0f} g ({it.kalori:.0f} kkal)" in teks


def test_mealplan_tidak_pernah_lewat_llm(db):
    """LLM pernah menyajikan menu dengan makan siang dan malam hilang sama
    sekali. Penjagaan grounding hanya menolak angka yang dikarang, bukan data
    yang dibuang, jadi omisi lolos."""
    from app.food_matcher.matcher import FoodMatcher
    from app.llm import templates as T
    from app.orchestrator.session import Sesi
    from app.core.models import ProfilPengguna

    class EmbedderPalsu:
        nama_model = None

        def embed(self, teks):
            return [[0.0] * 8 for _ in teks]

        def embed_satu(self, teks):
            return [0.0] * 8

    s = Sesi(matcher=FoodMatcher(embedder=EmbedderPalsu()), pakai_llm=True)
    s.set_profil(ProfilPengguna(nama="Budi", gender=Gender.PRIA, umur=25,
                                tinggi=175, berat=70, target_berat=65,
                                aktivitas=Aktivitas.SEDANG))

    def jangan_dipanggil(*a, **k):
        raise AssertionError("menu tidak boleh diserahkan ke LLM")

    import app.llm.responder as R
    asli = R.balas_mealplan
    R.balas_mealplan = jangan_dipanggil
    try:
        teks = s._pesan_mealplan()
    finally:
        R.balas_mealplan = asli

    for nama in URUTAN_SLOT:
        assert nama.lower() in teks.lower()


# ---------------------------------------------------------------- Per waktu makan
def _sesi_dengan_menu():
    from app.core.models import Aktivitas, Gender, ProfilPengguna
    from app.food_matcher.matcher import FoodMatcher
    from app.orchestrator.session import Sesi
    s = Sesi(FoodMatcher(), pakai_llm=False)
    s.set_profil(ProfilPengguna(nama="U", gender=Gender.PRIA, umur=25, tinggi=175,
                                berat=80, target_berat=72, aktivitas=Aktivitas.SEDANG))
    return s


def test_minta_rekomendasi_satu_waktu_makan_saja():
    """Peserta minta menu makan malam dan diberi menu sehari penuh."""
    s = _sesi_dengan_menu()
    balasan = s.pesan("berikan rekomendasi untuk makan malam")
    assert "makan malam" in balasan.lower()
    assert "sarapan" not in balasan.lower()


def test_minta_menu_tanpa_sebut_waktu_tetap_penuh():
    s = _sesi_dengan_menu()
    balasan = s.pesan("minta menu").lower()
    for nama, _, _ in SLOT:
        assert nama.lower() in balasan


def test_makan_sesuai_menu_dicatat_isinya():
    s = _sesi_dengan_menu()
    s.pesan("berikan rekomendasi untuk makan malam")
    malam = next(sl for sl in s._mealplan.slots if sl.nama == "Makan malam")
    s.pesan("oke aku makan malam sesuai dengan menu yang kamu berikan")
    assert [n for n, _ in s._catatan_hari] == [it.nama for it in malam.items]
    assert s.total_kalori_hari_ini == pytest.approx(malam.total_kalori, abs=1)


def test_makan_sesuai_menu_tidak_dihitung_dua_kali():
    s = _sesi_dengan_menu()
    s.pesan("minta menu semua")
    s.pesan("aku makan malam sesuai rekomendasimu")
    jumlah = len(s._catatan_hari)
    balasan = s.pesan("saya makan malam sesuai dengan rekomendasimu").lower()
    assert "dua kali" in balasan
    assert len(s._catatan_hari) == jumlah


def test_sesuai_menu_tanpa_waktu_makan_ditanya():
    s = _sesi_dengan_menu()
    s.pesan("minta menu")
    assert "yang mana" in s.pesan("aku makan sesuai rekomendasimu").lower()


def test_setuju_singkat_setelah_menu_waktu_makan_dicatat():
    s = _sesi_dengan_menu()
    s.pesan("saya mau makan malam sama kayak yang kamu berikan listnya")
    malam = next(sl for sl in s._mealplan.slots if sl.nama == "Makan malam")
    s.pesan("iya catat itu")
    assert [n for n, _ in s._catatan_hari] == [it.nama for it in malam.items]
    assert s.total_kalori_hari_ini == pytest.approx(malam.total_kalori, abs=1)


def test_setuju_singkat_tanpa_kata_catat_tetap_dicatat():
    s = _sesi_dengan_menu()
    s.pesan("minta menu makan malam")
    malam = next(sl for sl in s._mealplan.slots if sl.nama == "Makan malam")
    s.pesan("gas")
    assert s.total_kalori_hari_ini == pytest.approx(malam.total_kalori, abs=1)


def test_setuju_singkat_atas_menu_penuh_ditanya_lalu_dicatat():
    s = _sesi_dengan_menu()
    s.pesan("minta menu semua")
    assert "yang mana" in s.pesan("oke catat aja").lower()
    siang = next(sl for sl in s._mealplan.slots if sl.nama == "Makan siang")
    s.pesan("makan siang")
    assert s.total_kalori_hari_ini == pytest.approx(siang.total_kalori, abs=1)


def test_setuju_singkat_tanpa_menu_tidak_mencatat_apa_pun():
    s = _sesi_dengan_menu()
    s.pesan("gas")
    assert s._catatan_hari == []


def test_setuju_singkat_tidak_merebut_konfirmasi_makanan():
    s = _sesi_dengan_menu()
    s.pesan("minta menu makan malam")
    s.pesan("aku makan ayam goreng")
    s.pesan("iya")
    assert all("nasi" not in n for n, _ in s._catatan_hari)
    assert len(s._catatan_hari) <= 1


# ---------------------------------------------------------------- Opsi per kelompok
def test_opsi_slot_memberi_beberapa_pilihan_per_kelompok(db):
    from app.planner.mealplan import JUMLAH_OPSI, opsi_slot
    mp = susun_mealplan(db, _target(), benih=3)
    for slot in mp.slots:
        grup = opsi_slot(db, slot)
        assert len(grup) == len(slot.items)
        for (kategori, opsi), item in zip(grup, slot.items):
            assert kategori == item.kategori
            assert opsi[0] is item
            assert 2 <= len(opsi) <= JUMLAH_OPSI
            assert len({o.nama for o in opsi}) == len(opsi)


def test_opsi_pokok_sepadan_kalorinya(db):
    """Pilihan pengganti pokok ditawarkan pada kalori yang sama, gram berbeda,
    supaya jatah waktu makan itu tetap terpenuhi pilihan mana pun yang diambil."""
    from app.planner.mealplan import GRAM_MAX, GRAM_MIN, opsi_slot
    mp = susun_mealplan(db, _target(), benih=3)
    slot = next(sl for sl in mp.slots if sl.nama == "Makan malam")
    kategori, opsi = next((k, o) for k, o in opsi_slot(db, slot) if k == "pokok")
    for o in opsi:
        assert GRAM_MIN <= o.gram <= GRAM_MAX
        assert abs(o.kalori - opsi[0].kalori) <= 2


def test_satu_bahan_tidak_muncul_dua_kali_dalam_sehari(db):
    """Satu bahan bisa punya beberapa baris dengan kalori berbeda, mis. dua
    entri bayam; tanpa penyaringan nama, satu menu memuatnya dua kali."""
    for benih in range(12):
        mp = susun_mealplan(db, _target(), benih=benih)
        nama = [it.nama for sl in mp.slots for it in sl.items
                if it.kategori in ("sayur", "buah")]
        assert len(nama) == len(set(nama)), (benih, nama)


def test_tampilan_menu_dipecah_satu_pesan_per_waktu_makan(db):
    from app.llm import templates as T
    from app.planner.mealplan import opsi_slot
    mp = susun_mealplan(db, _target(), benih=3)
    teks = T.mealplan_opsi(mp, [opsi_slot(db, sl) for sl in mp.slots])
    bagian = teks.split(T.PEMISAH_BUBBLE)
    assert len(bagian) == len(mp.slots)
    for slot, isi in zip(mp.slots, bagian):
        assert slot.nama.lower() in isi.lower()
        assert isi.count("(pilih satu)") == len(slot.items)
    assert teks.count("Karbohidrat") == JUMLAH_UTAMA
    assert teks.count("Buah") == JUMLAH_SNACK
    assert "target" in bagian[-1]


def test_tampilan_satu_waktu_makan_hanya_waktu_itu(db):
    from app.llm import templates as T
    from app.planner.mealplan import opsi_slot
    mp = susun_mealplan(db, _target(), benih=3)
    slot = next(sl for sl in mp.slots if sl.nama == "Sarapan")
    teks = T.slot_opsi(slot, opsi_slot(db, slot))
    assert "Sarapan".lower() in teks.lower()
    assert "Makan siang" not in teks
    assert teks.count("Karbohidrat") == 1


# ---------------------------------------------------------------- Tawaran pilihan
def test_minta_rekomendasi_menawarkan_pilihan_dulu():
    """Menu sehari penuh empat pesan sekaligus, padahal yang ditanya sering
    satu waktu makan saja."""
    s = _sesi_dengan_menu()
    balasan = s.pesan("enaknya makan apa ya?")
    for nama, _, _ in SLOT:
        assert nama in balasan
    assert "Karbohidrat" not in balasan
    assert s.opsi_balasan[:len(SLOT)] == [nama for nama, _, _ in SLOT]


def test_nomor_pilihan_menu_diterima():
    s = _sesi_dengan_menu()
    s.pesan("enaknya makan apa ya?")
    balasan = s.pesan("2")
    assert SLOT[1][0].lower() in balasan.lower()
    assert "Karbohidrat" in balasan
    assert s._catatan_hari == []


def test_pilihan_terakhir_adalah_sisa_jatah():
    s = _sesi_dengan_menu()
    s.pesan("aku makan nasi goreng")
    s.pesan("enaknya makan apa ya?")
    balasan = s.pesan(str(len(SLOT) + 1))
    assert "sisa jatah" in balasan.lower()


def test_semua_melewati_tawaran_dan_beri_sehari_penuh():
    s = _sesi_dengan_menu()
    s.pesan("enaknya makan apa ya?")
    balasan = s.pesan("semua")
    assert balasan.count("(pilih satu)") >= len(SLOT)


def test_sebut_waktu_makan_langsung_tanpa_ditawari():
    s = _sesi_dengan_menu()
    balasan = s.pesan("rekomendasi makan malam dong")
    assert "Karbohidrat" in balasan
    assert "Mau menu untuk yang mana" not in balasan


def test_jawaban_di_luar_pilihan_tidak_dipaksa():
    """Pengguna yang ganti topik tidak boleh terkunci di pertanyaan menu."""
    s = _sesi_dengan_menu()
    s.pesan("enaknya makan apa ya?")
    balasan = s.pesan("aku makan nasi goreng")
    assert [n for n, _ in s._catatan_hari] == ["nasi goreng"]
    assert "dicatat" in balasan


# ---------------------------------------------------------------- Setuju menu sisa
SETUJU = ["yaudah aku makan itu semua", "oke makan itu", "gas", "catat aja",
          "iya catat itu", "aku makan semuanya"]


@pytest.mark.parametrize("jawab", SETUJU)
def test_setuju_menu_sisa_langsung_dicatat(jawab):
    """Menu penutup sisa jatah dulu tidak bisa disetujui sama sekali, karena
    ia bukan salah satu waktu makan di rencana harian."""
    s = _sesi_dengan_menu()
    s.pesan("aku makan nasi goreng")
    sebelum = len(s._catatan_hari)
    s.pesan("makanan apa buat nutup sisa kaloriku")
    balasan = s.pesan(jawab)
    assert "aku catat pilihan pertama" in balasan
    assert len(s._catatan_hari) == sebelum + 3


def test_setuju_menu_sisa_mengikuti_pilihan_yang_ditampilkan():
    s = _sesi_dengan_menu()
    s.pesan("aku makan nasi goreng")
    tampil = s.pesan("makanan apa buat nutup sisa kaloriku")
    s.pesan("gas")
    for nama, _ in s._catatan_hari[1:]:
        assert nama in tampil


def test_lapor_makanan_lain_tidak_direbut_menu_sisa():
    s = _sesi_dengan_menu()
    s.pesan("makanan apa buat nutup sisa kaloriku")
    s.pesan("aku makan ayam goreng")
    assert [n for n, _ in s._catatan_hari] == ["ayam goreng"]


def test_setuju_menu_satu_waktu_makan_juga_bisa():
    s = _sesi_dengan_menu()
    s.pesan("rekomendasi makan malam dong")
    s.pesan("yaudah aku makan itu semua")
    assert len(s._catatan_hari) == 3
