"""
Unit test NLU (Tahap 3): klasifikasi intent + ekstraksi entitas.

Kalimat uji sengaja memakai bahasa Indonesia informal ("gua", "nasgor",
"abis makan") sesuai target sistem.
"""

import pytest

from app.core.models import Aktivitas, Gender, Goal, Intent
from app.nlu.entity import ekstrak_entitas, ekstrak_makanan
from app.nlu.intent import klasifikasi_intent
from app.nlu.nlu import analisis


# ==================================================================
# Klasifikasi intent
# ==================================================================

@pytest.mark.parametrize(
    "teks,intent",
    [
        ("gua abis makan nasgor", Intent.LAPOR_MAKANAN),
        ("tadi sarapan roti sama telur", Intent.LAPOR_MAKANAN),
        ("nasi goreng berapa kalori?", Intent.TANYA_KALORI),
        ("berapa kalori sepiring nasi padang", Intent.TANYA_KALORI),
        ("gua cowok umur 25 tinggi 175 berat 70 kg", Intent.SET_PROFILE),
        ("aku wanita 30 tahun", Intent.SET_PROFILE),
        ("gua mau cutting", Intent.SET_GOAL),
        ("target berat gua 65 kg", Intent.SET_GOAL),
        ("pengen bulking dong", Intent.SET_GOAL),
        ("progres gua hari ini gimana?", Intent.CEK_PROGRESS),
        ("sisa kalori gua berapa", Intent.CEK_PROGRESS),
        ("enaknya makan apa ya buat diet", Intent.MINTA_MEALPLAN),
        ("bang lagi males banget nih olahraga", Intent.BUTUH_MOTIVASI),
        ("gua capek pengen nyerah", Intent.BUTUH_MOTIVASI),
        ("halo bang apa kabar", Intent.FALLBACK),
    ],
)
def test_klasifikasi_intent(teks, intent):
    assert klasifikasi_intent(teks) == intent


def test_lapor_dicek_sebelum_tanya():
    # ada 'makan' -> lapor_makanan, walau ada kata 'kalori' juga
    assert klasifikasi_intent("abis makan nasgor tadi") == Intent.LAPOR_MAKANAN


def test_goal_menang_atas_profile():
    # "target berat 65 kg" punya data kg (biometrik) TAPI penanda goal menang
    assert klasifikasi_intent("target berat 65 kg") == Intent.SET_GOAL


# ==================================================================
# Ekstraksi entitas biometrik
# ==================================================================

def test_ekstrak_profil_lengkap():
    ent = ekstrak_entitas("gua cowok umur 25 tinggi 175 cm berat 70 kg")
    assert ent.gender == Gender.PRIA
    assert ent.umur == 25
    assert ent.tinggi == 175.0
    assert ent.berat == 70.0


def test_ekstrak_gender_variasi():
    assert ekstrak_entitas("aku cewek").gender == Gender.WANITA
    assert ekstrak_entitas("saya perempuan").gender == Gender.WANITA
    assert ekstrak_entitas("gua laki-laki").gender == Gender.PRIA


def test_ekstrak_aktivitas():
    assert ekstrak_entitas("olahraga berat tiap hari").aktivitas == Aktivitas.BERAT
    assert ekstrak_entitas("aktivitas ringan aja").aktivitas == Aktivitas.RINGAN
    assert ekstrak_entitas("jarang olahraga").aktivitas == Aktivitas.RINGAN


def test_berat_badan_bukan_aktivitas():
    # "target berat 65 kg" / "berat badan" -> 'berat' di sini = bobot, BUKAN
    # aktivitas berat. Regression guard untuk bug ambiguitas kata 'berat'.
    ent = ekstrak_entitas("target berat gua 65 kg mau cutting", ada_konteks_goal=True)
    assert ent.aktivitas is None
    assert ekstrak_entitas("berat badan gua 70 kg").aktivitas is None


