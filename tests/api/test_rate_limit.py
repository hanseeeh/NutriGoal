"""Unit test pembatas laju: batas per grup, pemulihan setelah jendela lewat,
dan pemisahan hitungan antar pengguna."""

import pytest

from app.api.rate_limit import BATAS, _grup, _identitas, _lewat_batas, bersihkan


class PermintaanPalsu:
    def __init__(self, token=None, ip="1.2.3.4"):
        self.headers = {"authorization": token} if token else {}
        self.client = type("K", (), {"host": ip})()


@pytest.fixture(autouse=True)
def _bersih():
    bersihkan()
    yield
    bersihkan()


@pytest.mark.parametrize("jalur,grup", [
    ("/api/auth/masuk", "auth"),
    ("/api/auth/daftar", "auth"),
    ("/api/chat", "chat"),
    ("/api/dashboard", "umum"),
    ("/api/riwayat/2026-10-27", "umum"),
])
def test_pemetaan_grup(jalur, grup):
    assert _grup(jalur) == grup


def test_chat_lebih_ketat_dari_umum():
    # tiap panggilan chat membangunkan LLM, jadi batasnya harus lebih rendah
    assert BATAS["chat"][0] < BATAS["umum"][0]


def test_menolak_setelah_batas_tercapai():
    maks, jendela = 3, 60
    kunci = ("a", "chat")
    for _ in range(maks):
        assert _lewat_batas(kunci, maks, jendela) == 0
    tunggu = _lewat_batas(kunci, maks, jendela)
    assert tunggu > 0


def test_pulih_setelah_jendela_lewat(monkeypatch):
    import app.api.rate_limit as rl

    jam = {"t": 1000.0}
    monkeypatch.setattr(rl.time, "monotonic", lambda: jam["t"])

    kunci = ("a", "chat")
    assert rl._lewat_batas(kunci, 2, 60) == 0
    assert rl._lewat_batas(kunci, 2, 60) == 0
    assert rl._lewat_batas(kunci, 2, 60) > 0

    jam["t"] += 61
    assert rl._lewat_batas(kunci, 2, 60) == 0


def test_lama_tunggu_masuk_akal(monkeypatch):
    import app.api.rate_limit as rl

    jam = {"t": 500.0}
    monkeypatch.setattr(rl.time, "monotonic", lambda: jam["t"])
    kunci = ("a", "chat")
    rl._lewat_batas(kunci, 1, 60)
    jam["t"] += 10
    # sudah lewat 10 detik dari jendela 60 detik -> sisa sekitar 50
    assert 45 <= rl._lewat_batas(kunci, 1, 60) <= 55


def test_pengguna_berbeda_tidak_saling_menghabiskan_jatah():
    maks, jendela = 2, 60
    for _ in range(maks):
        _lewat_batas(("a", "chat"), maks, jendela)
    assert _lewat_batas(("a", "chat"), maks, jendela) > 0
    assert _lewat_batas(("b", "chat"), maks, jendela) == 0


def test_grup_berbeda_punya_jatah_sendiri():
    maks, jendela = 2, 60
    for _ in range(maks):
        _lewat_batas(("a", "chat"), maks, jendela)
    assert _lewat_batas(("a", "chat"), maks, jendela) > 0
    assert _lewat_batas(("a", "umum"), maks, jendela) == 0


def test_identitas_pakai_token_bila_ada():
    # peserta uji sering berbagi satu wifi; membatasi per IP akan menghukum
    # mereka sebagai satu orang
    satu = _identitas(PermintaanPalsu(token="Bearer aaa", ip="10.0.0.1"))
    dua = _identitas(PermintaanPalsu(token="Bearer bbb", ip="10.0.0.1"))
    assert satu != dua
    assert satu.startswith("t:")


def test_identitas_jatuh_ke_ip_tanpa_token():
    h = _identitas(PermintaanPalsu(ip="10.0.0.9"))
    assert h == "ip:10.0.0.9"


def test_token_sama_dihitung_sebagai_satu_pengguna():
    satu = _identitas(PermintaanPalsu(token="Bearer aaa", ip="10.0.0.1"))
    dua = _identitas(PermintaanPalsu(token="Bearer aaa", ip="10.0.0.2"))
    assert satu == dua


def test_identitas_tidak_membocorkan_token():
    h = _identitas(PermintaanPalsu(token="Bearer rahasia-sekali"))
    assert "rahasia" not in h


def test_banyak_peserta_satu_wifi_tetap_bisa_mendaftar():
    # skenario nyata: 20 peserta di satu ruangan, satu alamat IP, belum punya
    # token. Jatah grup auth harus muat untuk mereka semua.
    maks, jendela = BATAS["auth"]
    assert maks >= 40, "jatah auth per IP terlalu sempit untuk sesi beramai-ramai"
    kunci = ("ip:10.0.0.1", "auth")
    for _ in range(40):
        assert _lewat_batas(kunci, maks, jendela) == 0


def test_tebak_sandi_satu_akun_diblokir():
    from app.api.rate_limit import periksa_sandi
    from fastapi import HTTPException

    maks, _ = BATAS["sandi"]
    for _ in range(maks):
        periksa_sandi("korban@contoh.com")
    with pytest.raises(HTTPException) as e:
        periksa_sandi("korban@contoh.com")
    assert e.value.status_code == 429


def test_blokir_sandi_tidak_menular_ke_akun_lain():
    from app.api.rate_limit import periksa_sandi

    maks, _ = BATAS["sandi"]
    for _ in range(maks + 1):
        try:
            periksa_sandi("korban@contoh.com")
        except Exception:
            pass
    # peserta lain di wifi yang sama tak boleh ikut terkunci
    periksa_sandi("peserta-lain@contoh.com")


def test_email_disamakan_huruf_besar_kecil():
    from app.api.rate_limit import periksa_sandi
    from fastapi import HTTPException

    maks, _ = BATAS["sandi"]
    for _ in range(maks):
        periksa_sandi("Orang@Contoh.com")
    with pytest.raises(HTTPException):
        periksa_sandi("  orang@contoh.COM  ")


def test_tanpa_mode_publik_header_proxy_diabaikan(monkeypatch):
    import app.api.rate_limit as rl
    monkeypatch.setattr(rl, "MODE_PUBLIK", False)
    r = PermintaanPalsu(ip="10.0.0.1")
    r.headers = {"x-forwarded-for": "203.0.113.9"}
    # tanpa proxy di depan, header ini bisa dipalsukan siapa saja
    assert rl._alamat(r) == "10.0.0.1"


def test_mode_publik_memisahkan_peserta_di_balik_tunnel(monkeypatch):
    import app.api.rate_limit as rl
    monkeypatch.setattr(rl, "MODE_PUBLIK", True)

    def lewat_tunnel(ip_asli):
        r = PermintaanPalsu(ip="127.0.0.1")
        r.headers = {"x-forwarded-for": f"{ip_asli}, 127.0.0.1"}
        return rl._alamat(r)

    # tanpa ini, semua peserta terhitung sebagai satu alamat yang sama
    assert lewat_tunnel("203.0.113.9") != lewat_tunnel("203.0.113.10")
    assert lewat_tunnel("203.0.113.9") == "203.0.113.9"
