"""API HTTP NutriGoal (FastAPI) — pembungkus orchestrator `Sesi` untuk web.

Rancangan:
  * Model berat (IndoBERT, embedder, Chroma, database makanan) dimuat SEKALI
    saat startup, lalu dipakai bersama semua pengguna.
  * Identitas diambil dari token Supabase Auth (header Authorization), BUKAN
    dari parameter URL — sehingga pengguna tak bisa mengakses data orang lain.
  * `Sesi` disimpan di cache memori per pengguna. Bila server restart, state
    harian dipulihkan dari Supabase (replay catatan hari ini).

Jalankan: uvicorn app.api.main:app --reload --port 8000
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import date, timedelta

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.core.models import Aktivitas, Gender, Goal, ProfilPengguna
from app.db import repo
from app.db.auth import (AuthError, auth_id_dari_token, daftar,
                         kirim_reset_sandi, masuk)
from app.db.supabase_client import SupabaseError, terkonfigurasi
from app.food_matcher.matcher import FoodMatcher
from app.orchestrator.session import Sesi
from app.rule_engine.exercise import OlahragaMatcher

_matcher: FoodMatcher | None = None
_matcher_olahraga: OlahragaMatcher | None = None
_cache: dict[str, Sesi] = {}
_tanggal_sesi: dict[str, date] = {}

BATAS_SUSUL_HARI = 60


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Muat model & database sekali di awal (butuh beberapa puluh detik)."""
    global _matcher, _matcher_olahraga
    _matcher = FoodMatcher()
    _matcher_olahraga = OlahragaMatcher()
    _panaskan_llm()
    yield
    _cache.clear()
    _tanggal_sesi.clear()


def _panaskan_llm() -> None:
    """Satu panggilan singkat agar bobot LLM sudah di memori saat pengguna tiba.
    Diabaikan bila LLM tak tersedia — sistem tetap jalan memakai template."""
    try:
        from app.llm.client import generate
        generate("Jawab satu kata.", "Halo", max_output_tokens=5)
    except Exception:
        pass


app = FastAPI(title="NutriGoal API", version="1.1", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1):\d+",
    allow_methods=["*"], allow_headers=["*"],
)


class AkunMasuk(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=254)
    sandi: str = Field(min_length=6, max_length=72)
    captcha_token: str | None = None


class ProfilMasuk(BaseModel):
    nama: str | None = None
    gender: str = Field(pattern="^(pria|wanita)$")
    umur: int = Field(ge=1, le=120)
    tinggi: float = Field(ge=50, le=250)
    berat: float = Field(ge=20, le=400)
    target_berat: float | None = Field(default=None, ge=20, le=400)
    aktivitas: str = Field(pattern="^(ringan|sedang|berat)$")
    goal: str | None = Field(default=None, pattern="^(cutting|bulking)$")
    alergi: list[str] = []


class EmailSaja(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=254)


class PesanMasuk(BaseModel):
    teks: str = Field(min_length=1, max_length=500)


def _cek_db() -> None:
    if not terkonfigurasi():
        raise HTTPException(503, "Supabase belum dikonfigurasi. Lihat supabase/README.md")


def pengguna_saat_ini(authorization: str = Header(default="")) -> dict:
    """Dependency: ubah header `Authorization: Bearer <token>` jadi baris pengguna."""
    _cek_db()
    if not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Belum masuk.")
    try:
        auth_id = auth_id_dari_token(authorization[7:].strip())
    except AuthError as e:
        raise HTTPException(401, str(e))
    row = repo.ambil_pengguna_by_auth(auth_id)
    if not row:
        raise HTTPException(404, "Akun tidak memiliki data pengguna.")
    return row


def _profil_dari_row(row: dict) -> ProfilPengguna:
    return ProfilPengguna(
        nama=row.get("nama"),
        gender=Gender(row["gender"]) if row.get("gender") else None,
        umur=row.get("umur"),
        tinggi=float(row["tinggi"]) if row.get("tinggi") else None,
        berat=float(row["berat"]) if row.get("berat") else None,
        target_berat=float(row["target_berat"]) if row.get("target_berat") else None,
        aktivitas=Aktivitas(row["aktivitas"]) if row.get("aktivitas") else None,
        goal=Goal(row["goal"]) if row.get("goal") else None,
        alergi=row.get("alergi") or [],
    )