def test_ekstrak_goal():
    assert ekstrak_entitas("mau cutting").goal == Goal.CUTTING
    assert ekstrak_entitas("pengen bulking").goal == Goal.BULKING


def test_target_berat_dengan_konteks_goal():
    # dengan konteks goal, angka kg -> target_berat
    ent = ekstrak_entitas("target 65 kg", ada_konteks_goal=True)
    assert ent.target_berat == 65.0
    assert ent.berat is None


def test_dua_angka_kg_berat_dan_target():
    ent = ekstrak_entitas("berat gua 80 kg mau ke 70 kg")
    assert ent.berat == 80.0
    assert ent.target_berat == 70.0


# ==================================================================
# Ekstraksi porsi & makanan
# ==================================================================

def test_ekstrak_porsi_angka():
    assert ekstrak_entitas("makan nasi 2 porsi").porsi == 2.0


def test_ekstrak_porsi_kata():
    assert ekstrak_entitas("makan nasi dua piring").porsi == 2.0


def test_ekstrak_makanan_buang_pemicu():
    assert ekstrak_makanan("gua abis makan nasi goreng") == "nasi goreng"


def test_ekstrak_makanan_buang_porsi():
    assert ekstrak_makanan("tadi makan ayam bakar 2 porsi") == "ayam bakar"


def test_ekstrak_makanan_dari_pertanyaan():
    assert ekstrak_makanan("nasi padang berapa kalori") == "nasi padang"


# ==================================================================
# Orkestrator penuh
# ==================================================================

def test_analisis_lapor_makanan_lengkap():
    hasil = analisis("gua abis makan nasgor 2 porsi")
    assert hasil.intent == Intent.LAPOR_MAKANAN
    assert hasil.entities.makanan == "nasgor"
    assert hasil.entities.porsi == 2.0


def test_analisis_set_profile_lengkap():
    hasil = analisis("gua pria umur 25 tinggi 175 cm berat 70 kg aktivitas sedang")
    assert hasil.intent == Intent.SET_PROFILE
    assert hasil.entities.gender == Gender.PRIA
    assert hasil.entities.umur == 25
    assert hasil.entities.tinggi == 175.0
    assert hasil.entities.berat == 70.0
    assert hasil.entities.aktivitas == Aktivitas.SEDANG


def test_analisis_makanan_tidak_diekstrak_untuk_motivasi():
    # intent motivasi tak boleh mengekstrak makanan
    hasil = analisis("gua lagi males banget")
    assert hasil.intent == Intent.BUTUH_MOTIVASI
    assert hasil.entities.makanan is None


def test_pisah_makanan_multi():
    from app.nlu.entity import pisah_makanan
    d = dict(pisah_makanan("nasi dengan 10 tusuk sate"))
    assert d.get("nasi") == 1.0
    assert d.get("sate") == 10.0


def test_pisah_makanan_tunggal():
    from app.nlu.entity import pisah_makanan
    assert len(pisah_makanan("nasi goreng")) == 1        # tanpa penghubung -> 1 item


# ==================================================================
# Lapisan cadangan menambal celah kosakata model
# ==================================================================

@pytest.mark.parametrize("teks", [
    "mealplan", "meal plan", "minta mealplan", "minta meal plan",
    "rencana makan", "jadwal makan", "atur makan hari ini",
])
def test_mealplan_dikenali_regex(teks):
    # kata "mealplan" sempat tak dikenali kedua lapisan, sehingga pengguna yang
    # mengetik nama fiturnya sendiri justru dapat balasan basa-basi
    assert klasifikasi_intent(teks) == Intent.MINTA_MEALPLAN


@pytest.mark.parametrize("teks", [
    "mealplan", "minta mealplan", "meal plan",
])
def test_mealplan_dikenali_jalur_penuh(teks):
    # FALLBACK dari model harus diserahkan ke regex, bukan dipakai apa adanya
    assert analisis(teks).intent == Intent.MINTA_MEALPLAN


