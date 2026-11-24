"""Pengujian kotak hitam lewat HTTP API.

Hanya endpoint yang dipanggil; tidak ada fungsi internal yang disentuh.
Supabase dan LLM diganti pengganti dalam memori supaya hasilnya dapat diulang,
sisanya (rule engine, food matcher, template) memakai kode dan data asli.
"""

from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient

import app.api.main as M
from app.db.auth import AuthError
from app.llm.client import LLMError

HARI_INI = date.today()
LAHIR_25 = str(date(HARI_INI.year - 25, 1, 1))
LAHIR_16 = str(date(HARI_INI.year - 16, 1, 1))
LAHIR_65 = str(date(HARI_INI.year - 65, 1, 1))

PROFIL_SAH = {
    "nama": "Hans", "gender": "pria", "tanggal_lahir": LAHIR_25,
    "tinggi": 175, "berat": 70, "target_berat": 65,
    "aktivitas": "sedang", "goal": "cutting", "alergi": [],
}


class RepoPalsu:
    def __init__(self):
        self.pengguna = {"id": "u1", "auth_id": "a1", "email": "uji@contoh.test",
                         "alergi": []}
        self.makan: list[dict] = []
        self.olahraga: list[dict] = []
        self.percakapan: list[dict] = []
        self.masukan: list[tuple] = []
        self.urut = 0

    def ambil_pengguna_by_auth(self, auth_id):
        return self.pengguna

    def buat_pengguna_kosong(self, auth_id, email):
        return "u1"

    def ubah_pengguna(self, pid, data):
        self.pengguna.update(data)

    def catatan_hari(self, pid, tanggal=None):
        hari = str(tanggal or HARI_INI)
        return ([m for m in self.makan if m["tanggal"] == hari],
                [o for o in self.olahraga if o["tanggal"] == hari])

    def simpan_makan(self, pid, nama, porsi, kalori, tanggal=None):
        self.urut += 1
        self.makan.append({"id": f"m{self.urut}", "nama": nama, "porsi": porsi,
                           "kalori": kalori, "tanggal": str(tanggal or HARI_INI)})

    def simpan_olahraga(self, pid, nama, jam, kalori, tanggal=None):
        self.urut += 1
        self.olahraga.append({"id": f"o{self.urut}", "nama": nama,
                              "durasi_jam": jam, "kalori": kalori,
                              "tanggal": str(tanggal or HARI_INI)})

    def hapus_makan(self, pid, cid):
        n = len(self.makan)
        self.makan = [m for m in self.makan if m["id"] != cid]
        return n != len(self.makan)

    def hapus_olahraga(self, pid, cid):
        n = len(self.olahraga)
        self.olahraga = [o for o in self.olahraga if o["id"] != cid]
        return n != len(self.olahraga)

    def hapus_makan_terakhir(self, pid):
        return self.makan.pop() if self.makan else None

    def simpan_percakapan(self, pid, peran, teks):
        self.percakapan.append({"peran": peran, "teks": teks})

    def ambil_percakapan(self, pid, batas=50, tanggal=None):
        return list(self.percakapan) if (tanggal or HARI_INI) == HARI_INI else []

    def riwayat_percakapan(self, pid, batas_hari=14):
        return []

    def simpan_masukan(self, pid, halaman, teks):
        self.masukan.append((pid, halaman, teks))

    def ambil_riwayat(self, pid, batas_hari=14):
        return []

    def ambil_riwayat_tanggal(self, pid, tanggal):
        return None

    def simpan_riwayat(self, *a, **k):
        return None

    def tanggal_bercatatan(self, pid, sejak=None):
        return []

    def tanggal_riwayat(self, pid):
        return []

    def ambil_makanan_pengguna(self, pid):
        return []

    def tambah_makanan_pengguna(self, *a, **k):
        return None


@pytest.fixture(scope="module")
def klien():
    palsu = RepoPalsu()
    M.repo = palsu
    M.terkonfigurasi = lambda: True
    M._cek_db = lambda: None
    M._muat_makanan_pribadi = lambda s, pid: None
    M.app.dependency_overrides[M.pengguna_saat_ini] = lambda: palsu.pengguna

    import app.llm.responder as R
    R.generate = lambda *a, **k: (_ for _ in ()).throw(LLMError("mati"))

    with TestClient(M.app) as c:
        c.palsu = palsu
        yield c
    M.app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def bersih(klien):
    p = klien.palsu
    p.makan.clear()
    p.olahraga.clear()
    p.percakapan.clear()
    p.masukan.clear()
    p.pengguna.clear()
    p.pengguna.update({"id": "u1", "auth_id": "a1", "email": "uji@contoh.test",
                       "alergi": []})
    M._cache.clear()
    M._tanggal_sesi.clear()