def _tutup_hari_tertinggal(row: dict) -> None:
    """Simpan ringkasan hari-hari lampau yang punya catatan tapi belum pernah
    ditutup. Dipanggil saat pengguna kembali aktif di hari yang baru, sehingga
    pergantian hari terjadi sendiri tanpa menekan tombol apa pun."""
    pengguna_id = row["id"]
    hari_ini = date.today()
    sejak = hari_ini - timedelta(days=BATAS_SUSUL_HARI)
    target = float(row["target_kalori"]) if row.get("target_kalori") else None

    try:
        bercatatan = repo.tanggal_bercatatan(pengguna_id, sejak)
        sudah = repo.tanggal_riwayat(pengguna_id, sejak)
    except SupabaseError:
        return

    for teks in bercatatan:
        if teks >= str(hari_ini) or teks in sudah:
            continue
        hari = date.fromisoformat(teks)
        makan, olahraga = repo.catatan_hari(pengguna_id, hari)
        repo.simpan_riwayat(
            pengguna_id, hari,
            round(sum(float(m["kalori"]) for m in makan), 1),
            round(sum(float(o["kalori"]) for o in olahraga), 1),
            target)


def _sesi(row: dict) -> Sesi:
    """Ambil sesi dari cache; bila kosong, bangun ulang dari Supabase.
    Cache ikut dibuang begitu tanggal berganti, supaya hitungan harian
    mulai dari nol tanpa perlu restart server."""
    pengguna_id = row["id"]
    hari_ini = date.today()

    if _tanggal_sesi.get(pengguna_id) != hari_ini:
        _cache.pop(pengguna_id, None)
        _tanggal_sesi[pengguna_id] = hari_ini
        _tutup_hari_tertinggal(row)

    if pengguna_id in _cache:
        return _cache[pengguna_id]

    s = Sesi(_matcher, matcher_olahraga=_matcher_olahraga)
    s.set_profil(_profil_dari_row(row))

    makan, olahraga = repo.catatan_hari(pengguna_id)
    for m in makan:
        kal = float(m["kalori"])
        s.total_kalori_hari_ini += kal
        s._catatan_hari.append((m["nama"], kal))
    for o in olahraga:
        kal = float(o["kalori"])
        s.total_olahraga_hari_ini += kal
        s._olahraga_hari.append((o["nama"], float(o["durasi_jam"]), kal))

    _cache[pengguna_id] = s
    return s


def _punya_profil(row: dict) -> bool:
    return bool(row.get("gender") and row.get("umur") and row.get("berat"))


def _ringkasan(s: Sesi) -> dict:
    t = s.target
    return {
        "total_makan": round(s.total_kalori_hari_ini, 1),
        "total_olahraga": round(s.total_olahraga_hari_ini, 1),
        "net_kalori": round(s.net_kalori_hari_ini, 1),
        "target_kalori": round(t.target_kalori, 1) if t else None,
        "sisa_kalori": round(t.target_kalori - s.net_kalori_hari_ini, 1) if t else None,
        "bmr": round(t.bmr, 1) if t else None,
        "tdee": round(t.tdee, 1) if t else None,
        "protein_g": round(t.protein_g, 1) if t else None,
        "lemak_g": round(t.lemak_g, 1) if t else None,
        "karbo_g": round(t.karbo_g, 1) if t else None,
        "goal": t.goal.value if t else None,
    }


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "db": terkonfigurasi(), "model": _matcher is not None}


@app.post("/api/auth/daftar", status_code=201)
def auth_daftar(a: AkunMasuk) -> dict:
    """Buat akun. Profil gizi diisi menyusul lewat /api/profil."""
    _cek_db()
    try:
        auth_id, token = daftar(a.email, a.sandi, a.captcha_token)
    except AuthError as e:
        raise HTTPException(400, str(e))

    if not repo.ambil_pengguna_by_auth(auth_id):
        repo.buat_pengguna_kosong(auth_id, a.email)

    if not token:
        return {"token": None, "punya_profil": False,
                "pesan": "Akun dibuat. Cek email untuk konfirmasi, lalu masuk."}
    return {"token": token, "punya_profil": False, "pesan": "Akun berhasil dibuat."}


@app.post("/api/auth/masuk")
def auth_masuk(a: AkunMasuk) -> dict:
    _cek_db()
    try:
        auth_id, token = masuk(a.email, a.sandi, a.captcha_token)
    except AuthError as e:
        raise HTTPException(401, str(e))

    row = repo.ambil_pengguna_by_auth(auth_id)
    if not row:
        repo.buat_pengguna_kosong(auth_id, a.email)
        row = repo.ambil_pengguna_by_auth(auth_id)
    return {"token": token, "punya_profil": _punya_profil(row)}


