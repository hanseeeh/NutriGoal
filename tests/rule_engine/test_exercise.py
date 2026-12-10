"""Unit test fitur olahraga (MET): rumus, matcher, NLU, dan net di orkestrator."""

import pytest

from app.core.models import Aktivitas, Gender, Intent, ProfilPengguna
from app.nlu.entity import cari_durasi_jam, ekstrak_olahraga
from app.nlu.intent import klasifikasi_intent
from app.nlu.nlu import analisis
from app.rule_engine.exercise import OlahragaMatcher, hitung_kalori_olahraga


def test_hitung_kalori_olahraga():
    assert hitung_kalori_olahraga(70, 7.0, 1.0) == pytest.approx(490.0)
    assert hitung_kalori_olahraga(60, 8.0, 0.5) == pytest.approx(240.0)


@pytest.fixture(scope="module")
def matcher_olahraga() -> OlahragaMatcher:
    return OlahragaMatcher()


def test_matcher_indeks_id(matcher_olahraga):
    assert matcher_olahraga.cari("lari").met == pytest.approx(8.3)
    assert matcher_olahraga.cari("lari").kode == "12030"


def test_matcher_frasa_panjang_menang(matcher_olahraga):
    assert matcher_olahraga.cari("lari cepat").met == pytest.approx(11.0)


def test_matcher_beladiri(matcher_olahraga):
    assert matcher_olahraga.cari("silat").met == pytest.approx(10.3)


def test_matcher_tidak_ketemu(matcher_olahraga):
    assert matcher_olahraga.cari("asdf zxcv qwer") is None


@pytest.mark.parametrize("teks", [
    "gua abis lari 30 menit",
    "tadi olahraga gym 1 jam",
    "barusan renang setengah jam",
    "habis futsal tadi sore",
])
def test_intent_lapor_olahraga(teks):
    assert klasifikasi_intent(teks) == Intent.LAPOR_OLAHRAGA


@pytest.mark.parametrize("teks,jam", [
    ("30 menit", 0.5),
    ("1 jam", 1.0),
    ("1 jam 30 menit", 1.5),
    ("sejam", 1.0),
    ("setengah jam", 0.5),
    ("90 menit", 1.5),
])
def test_cari_durasi(teks, jam):
    assert cari_durasi_jam(teks) == pytest.approx(jam)


def test_ekstrak_olahraga_buang_pemicu():
    assert ekstrak_olahraga("gua abis lari 30 menit") == "lari"
    assert ekstrak_olahraga("tadi olahraga gym 1 jam") == "gym"


def test_analisis_lapor_olahraga():
    hasil = analisis("gua abis lari 30 menit")
    assert hasil.intent == Intent.LAPOR_OLAHRAGA
    assert hasil.entities.olahraga == "lari"
    assert hasil.entities.durasi_jam == pytest.approx(0.5)


def _profil() -> ProfilPengguna:
    return ProfilPengguna(nama="Budi", gender=Gender.PRIA, umur=25, tinggi=175,
                          berat=70, target_berat=65, aktivitas=Aktivitas.SEDANG)


def test_catat_olahraga_kurangi_net(sesi):
    sesi.set_profil(_profil())
    sesi.catat_makanan("ayam bakar")
    info = sesi.catat_olahraga("lari", 0.5)
    assert info["status"] == "ok"
    assert info["kalori"] == pytest.approx(290.5, abs=0.1)
    assert sesi.total_olahraga_hari_ini == pytest.approx(290.5, abs=0.1)
    assert sesi.net_kalori_hari_ini == pytest.approx(220.0 - 290.5, abs=0.1)


def test_catat_olahraga_tidak_ketemu(sesi):
    sesi.set_profil(_profil())
    assert sesi.catat_olahraga("asdf zxcv qwer", 1.0)["status"] == "tidak_ketemu"


def test_catat_olahraga_tanpa_berat(sesi):
    sesi.profil = ProfilPengguna(nama="X")
    assert sesi.catat_olahraga("lari", 1.0)["status"] == "tanpa_berat"


