"""Unit test revisi menu per komponen: pengguna menolak atau menukar satu
bahan, bahan lain di waktu makan itu dibiarkan."""

import pytest

from app.core.models import Aktivitas, Gender, ProfilPengguna
from app.food_matcher.matcher import FoodMatcher
from app.orchestrator.session import Sesi
from app.planner.mealplan import pilihan_lain, susun_mealplan


@pytest.fixture(scope="module")
def matcher_asli() -> FoodMatcher:
    return FoodMatcher()


def _sesi(matcher_asli, benih: int = 3) -> Sesi:
    s = Sesi(matcher_asli, pakai_llm=False)
    s.set_profil(ProfilPengguna(nama="Budi", gender=Gender.PRIA, umur=25,
                                tinggi=175, berat=70, target_berat=65,
                                aktivitas=Aktivitas.SEDANG))
    s._mealplan = susun_mealplan(matcher_asli.daftar_makanan, s.target,
                                 s.profil.alergi, benih=benih)
    assert s._mealplan is not None
    return s


def _slot(s, nama: str):
    return next(sl for sl in s._mealplan.slots if sl.nama == nama)


def _isi(mp) -> list[list[str]]:
    return [[it.nama for it in s.items] for s in mp.slots]


def _benih_nama_ganda(matcher_asli, target) -> tuple[int, str]:
    """Nama yang sama bisa muncul di beberapa waktu makan, mis. roti putih di
    sarapan dan makan malam. Cari menu seperti itu untuk menguji disambiguasi."""
    for b in range(80):
        mp = susun_mealplan(matcher_asli.daftar_makanan, target, [], benih=b)
        hitung: dict[str, int] = {}
        for s in mp.slots:
            for it in s.items:
                hitung[it.nama] = hitung.get(it.nama, 0) + 1
        ganda = [n for n, c in hitung.items() if c > 1]
        if ganda:
            return b, ganda[0]
    pytest.skip("tidak ada menu dengan nama berulang di 80 benih pertama")


def test_ganti_hanya_komponen_yang_disebut(matcher_asli):
    s = _sesi(matcher_asli)
    sebelum = _isi(s._mealplan)
    sayur = _slot(s, "Makan malam").items[-1].nama
    lain = "bayam" if sayur != "bayam" else "kangkung"
    s.pesan(f"ganti {sayur} di makan malam jadi {lain}")
    sesudah = _isi(s._mealplan)
    i = next(k for k, sl in enumerate(s._mealplan.slots) if sl.nama == "Makan malam")
    assert sebelum[:i] == sesudah[:i]
    assert sebelum[i + 1:] == sesudah[i + 1:]
    assert sesudah[i][:-1] == sebelum[i][:-1]
    assert sesudah[i][-1] != sebelum[i][-1]


def test_permintaan_ganti_tidak_tercatat_sebagai_makan(matcher_asli):
    """Permintaan ganti dulu dibaca sebagai lapor makanan, sehingga bahan yang
    justru ditolak malah memotong jatah kalori."""
    s = _sesi(matcher_asli)
    sayur = _slot(s, "Makan malam").items[-1].nama
    s.pesan(f"ganti {sayur} di makan malam jadi bayam")
    assert s._catatan_hari == []
    assert s.total_kalori_hari_ini == 0.0


def test_total_dihitung_ulang_setelah_ganti(matcher_asli):
    s = _sesi(matcher_asli)
    malam = _slot(s, "Makan malam").items[-1].nama
    s.pesan(f"ganti {malam} di makan malam jadi bayam")
    mp = s._mealplan
    for slot in mp.slots:
        assert slot.total_kalori == pytest.approx(sum(it.kalori for it in slot.items))
    assert mp.total_kalori == pytest.approx(sum(s.total_kalori for s in mp.slots))


def test_tolak_tanpa_sebut_pengganti(matcher_asli):
    s = _sesi(matcher_asli)
    slot = s._mealplan.slots[0]
    sayur = slot.items[-1].nama
    balasan = s.pesan(f"sarapan tidak mau {sayur}")
    assert sayur in balasan
    assert s._mealplan.slots[0].items[-1].nama != sayur
    assert s._mealplan.slots[0].items[-1].kategori == "sayur"