def test_model_fallback_diserahkan_ke_regex(monkeypatch):
    import app.nlu.nlu as nlu

    class ModelPalsu:
        def klasifikasi(self, teks):
            return Intent.FALLBACK

    monkeypatch.setattr(nlu, "_pakai_model", lambda env: True)
    monkeypatch.setitem(
        __import__("sys").modules, "app.nlu.intent_model",
        type("M", (), {"get_intent_model": staticmethod(lambda: ModelPalsu()),
                       "tersedia": staticmethod(lambda: True)})())
    assert nlu._klasifikasi("gua abis makan nasgor") == Intent.LAPOR_MAKANAN


def test_omong_kosong_tetap_fallback():
    assert analisis("asdkjhasd qweqwe").intent == Intent.FALLBACK


# ==================================================================
# Pembersihan nama makanan & jumlah porsi
# ==================================================================

def test_satuan_porsi_tidak_ada_yang_menyatu():
    from app.nlu.entity import KATA_PORSI
    # koma yang hilang pernah menyatukan "butir" + "sendok" jadi "butirsendok",
    # sehingga keduanya tak pernah dikenali
    assert "butir" in KATA_PORSI
    assert "sendok" in KATA_PORSI
    assert not [k for k in KATA_PORSI if k not in {"bungkusnya"} and len(k) > 8]


@pytest.mark.parametrize("kalimat,nama,porsi", [
    ("telur 2 butir", "telur", 2.0),
    ("nasi 2 sendok", "nasi", 2.0),
    ("roti putih 2 lembar", "roti putih", 2.0),
    ("apel 2", "apel", 2.0),
    ("sate 10 tusuk", "sate", 10.0),
])
def test_jumlah_porsi_terbaca(kalimat, nama, porsi):
    from app.nlu.entity import pisah_makanan
    assert dict(pisah_makanan(kalimat)) == {nama: porsi}


def test_takaran_gram_bukan_jumlah_porsi():
    # "nasi 250" tanpa satuan tidak dianggap jumlah porsi
    from app.nlu.entity import _cari_porsi, cari_takaran
    assert _cari_porsi("nasi 250") is None
    # "100 gram" terbaca sebagai berat, bukan 100 porsi
    assert cari_takaran("nasi 100 gram") == (100.0, "gram")


def test_satuan_rumah_tangga_terbaca():
    from app.nlu.entity import cari_takaran
    assert cari_takaran("roti putih 2 lembar") == (2.0, "lembar")
    assert cari_takaran("telur 2 butir") == (2.0, "butir")
    assert cari_takaran("sate ayam 10 tusuk") == (10.0, "tusuk")
    assert cari_takaran("sepiring nasi") == (1.0, "piring")
    assert cari_takaran("nasi 250 g") == (250.0, "gram")
    assert cari_takaran("apel 2") == (2.0, None)


def test_pisah_takaran_bawa_satuan():
    from app.nlu.entity import pisah_takaran
    assert pisah_takaran("roti 2 lembar dan telur 1 butir") == [
        ("roti", 2.0, "lembar"), ("telur", 1.0, "butir")]


@pytest.mark.parametrize("kalimat", [
    "hari ini makan nasi",
    "kemarin makan nasi",
    "tadi pagi makan nasi",
    "barusan makan nasi",
])
def test_kata_waktu_tidak_menempel_ke_nama_makanan(kalimat):
    # "hari ini makan nasi" pernah jadi "hari ini nasi", lalu dicocokkan ke
    # emping beras 403 kkal
    from app.nlu.entity import pisah_makanan
    assert dict(pisah_makanan(kalimat)) == {"nasi": 1.0}


def test_banyak_makanan_dalam_satu_kalimat():
    from app.nlu.entity import pisah_makanan
    d = dict(pisah_makanan("hari ini makan nasi, ayam kecap 1, tempe orek"))
    assert set(d) == {"nasi", "ayam kecap", "tempe orek"}