def test_tutup_hari_pakai_kalori_masuk(sesi):
    sesi.set_profil(_profil())
    sesi.total_kalori_hari_ini = 2000.0
    sesi.total_olahraga_hari_ini = 500.0
    sesi.tutup_hari()
    assert sesi.akumulasi_selisih_kkal == pytest.approx(2594.3 - 2000.0, abs=0.5)
    assert sesi.total_olahraga_hari_ini == 0.0


def test_olahraga_tidak_menambah_jatah_makan(sesi):
    sesi.set_profil(_profil())
    sesi.total_kalori_hari_ini = 1800.0
    sebelum = sesi._sisa_jatah()
    sesi.total_olahraga_hari_ini = 500.0
    assert sesi._sisa_jatah() == pytest.approx(sebelum)
    assert sesi._sisa_jatah() == pytest.approx(sesi.target.target_kalori - 1800.0)


def test_peringatan_net_di_bawah_bmr(sesi):
    sesi.set_profil(_profil())
    sesi.catat_makanan("ayam bakar")
    sesi.pesan("gua abis lari 30 menit")       # intensitas ditanya dulu
    balasan = sesi.pesan("lari biasa")
    assert "berlebihan" in balasan.lower()


def test_lapor_olahraga_normal_end_to_end(sesi):
    sesi.set_profil(_profil())
    sesi.total_kalori_hari_ini = 2500.0
    sesi.pesan("gua abis lari 1 jam")          # intensitas ditanya dulu
    balasan = sesi.pesan("lari biasa")
    assert "581" in balasan



@pytest.mark.parametrize("typo, kode_benar", [
    ("joggning", "jogging"),
    ("joging", "jogging"),
    ("brenang", "berenang"),
    ("sepedah", "sepeda"),
    ("angkat bebam", "angkat beban"),
])
def test_fuzzy_memperbaiki_typo(typo, kode_benar):
    m = OlahragaMatcher()
    assert m.cari(typo) is not None
    assert m.cari(typo).kode == m.cari(kode_benar).kode


@pytest.mark.parametrize("bukan_olahraga", ["senang", "makan", "minum"])
def test_fuzzy_tidak_asal_cocok(bukan_olahraga):
    """Ambang 0.85 menjaga kata mirip tapi bukan olahraga tetap ditolak."""
    assert OlahragaMatcher().cari(bukan_olahraga) is None


@pytest.mark.parametrize("kegiatan", ["tidur", "baca buku", "nyetrika", "nyapu"])
def test_kegiatan_harian_dikenali_tapi_bukan_olahraga(kegiatan):
    """Compendium memuat kegiatan sehari-hari, bukan olahraga saja; keduanya
    harus terjangkau tapi tidak disebut dengan kata yang sama."""
    m = OlahragaMatcher()
    o = m.cari(kegiatan)
    assert o is not None
    assert not m.olahraga_betulan(o)


# ---------------------------------------------------------------- Varian olahraga
def test_voli_pantai_tidak_dihitung_sebagai_voli_indoor():
    """Aliasnya dulu menunjuk 15720 (non-competitive indoor, MET 3,0) padahal
    Compendium punya 15725 beach in sand MET 8,0. Selisihnya 2,7 kali."""
    from app.rule_engine.exercise import OlahragaMatcher
    om = OlahragaMatcher()
    assert om.cari("voli pantai").met == 8.0
    assert om.cari("voli kompetitif").met == 6.0
    assert om.cari("voli").met == 3.0