@app.post("/api/auth/lupa-sandi")
def auth_lupa_sandi(a: EmailSaja) -> dict:
    """Kirim tautan pemulihan sandi. Balasannya selalu sama, baik email
    terdaftar maupun tidak, agar tak bocor akun mana yang ada."""
    _cek_db()
    kirim_reset_sandi(a.email)
    return {"pesan": "Kalau email itu terdaftar, tautan pemulihan sudah dikirim."}


@app.get("/api/saya")
def saya(row: dict = Depends(pengguna_saat_ini)) -> dict:
    """Status akun yang sedang masuk — dipakai frontend saat halaman dibuka."""
    ada = _punya_profil(row)
    return {"email": row.get("email"), "nama": row.get("nama"),
            "punya_profil": ada,
            "ringkasan": _ringkasan(_sesi(row)) if ada else None,
            "layak": row.get("layak", True)}


@app.get("/api/profil")
def ambil_profil(row: dict = Depends(pengguna_saat_ini)) -> dict:
    """Data diri lengkap — dipakai frontend untuk mengisi form pengaturan."""
    if not _punya_profil(row):
        raise HTTPException(404, "Profil belum diisi.")
    return {
        "nama": row.get("nama"), "gender": row.get("gender"),
        "umur": row.get("umur"),
        "tinggi": float(row["tinggi"]) if row.get("tinggi") else None,
        "berat": float(row["berat"]) if row.get("berat") else None,
        "target_berat": float(row["target_berat"]) if row.get("target_berat") else None,
        "aktivitas": row.get("aktivitas"), "goal": row.get("goal"),
        "alergi": row.get("alergi") or [], "email": row.get("email"),
    }


@app.post("/api/profil")
def simpan_profil(p: ProfilMasuk, row: dict = Depends(pengguna_saat_ini)) -> dict:
    """Onboarding dan pengaturan: simpan data diri, jalankan gerbang kelayakan
    + hitung ulang target. Sambutan hanya dibuat saat profil pertama kali diisi."""
    perbarui = _punya_profil(row)
    s = _sesi(row) if perbarui else Sesi(_matcher, matcher_olahraga=_matcher_olahraga)
    s.set_profil(ProfilPengguna(
        nama=p.nama, gender=Gender(p.gender), umur=p.umur,
        tinggi=p.tinggi, berat=p.berat, target_berat=p.target_berat,
        aktivitas=Aktivitas(p.aktivitas),
        goal=Goal(p.goal) if p.goal else None, alergi=p.alergi,
    ))

    t = s.target
    data = {
        "nama": p.nama, "gender": p.gender, "umur": p.umur,
        "tinggi": p.tinggi, "berat": p.berat, "target_berat": p.target_berat,
        "aktivitas": p.aktivitas, "goal": (t.goal.value if t else p.goal),
        "alergi": p.alergi,
        "layak": not s.perlu_dokter,
        "kategori_rujukan": s.rujuk.kategori if (s.rujuk and not s.rujuk.layak) else None,
        "bmi": round(s.rujuk.bmi, 1) if (s.rujuk and s.rujuk.bmi) else None,
    }
    if t:
        data |= {"bmr": round(t.bmr, 1), "tdee": round(t.tdee, 1),
                 "target_kalori": round(t.target_kalori, 1),
                 "protein_g": round(t.protein_g, 1),
                 "lemak_g": round(t.lemak_g, 1), "karbo_g": round(t.karbo_g, 1)}

    try:
        repo.ubah_pengguna(row["id"], data)
    except SupabaseError as e:
        raise HTTPException(503, str(e))

    _cache[row["id"]] = s
    _tanggal_sesi[row["id"]] = date.today()
    sambutan = [] if perbarui else s.sambutan_cepat()
    for teks in sambutan:
        repo.simpan_percakapan(row["id"], "asisten", teks)

    return {"layak": not s.perlu_dokter, "sambutan": sambutan,
            "ringkasan": _ringkasan(s)}


@app.get("/api/saran")
def saran(row: dict = Depends(pengguna_saat_ini)) -> dict:
    """Rekomendasi menu — dipanggil frontend SETELAH sambutan tampil."""
    s = _sesi(row)
    if s.perlu_dokter or not s.target:
        return {"saran": None}
    teks = s.saran_makanan()
    repo.simpan_percakapan(row["id"], "asisten", teks)
    return {"saran": teks}