def _pasang_profil(klien, **ubah):
    data = {**PROFIL_SAH, **ubah}
    return klien.post("/api/profil", json=data)


def _chat(klien, teks):
    r = klien.post("/api/chat", json={"teks": teks})
    assert r.status_code == 200, r.text
    return r.json()


# -------------------------------------------------- 1-5 Autentikasi

def test_01_pendaftaran_akun_baru(klien, monkeypatch):
    monkeypatch.setattr(M, "daftar", lambda e, s, c=None: ("a9", "token9"))
    r = klien.post("/api/auth/daftar",
                   json={"email": "baru@contoh.test", "sandi": "rahasia123"})
    assert r.status_code == 201
    assert r.json()["punya_profil"] is False


def test_02_pendaftaran_surel_terdaftar(klien, monkeypatch):
    def tolak(e, s, c=None):
        raise AuthError("Email sudah terdaftar.")
    monkeypatch.setattr(M, "daftar", tolak)
    r = klien.post("/api/auth/daftar",
                   json={"email": "uji@contoh.test", "sandi": "rahasia123"})
    assert r.status_code == 400
    assert "terdaftar" in r.json()["detail"].lower()


def test_03_masuk_sandi_benar(klien, monkeypatch):
    monkeypatch.setattr(M, "masuk", lambda e, s, c=None: ("a1", "token1"))
    r = klien.post("/api/auth/masuk",
                   json={"email": "uji@contoh.test", "sandi": "rahasia123"})
    assert r.status_code == 200
    assert r.json()["token"] == "token1"


def test_04_masuk_sandi_salah(klien, monkeypatch):
    def tolak(e, s, c=None):
        raise AuthError("Email atau kata sandi salah.")
    monkeypatch.setattr(M, "masuk", tolak)
    r = klien.post("/api/auth/masuk",
                   json={"email": "uji@contoh.test", "sandi": "salahsekali"})
    assert r.status_code == 401
    assert "salah" in r.json()["detail"].lower()


def test_05_pemulihan_kata_sandi(klien, monkeypatch):
    terkirim = []
    monkeypatch.setattr(M, "kirim_reset_sandi", lambda e: terkirim.append(e))
    r = klien.post("/api/auth/lupa-sandi", json={"email": "uji@contoh.test"})
    assert r.status_code == 200
    assert terkirim == ["uji@contoh.test"]


# -------------------------------------------------- 6-11 Profil

def test_06_profil_memenuhi_kriteria(klien):
    r = _pasang_profil(klien)
    assert r.status_code == 200
    h = r.json()
    assert h["layak"] is True
    ring = h["ringkasan"]
    for kunci in ("bmr", "tdee", "target_kalori", "protein_g", "lemak_g", "karbo_g"):
        assert ring[kunci] and ring[kunci] > 0, kunci


def test_07_profil_umur_di_bawah_18(klien):
    r = _pasang_profil(klien, tanggal_lahir=LAHIR_16)
    assert r.status_code == 200
    h = r.json()
    assert h["layak"] is False
    assert h["rujukan"]["kategori"] == "anak_remaja"


def test_08_profil_umur_60_ke_atas(klien):
    r = _pasang_profil(klien, tanggal_lahir=LAHIR_65)
    assert r.json()["layak"] is False
    assert r.json()["rujukan"]["kategori"] == "lansia"


def test_09_profil_bmi_di_bawah_185(klien):
    r = _pasang_profil(klien, tinggi=175, berat=50, target_berat=50)
    h = r.json()
    assert h["layak"] is False
    assert h["rujukan"]["kategori"] == "underweight"


def test_10_profil_bmi_30_ke_atas(klien):
    r = _pasang_profil(klien, tinggi=160, berat=85, target_berat=70)
    h = r.json()
    assert h["layak"] is False
    assert h["rujukan"]["kategori"] == "obesitas"


def test_11_pengubahan_berat_badan(klien):
    awal = _pasang_profil(klien).json()["ringkasan"]["target_kalori"]
    baru = _pasang_profil(klien, berat=68).json()["ringkasan"]["target_kalori"]
    assert baru != awal


