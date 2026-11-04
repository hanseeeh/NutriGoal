"""Unit test keseragaman takaran porsi: satu bahan dengan dua nama tidak boleh
melaporkan satu porsi dengan dua angka berbeda."""

import pytest

from app.food_matcher.loader import PORSI_BAKU, muat_makanan


@pytest.fixture(scope="module")
def db():
    return muat_makanan()


def _cari(db, nama):
    return next(m for m in db if m.nama == nama)


@pytest.mark.parametrize("a,b", [
    ("nasi", "nasi putih"),
    ("semangka", "semangka, segar"),
    ("mangga", "mangga, segar"),
    ("apel", "apel malang, segar"),
    ("jeruk", "jeruk manis, segar"),
])
def test_nama_bersaudara_sepakat_soal_satu_porsi(db, a, b):
    """'nasi' 1 porsi 180 kkal sementara 'nasi putih' 1 porsi 270 kkal, padahal
    gizinya identik; yang berbeda cuma takaran porsinya."""
    x, y = _cari(db, a), _cari(db, b)
    assert x.kalori == y.kalori
    assert x.porsi_gram == y.porsi_gram


def test_bahan_seangka_tapi_tak_bersaudara_tidak_tertular(db):
    """Kecap dan teh manis kebetulan sama-sama 40 kkal/100g dengan makro yang
    sama; takaran gelas teh tidak boleh ikut dipakai untuk kecap."""
    kecap = _cari(db, "bango kecap manis light")
    teh = _cari(db, "teh manis")
    assert kecap.kalori == teh.kalori
    assert kecap.porsi_gram == PORSI_BAKU
    assert teh.porsi_gram != PORSI_BAKU


def test_tidak_ada_lagi_pasangan_yang_tak_sepakat(db):
    kunci = {}
    for m in db:
        kunci.setdefault((m.kalori, m.protein_g, m.lemak_g, m.karbo_g), []).append(m)
    bentrok = []
    for grup in kunci.values():
        for a in grup:
            for b in grup:
                ka, kb = set(a.nama.split()), set(b.nama.split())
                if (ka <= kb or kb <= ka) and a.porsi_gram != b.porsi_gram:
                    bentrok.append((a.nama, a.porsi_gram, b.nama, b.porsi_gram))
    assert bentrok == []