@app.post("/api/chat")
def chat(m: PesanMasuk, row: dict = Depends(pengguna_saat_ini)) -> dict:
    """Satu giliran percakapan; catatan baru ikut disimpan ke Supabase."""
    pengguna_id = row["id"]
    s = _sesi(row)

    n_makan, n_olahraga = len(s._catatan_hari), len(s._olahraga_hari)
    balasan = s.pesan(m.teks)

    for nama, kalori in s._catatan_hari[n_makan:]:
        repo.simpan_makan(pengguna_id, nama, 1.0, kalori)
    for nama, jam, kalori in s._olahraga_hari[n_olahraga:]:
        repo.simpan_olahraga(pengguna_id, nama, jam, kalori)
    if len(s._catatan_hari) < n_makan:
        repo.hapus_makan_terakhir(pengguna_id)

    repo.simpan_percakapan(pengguna_id, "pengguna", m.teks)
    repo.simpan_percakapan(pengguna_id, "asisten", balasan)
    repo.simpan_riwayat(pengguna_id, date.today(), s.total_kalori_hari_ini,
                        s.total_olahraga_hari_ini,
                        s.target.target_kalori if s.target else None)

    return {"balasan": balasan, "ringkasan": _ringkasan(s)}


@app.get("/api/dashboard")
def dashboard(row: dict = Depends(pengguna_saat_ini)) -> dict:
    """Ringkasan hari ini + rincian catatan, untuk panel di samping chat."""
    s = _sesi(row)
    makan, olahraga = repo.catatan_hari(row["id"])
    return {
        "ringkasan": _ringkasan(s),
        "catatan_makan": makan,
        "catatan_olahraga": olahraga,
        "profil": {"nama": s.profil.nama, "berat": s.profil.berat,
                   "target_berat": s.profil.target_berat},
    }


@app.get("/api/percakapan")
def percakapan(batas: int = 50, tanggal: str | None = None,
               row: dict = Depends(pengguna_saat_ini)) -> dict:
    """Percakapan satu hari. Tanpa `tanggal`, yang diambil hari ini — ruang
    chat ikut bersih saat hari berganti."""
    _sesi(row)
    if tanggal:
        try:
            hari = date.fromisoformat(tanggal)
        except ValueError:
            raise HTTPException(400, "Format tanggal harus YYYY-MM-DD.")
    else:
        hari = date.today()
    return {"tanggal": hari.isoformat(),
            "pesan": repo.ambil_percakapan(row["id"], batas, hari)}


@app.get("/api/percakapan-riwayat")
def percakapan_riwayat(batas_hari: int = 14,
                       row: dict = Depends(pengguna_saat_ini)) -> dict:
    """Daftar hari yang punya percakapan, untuk panel riwayat di sidebar."""
    return {"hari": repo.riwayat_percakapan(row["id"], batas_hari)}


@app.get("/api/riwayat")
def riwayat(batas: int = 30, row: dict = Depends(pengguna_saat_ini)) -> dict:
    return {"riwayat": repo.ambil_riwayat(row["id"], batas)}


@app.get("/api/riwayat/{tanggal}")
def riwayat_satu_hari(tanggal: str, row: dict = Depends(pengguna_saat_ini)) -> dict:
    """Rincian satu hari untuk tampilan kalender."""
    try:
        hari = date.fromisoformat(tanggal)
    except ValueError:
        raise HTTPException(400, "Format tanggal harus YYYY-MM-DD.")

    makan, olahraga = repo.catatan_hari(row["id"], hari)
    tersimpan = repo.ambil_riwayat_tanggal(row["id"], hari)
    total_makan = round(sum(float(m["kalori"]) for m in makan), 1)
    total_olahraga = round(sum(float(o["kalori"]) for o in olahraga), 1)
    target = tersimpan.get("target_kalori") if tersimpan else row.get("target_kalori")

    return {
        "tanggal": tanggal,
        "catatan_makan": makan,
        "catatan_olahraga": olahraga,
        "total_makan": total_makan,
        "total_olahraga": total_olahraga,
        "net_kalori": round(total_makan - total_olahraga, 1),
        "target_kalori": float(target) if target else None,
        "ditutup": tersimpan is not None,
    }


@app.post("/api/tutup-hari")
def tutup_hari(row: dict = Depends(pengguna_saat_ini)) -> dict:
    """Tutup hari: simpan ringkasan, reset hitungan harian."""
    s = _sesi(row)
    repo.simpan_riwayat(row["id"], date.today(), s.total_kalori_hari_ini,
                        s.total_olahraga_hari_ini,
                        s.target.target_kalori if s.target else None)
    pesan = s.tutup_hari()
    repo.simpan_percakapan(row["id"], "asisten", pesan)
    return {"pesan": pesan, "ringkasan": _ringkasan(s)}