# -------------------------------------------------- 12-17 Pencatatan

def test_12_lapor_makanan_nama_baku(klien):
    _pasang_profil(klien)
    h = _chat(klien, "saya makan nasi goreng")
    assert klien.palsu.makan, "tidak tercatat"
    assert any(c.isdigit() for c in h["balasan"])


def test_13_lapor_makanan_nama_tidak_baku(klien):
    _pasang_profil(klien)
    _chat(klien, "gua abis makan nasgor")
    assert klien.palsu.makan
    assert "goreng" in klien.palsu.makan[0]["nama"].lower()


def test_14_lapor_makanan_dengan_porsi(klien):
    _pasang_profil(klien)
    _chat(klien, "makan nasi goreng 1 porsi")
    satu = klien.palsu.makan[-1]["kalori"]
    klien.palsu.makan.clear()
    M._cache.clear()
    _pasang_profil(klien)
    _chat(klien, "makan nasi goreng 2 porsi")
    dua = klien.palsu.makan[-1]["kalori"]
    assert dua == pytest.approx(satu * 2, rel=0.01)


def test_15_lapor_makanan_di_luar_basis_data(klien):
    _pasang_profil(klien)
    h = _chat(klien, "makan mi lethek godhog kuah santan")
    assert not klien.palsu.makan
    assert not any(c.isdigit() for c in h["balasan"])


def test_16_lapor_olahraga_dengan_durasi(klien):
    _pasang_profil(klien)
    h = _chat(klien, "gua abis lari 30 menit")
    if not klien.palsu.olahraga:
        assert h.get("opsi"), "tidak mencatat dan tidak menawarkan pilihan"
        _chat(klien, h["opsi"][0] + " 30 menit")
    assert klien.palsu.olahraga, "olahraga tidak tercatat"
    c = klien.palsu.olahraga[0]
    assert c["kalori"] > 0 and c["durasi_jam"] == pytest.approx(0.5)


def test_17_pertanyaan_kalori_makanan(klien):
    _pasang_profil(klien)
    h = _chat(klien, "nasi goreng berapa kalori?")
    assert not klien.palsu.makan, "seharusnya tidak dicatat sebagai asupan"
    assert any(c.isdigit() for c in h["balasan"])


# -------------------------------------------------- 18-20 Guardrail target

def test_18_target_dalam_batas_aman(klien):
    r = _pasang_profil(klien, berat=70, target_berat=65)
    assert r.json()["layak"] is True
    assert r.json()["ringkasan"]["target_kalori"] > 0


def test_19_asupan_di_bawah_bmr(klien):
    _pasang_profil(klien)
    bmr = klien.get("/api/dashboard").json()["ringkasan"]["bmr"]
    h = _chat(klien, "lari santai 60 menit")
    net = klien.get("/api/dashboard").json()["ringkasan"]["net_kalori"]
    assert net < bmr
    assert f"{bmr:.0f}" in h["balasan"].replace(".", "")


def test_20_asupan_melebihi_batas_atas(klien):
    _pasang_profil(klien)
    ring = klien.get("/api/dashboard").json()["ringkasan"]
    batas = ring["tdee"] + 900
    h = {}
    for _ in range(12):
        h = _chat(klien, "makan nasi goreng 3 porsi")
        if klien.get("/api/dashboard").json()["ringkasan"]["net_kalori"] > batas:
            break
    net = klien.get("/api/dashboard").json()["ringkasan"]["net_kalori"]
    assert net > batas, f"net {net} belum melewati {batas}"
    assert "aman" in h["balasan"].lower() or "batas" in h["balasan"].lower()


# -------------------------------------------------- 21-22 Rekomendasi

def test_21_permintaan_rekomendasi_menu(klien):
    _pasang_profil(klien)
    h = _chat(klien, "enaknya makan apa buat diet")
    assert h["balasan"]


def test_22_rekomendasi_dengan_alergi(klien):
    _pasang_profil(klien, alergi=["telur"])
    h = _chat(klien, "enaknya makan apa buat diet")
    teks = h["balasan"].lower()
    for o in h.get("opsi") or []:
        teks += " " + o.lower()
    assert "telur" not in teks


# -------------------------------------------------- 23-26 Ringkasan & riwayat