def test_nama_di_beberapa_slot_ditanya_dulu(matcher_asli):
    s0 = _sesi(matcher_asli)
    benih, nama = _benih_nama_ganda(matcher_asli, s0.target)
    s = _sesi(matcher_asli, benih=benih)
    sebelum = _isi(s._mealplan)
    balasan = s.pesan(f"ganti {nama}")
    assert "mana" in balasan.lower()
    assert _isi(s._mealplan) == sebelum
    assert s._ganti_menunggu is not None


def test_jawaban_slot_menentukan_yang_diganti(matcher_asli):
    s0 = _sesi(matcher_asli)
    benih, nama = _benih_nama_ganda(matcher_asli, s0.target)
    s = _sesi(matcher_asli, benih=benih)
    sebelum = _isi(s._mealplan)
    s.pesan(f"ganti {nama}")
    i_target = next(i for i, slot in enumerate(s._mealplan.slots)
                    if any(it.nama == nama for it in slot.items))
    s.pesan(f"yang {s._mealplan.slots[i_target].nama.lower()}")
    sesudah = _isi(s._mealplan)
    assert s._ganti_menunggu is None
    assert nama not in sesudah[i_target]
    for i in range(len(sebelum)):
        if i != i_target:
            assert sesudah[i] == sebelum[i]


def test_lintas_kategori_ditolak(matcher_asli):
    s = _sesi(matcher_asli)
    sebelum = _isi(s._mealplan)
    sayur = _slot(s, "Makan malam").items[-1].nama
    balasan = s.pesan(f"ganti {sayur} di makan malam jadi nasi").lower()
    assert "sayur" in balasan
    assert _isi(s._mealplan) == sebelum


def test_protein_hewani_boleh_ditukar_nabati(matcher_asli):
    """Ikan dan tempe mengisi peran yang sama, jadi penukaran ini tidak merusak
    komposisi waktu makan dan tidak boleh ditolak."""
    s = _sesi(matcher_asli)
    i_slot, i_item = next((i, j) for i, slot in enumerate(s._mealplan.slots)
                          for j, it in enumerate(slot.items)
                          if it.kategori == "protein_hewani")
    nama = s._mealplan.slots[i_slot].items[i_item].nama
    slot = s._mealplan.slots[i_slot].nama.lower()
    s.pesan(f"ganti {nama} di {slot} jadi tempe pasar")
    baru = s._mealplan.slots[i_slot].items[i_item]
    assert baru.nama == "tempe pasar"
    assert baru.kategori == "protein_nabati"


def test_pengganti_di_luar_daftar_sehat_ditolak(matcher_asli):
    s = _sesi(matcher_asli)
    sebelum = _isi(s._mealplan)
    sayur = _slot(s, "Makan malam").items[-1].nama
    balasan = s.pesan(f"ganti {sayur} di makan malam jadi rendang")
    assert "rendang" in balasan
    assert _isi(s._mealplan) == sebelum


def test_kalimat_lain_tidak_dibajak(matcher_asli):
    """Kata 'ubah' dan 'jadi' juga dipakai di luar urusan menu, jadi kalimat
    yang tidak menyebut komponen menu harus lewat ke perutean biasa."""
    s = _sesi(matcher_asli)
    balasan = s.pesan("ubah berat badanku jadi 68")
    assert "kkal" in balasan
    assert s._ganti_menunggu is None


def test_ganti_tanpa_menu_tidak_dicatat(matcher_asli):
    """Menu tidak disimpan ke basis data, jadi sesi bisa lupa menunya padahal
    pengguna masih melihatnya di riwayat chat."""
    s = Sesi(matcher_asli, pakai_llm=False)
    s.set_profil(ProfilPengguna(nama="Budi", gender=Gender.PRIA, umur=25,
                                tinggi=175, berat=70, target_berat=65,
                                aktivitas=Aktivitas.SEDANG))
    assert s._mealplan is None
    s.pesan("ganti roti putih")
    assert s._catatan_hari == []
    assert s.total_kalori_hari_ini == 0.0


def test_tutup_hari_melupakan_menu(matcher_asli):
    s = _sesi(matcher_asli)
    s.tutup_hari()
    assert s._mealplan is None
    assert s._ganti_menunggu is None


def test_pilihan_tidak_berulang(matcher_asli):
    """Satu bahan bisa punya beberapa baris di basis data; pilihan yang
    disodorkan pernah terbaca 'bayam, bayam, bayam'."""
    from app.planner.mealplan import kolam_peran
    kolam = kolam_peran(matcher_asli.daftar_makanan, "sayur")
    opsi = pilihan_lain(kolam, set())
    assert opsi
    assert len(opsi) == len(set(opsi))