@pytest.mark.parametrize("kalimat, jam", [
    ("3 setengah jam", 3.5),
    ("4 setengah jam", 4.5),
    ("10 setengah jam", 10.5),
    ("empat setengah jam", 4.5),
    ("sebelas setengah jam", 11.5),
    ("dua belas setengah jam", 12.5),
    ("dua puluh jam", 20.0),
    ("satu jam setengah", 1.5),
    ("sejam setengah", 1.5),
    ("seperempat jam", 0.25),
    ("tiga perempat jam", 0.75),
    ("stengah jam", 0.5),
    ("1,5 jam", 1.5),
    ("90 menit", 1.5),
    ("2 jaman", 2.0),
    ("1 jam 25 menit", 1.4167),
])
def test_durasi_beragam_bentuk(kalimat, jam):
    from app.nlu.entity import cari_durasi_jam
    assert cari_durasi_jam(kalimat) == pytest.approx(jam, abs=0.01)


@pytest.mark.parametrize("kalimat, jam", [
    ("10 jam lebih 10 menit", 10.167),
    ("10 jam kurang 20 menit", 9.667),
    ("2 jam kurang seperempat", 1.75),
])
def test_durasi_lebih_dan_kurang(kalimat, jam):
    """'kurang' dulu ditambahkan, bukan dikurangi: '10 jam kurang 20 menit'
    tercatat 10,33 jam padahal 9,67 jam."""
    from app.nlu.entity import cari_durasi_jam
    assert cari_durasi_jam(kalimat) == pytest.approx(jam, abs=0.01)


@pytest.mark.parametrize("kalimat, jam", [
    ("jam 6 sampai jam 7", 1.0),
    ("jam 6-7", 1.0),
    ("dari jam 19.00 sampai 21.00", 2.0),
    ("jam 19:30 sampai 21:00", 1.5),
    ("jam 23.00 sampai 01.00", 2.0),
    ("dari jam 7 pagi sampai jam 9 pagi", 2.0),
    ("jam 11 malam sampai jam 1 pagi", 2.0),
    ("jam 5 sore sampai jam 7 malam", 2.0),
])
def test_durasi_dari_rentang_jam(kalimat, jam):
    """Peserta menulis jam mulai dan selesai, bukan lamanya."""
    from app.nlu.entity import cari_durasi_jam
    assert cari_durasi_jam(kalimat) == pytest.approx(jam, abs=0.01)


@pytest.mark.parametrize("kalimat", ["voli", "jam 6", "makan nasi 2 porsi", "lari"])
def test_bukan_durasi_tidak_dibaca(kalimat):
    from app.nlu.entity import cari_durasi_jam
    assert cari_durasi_jam(kalimat) is None


def test_durasi_n_setengah_jam():
    """'3 setengah jam' dulu terbaca 0,5 jam karena angkanya hilang: hanya
    frasa 'setengah jam' yang tertangkap."""
    from app.nlu.entity import cari_durasi_jam
    assert cari_durasi_jam("3 setengah jam") == 3.5
    assert cari_durasi_jam("voli 3 setengah jam") == 3.5
    assert cari_durasi_jam("satu setengah jam") == 1.5
    assert cari_durasi_jam("setengah jam") == 0.5
    assert cari_durasi_jam("1 jam 25 menit") == pytest.approx(1.417, abs=0.002)


def test_nama_olahraga_tanpa_sisa_durasi():
    from app.nlu.entity import ekstrak_olahraga
    assert ekstrak_olahraga("voli 3 setengah jam") == "voli"
    assert ekstrak_olahraga("main voli 3 setengah jam") == "main voli"
    assert ekstrak_olahraga("habis main voli jam 6 sampai jam 7") == "main voli"
    assert ekstrak_olahraga("lari 10 jam kurang 20 menit") == "lari"
    assert ekstrak_olahraga("gua abis lari cepat 1 jam") == "lari cepat"