def test_23_papan_ringkasan_harian(klien):
    _pasang_profil(klien)
    _chat(klien, "saya makan nasi goreng")
    _chat(klien, "lari santai 30 menit")
    d = klien.get("/api/dashboard").json()
    assert d["ringkasan"]["total_makan"] > 0
    assert d["ringkasan"]["total_olahraga"] > 0
    assert d["ringkasan"]["sisa_kalori"] is not None
    assert len(d["catatan_makan"]) == 1
    assert len(d["catatan_olahraga"]) == 1


def test_24_riwayat_per_tanggal(klien):
    _pasang_profil(klien)
    kemarin = (HARI_INI - timedelta(days=1)).isoformat()
    r = klien.get(f"/api/riwayat/{kemarin}")
    assert r.status_code in (200, 404)


def test_25_penghapusan_catatan_makanan(klien):
    _pasang_profil(klien)
    _chat(klien, "saya makan nasi goreng")
    cid = klien.palsu.makan[0]["id"]
    sebelum = klien.get("/api/dashboard").json()["ringkasan"]["total_makan"]
    r = klien.delete(f"/api/catatan/makan/{cid}")
    assert r.status_code in (200, 204)
    sesudah = klien.get("/api/dashboard").json()["ringkasan"]["total_makan"]
    assert sesudah < sebelum and not klien.palsu.makan


def test_26_penghapusan_catatan_olahraga(klien):
    _pasang_profil(klien)
    _chat(klien, "lari santai 30 menit")
    cid = klien.palsu.olahraga[0]["id"]
    sebelum = klien.get("/api/dashboard").json()["ringkasan"]["total_olahraga"]
    r = klien.delete(f"/api/catatan/olahraga/{cid}")
    assert r.status_code in (200, 204)
    sesudah = klien.get("/api/dashboard").json()["ringkasan"]["total_olahraga"]
    assert sesudah < sebelum and not klien.palsu.olahraga


# -------------------------------------------------- 27-28 Masukan & keluar

def test_27_pengiriman_masukan_pengguna(klien):
    r = klien.post("/api/masukan",
                   json={"halaman": "percakapan",
                         "teks": "Kalori nasi padang kelihatan terlalu rendah."})
    assert r.status_code == 201
    assert len(klien.palsu.masukan) == 1


def test_28_keluar_dari_akun(klien):
    M.app.dependency_overrides.clear()
    try:
        r = klien.get("/api/saya")
        assert r.status_code == 401
    finally:
        M.app.dependency_overrides[M.pengguna_saat_ini] = lambda: klien.palsu.pengguna



# -------------------------------------------------- 29-31 Keselarasan tujuan

def test_29_tujuan_bulking_target_berat_turun(klien):
    r = _pasang_profil(klien, goal="bulking", berat=70, target_berat=65)
    assert r.status_code == 400
    pesan = r.json()["detail"]
    assert "bulking" in pesan and "cutting" in pesan
    assert "65" in pesan and "70" in pesan


def test_30_tujuan_cutting_target_berat_naik(klien):
    r = _pasang_profil(klien, goal="cutting", berat=70, target_berat=75)
    assert r.status_code == 400
    assert "bulking" in r.json()["detail"]


def test_31_tujuan_selaras_tetap_diterima(klien):
    for goal, berat, target in (("bulking", 70, 75), ("cutting", 70, 65),
                                ("stay", 70, 70)):
        r = _pasang_profil(klien, goal=goal, berat=berat, target_berat=target)
        assert r.status_code == 200, f"{goal} ditolak padahal selaras: {r.text}"
        assert r.json()["ringkasan"]["goal"] == goal


# -------------------------------------------------- 32-33 Perubahan profil

def test_32_ubah_profil_jadi_tak_layak_mengunci(klien):
    assert _pasang_profil(klien).json()["layak"] is True
    r = _pasang_profil(klien, tinggi=175, berat=50, target_berat=48)
    assert r.status_code == 200
    h = r.json()
    assert h["layak"] is False
    assert h["rujukan"]["kategori"] == "underweight"
    assert klien.get("/api/saya").json()["layak"] is False


def test_33_ubah_profil_kembali_layak_membuka_kunci(klien):
    _pasang_profil(klien, tinggi=175, berat=50, target_berat=48)
    assert klien.get("/api/saya").json()["layak"] is False
    r = _pasang_profil(klien, tinggi=175, berat=70, target_berat=65)
    assert r.json()["layak"] is True
    assert klien.get("/api/saya").json()["layak"] is True