def test_alias_olahraga_semua_menunjuk_kode_yang_ada():
    import csv
    from app.rule_engine.exercise import PATH_ALIAS
    from app.food_matcher.loader import muat_makanan  # noqa: F401
    from pathlib import Path
    met_path = Path(PATH_ALIAS).parent / "met.csv"
    kode = {r["kode"] for r in csv.DictReader(open(met_path, encoding="utf-8"))}
    with open(PATH_ALIAS, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            assert r["kode"] in kode, f"alias {r['alias']!r} menunjuk kode hilang"


# ---------------------------------------------------------------- Tanya intensitas
@pytest.mark.parametrize("query,ditanya", [
    ("lari", True), ("sepeda", True), ("voli", True), ("renang", True),
    ("lari pagi", True),
    ("jalan", False), ("basket", False), ("yoga", False), ("gym", False),
    ("lari cepat", False), ("voli pantai", False), ("sepeda santai", False),
])
def test_varian_ditanya_hanya_saat_rentang_met_lebar(query, ditanya):
    """Satu kata seperti 'sepeda' menutupi MET 4,0 sampai 14,0, jadi menebak
    sendiri berarti selisih ratusan kalori per jam. Tapi kalau pengguna sudah
    menyebut intensitasnya, jangan bertanya lagi."""
    from app.rule_engine.exercise import OlahragaMatcher
    assert bool(OlahragaMatcher().varian(query)) is ditanya


def test_pilihan_varian_semuanya_bisa_dipilih_balik():
    from app.rule_engine.exercise import OlahragaMatcher
    om = OlahragaMatcher()
    for dasar in ("lari", "sepeda", "voli", "renang"):
        opsi = om.varian(dasar)
        assert len(opsi) >= 2
        met = [om.cari(o).met for o in opsi]
        assert all(m is not None for m in met)
        assert met == sorted(met), f"pilihan {dasar} tidak urut dari ringan ke berat"
        assert len(set(met)) == len(met), f"pilihan {dasar} ada yang MET-nya kembar"


def test_durasi_tidak_lagi_buntu(sesi):
    """Pertanyaan durasi dulu tidak menyimpan apa pun, jadi dijawab '30 menit'
    pun jenis olahraganya hilang dan bot bertanya lagi dari awal."""
    sesi.set_profil(_profil())
    sesi.total_kalori_hari_ini = 2500.0
    sesi.pesan("abis yoga")
    sesi.pesan("30 menit")
    assert [n for n, _, _ in sesi._olahraga_hari] == ["yoga"]


def test_jawaban_varian_dan_durasi_sekaligus(sesi):
    sesi.set_profil(_profil())
    sesi.total_kalori_hari_ini = 2500.0
    sesi.pesan("olahraga sepeda")
    sesi.pesan("sepeda santai 45 menit")
    nama, jam, kalori = sesi._olahraga_hari[0]
    assert nama == "sepeda santai"
    assert jam == pytest.approx(0.75, abs=0.01)
    assert kalori == pytest.approx(4.0 * 70 * 0.75, abs=1)


def test_abaikan_pertanyaan_varian_pakai_nilai_dasar(sesi):
    sesi.set_profil(_profil())
    sesi.total_kalori_hari_ini = 2500.0
    sesi.pesan("abis renang")
    sesi.pesan("40 menit")
    nama, _, _ = sesi._olahraga_hari[0]
    assert nama == "renang"


@pytest.mark.parametrize("pesan,nama,met", [
    ("abis sepeda cepat 30 menit", "sepeda cepat", 14.0),
    ("abis lari cepat 1 jam", "lari cepat", 11.0),
    ("abis voli pantai 1 jam", "voli pantai", 8.0),
    ("abis sepeda santai 1 jam", "sepeda santai", 4.0),
])
def test_intensitas_yang_ditulis_pengguna_tidak_hilang(sesi, pesan, nama, met):
    """Pengenal entitas memotong nama olahraga di kata pertama, sehingga
    'sepeda cepat' masuk sebagai 'sepeda' dan dihitung MET 7,5 alih-alih 14,0."""
    sesi.set_profil(_profil())
    sesi.total_kalori_hari_ini = 2500.0
    sesi.pesan(pesan)
    tercatat, jam, kalori = sesi._olahraga_hari[0]
    assert tercatat == nama
    assert kalori == pytest.approx(met * 70 * jam, abs=1)


def test_ganti_topik_saat_ditanya_tidak_jadi_nama_olahraga(sesi):
    """Pencocokan olahraga memakai substring, jadi 'sepeda' apa pun selalu
    ketemu dan jawaban ngawur sempat jadi 'sepeda makan nasi goreng'."""
    sesi.set_profil(_profil())
    sesi.total_kalori_hari_ini = 2500.0
    sesi.pesan("abis sepeda")
    balasan = sesi.pesan("makan nasi goreng")
    assert sesi._olahraga_hari == []
    assert "nasi goreng" in balasan
    assert "sepeda" not in balasan.lower()


def test_jawaban_satu_kata_diterima(sesi):
    sesi.set_profil(_profil())
    sesi.total_kalori_hari_ini = 2500.0
    sesi.pesan("abis voli 1 jam")
    sesi.pesan("pantai")
    assert sesi._olahraga_hari[0][0] == "voli pantai"


# ---------------------------------------------------------------- Ganti topik
def _jawab(sesi, *pesan):
    sesi.set_profil(_profil())
    sesi.total_kalori_hari_ini = 2500.0
    for p in pesan:
        sesi.pesan(p)
    return sesi._olahraga_hari


def test_ganti_olahraga_tidak_disambung(sesi):
    """'abis voli' lalu 'gua abis lari nih' sempat jadi olahraga khayalan
    'voli lari', karena pencocokan substring membuat gabungan itu tetap
    ketemu kode MET."""
    assert _jawab(sesi, "abis voli nih", "gua abis lari nih") == []
    assert sesi._olahraga_menunggu is not None       # kini bertanya soal lari


def test_ganti_olahraga_berdurasi_tidak_memakai_nama_lama(sesi):
    # durasinya sempat terbaca untuk olahraga yang lama: voli 1 jam
    tercatat = _jawab(sesi, "abis voli nih", "gua abis lari cepat 1 jam")
    assert [n for n, _, _ in tercatat] == ["lari cepat"]
    assert tercatat[0][2] == pytest.approx(11.0 * 70 * 1.0, abs=1)


@pytest.mark.parametrize("jawaban,harap", [
    ("pantai", "voli pantai"),
    ("voli pantai", "voli pantai"),
    ("kompetitif", "voli kompetitif"),
])
def test_kata_intensitas_tetap_dibaca_sebagai_jawaban(sesi, jawaban, harap):
    # kata intensitas tidak pernah menamai olahraga sendirian, jadi harus
    # dibedakan dari pergantian topik
    tercatat = _jawab(sesi, "abis voli 1 jam", jawaban)
    assert [n for n, _, _ in tercatat] == [harap]


@pytest.mark.parametrize("pangan", ["nasi", "ayam", "tahu", "tempe", "roti", "bakso"])
def test_kata_pangan_bukan_olahraga(pangan):
    # pencocokan dulu memakai substring mentah, sehingga "nasi" cocok di
    # tengah "gymnasium" dan dibaca sebagai voli kompetitif MET 6,0
    from app.rule_engine.exercise import OlahragaMatcher
    assert OlahragaMatcher().cari(pangan) is None


# ---------------------------------------------------------------- Saran olahraga
def test_saran_olahraga_terisi_dan_beragam(matcher_olahraga):
    """Peserta minta saran olahraga dan dibalas menu makanan."""
    from app.rule_engine.exercise import MET_BERAT, MET_RINGAN, saran_olahraga
    saran = saran_olahraga(matcher_olahraga, 80.0)
    assert len(saran) >= 4
    met = [m for _, m, _ in saran]
    assert min(met) < MET_RINGAN and max(met) >= MET_BERAT


def test_saran_olahraga_kalori_dari_rumus_met(matcher_olahraga):
    from app.rule_engine.exercise import hitung_kalori_olahraga, saran_olahraga
    for nama, met, kkal in saran_olahraga(matcher_olahraga, 80.0):
        assert kkal == round(hitung_kalori_olahraga(80.0, met, 1.0), 0)


def test_saran_olahraga_tanpa_pengulangan(matcher_olahraga):
    from app.rule_engine.exercise import saran_olahraga
    nama = [n for n, _, _ in saran_olahraga(matcher_olahraga, 80.0)]
    assert len(nama) == len(set(nama))
