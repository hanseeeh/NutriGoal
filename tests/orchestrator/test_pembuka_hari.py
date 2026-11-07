"""Unit test pembuka percakapan harian: pengguna yang kembali di hari baru
disambut sekali, tidak diulang, dan riwayat hari lampau tidak disentuh."""

from datetime import date, timedelta

import pytest

from app.api.main import _pembuka_hari
from app.core.models import Aktivitas, Gender, ProfilPengguna
from app.food_matcher.matcher import FoodMatcher
from app.orchestrator.session import Sesi

ROW = {"id": "p1"}


@pytest.fixture
def tersimpan(monkeypatch):
    catat: list[tuple[str, str, str]] = []
    import app.api.main as M
    monkeypatch.setattr(M.repo, "simpan_percakapan",
                        lambda pid, peran, teks: catat.append((pid, peran, teks)))
    return catat


def _sesi_siap() -> Sesi:
    s = Sesi(FoodMatcher(), pakai_llm=False)
    s.set_profil(ProfilPengguna(nama="Budi", gender=Gender.PRIA, umur=25,
                                tinggi=175, berat=70, target_berat=65,
                                aktivitas=Aktivitas.SEDANG))
    return s


def test_hari_kosong_dibuka_dengan_sapaan(tersimpan):
    pesan = _pembuka_hari(ROW, _sesi_siap(), date.today(), [])
    assert len(pesan) == 2
    assert "Halo lagi, Budi!" in pesan[0]["teks"]
    assert "laporkan makanan" in pesan[1]["teks"]
    assert len(tersimpan) == 2


def test_sapaan_harian_memuat_target_kalori(tersimpan):
    s = _sesi_siap()
    pesan = _pembuka_hari(ROW, s, date.today(), [])
    assert f"{s.target.target_kalori:.0f} kkal" in pesan[0]["teks"]


def test_hari_yang_sudah_ada_pesannya_tidak_ditambahi(tersimpan):
    lama = [{"peran": "asisten", "teks": "halo"}]
    assert _pembuka_hari(ROW, _sesi_siap(), date.today(), lama) == lama
    assert tersimpan == []


def test_riwayat_hari_lampau_tidak_disentuh(tersimpan):
    kemarin = date.today() - timedelta(days=1)
    assert _pembuka_hari(ROW, _sesi_siap(), kemarin, []) == []
    assert tersimpan == []


def test_tanpa_target_belum_dibuka(tersimpan):
    s = Sesi(FoodMatcher(), pakai_llm=False)
    s.set_profil(ProfilPengguna(nama="Budi"))
    assert _pembuka_hari(ROW, s, date.today(), []) == []
    assert tersimpan == []


def test_pengguna_yang_dirujuk_dokter_tidak_dibuka(tersimpan):
    s = Sesi(FoodMatcher(), pakai_llm=False)
    s.set_profil(ProfilPengguna(nama="Budi", gender=Gender.PRIA, umur=14,
                                tinggi=160, berat=45, aktivitas=Aktivitas.SEDANG))
    assert s.perlu_dokter
    assert _pembuka_hari(ROW, s, date.today(), []) == []
    assert tersimpan == []
