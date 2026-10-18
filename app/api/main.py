"""API HTTP NutriGoal (FastAPI) — pembungkus orchestrator `Sesi` untuk web.

Rancangan:
  * Model berat (IndoBERT, embedder, Chroma, database makanan) dimuat SEKALI
    saat startup, lalu dipakai bersama semua pengguna.
  * `Sesi` disimpan di cache memori per pengguna. Bila server restart, state
    harian dipulihkan dari Supabase (replay catatan hari ini).
  * Seluruh akses basis data lewat lapisan `app.db.repo`, memakai service key
    di sisi server — kunci tidak pernah sampai ke browser.

Jalankan: uvicorn app.api.main:app --reload --port 8000
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import date

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.core.models import Aktivitas, Gender, Goal, ProfilPengguna
from app.db import repo
from app.db.supabase_client import SupabaseError, terkonfigurasi
from app.food_matcher.matcher import FoodMatcher
from app.orchestrator.session import Sesi
from app.rule_engine.exercise import OlahragaMatcher

_matcher: FoodMatcher | None = None
_matcher_olahraga: OlahragaMatcher | None = None
_cache: dict[str, Sesi] = {}            # pengguna_id -> Sesi


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Muat model & database sekali di awal (butuh beberapa puluh detik)."""
    global _matcher, _matcher_olahraga
    _matcher = FoodMatcher()
    _matcher_olahraga = OlahragaMatcher()
    yield
    _cache.clear()


app = FastAPI(title="NutriGoal API", version="1.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"], allow_headers=["*"],
)


# ----------------------------------------------------------- skema masuk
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


class PesanMasuk(BaseModel):
    pengguna_id: str
    teks: str = Field(min_length=1, max_length=500)


# --------------------------------------------------------------- bantu
def _cek_db() -> None:
    if not terkonfigurasi():
        raise HTTPException(503, "Supabase belum dikonfigurasi. Lihat supabase/README.md")


def _profil_dari(p: ProfilMasuk) -> ProfilPengguna:
    return ProfilPengguna(
        nama=p.nama, gender=Gender(p.gender), umur=p.umur,
        tinggi=p.tinggi, berat=p.berat, target_berat=p.target_berat,
        aktivitas=Aktivitas(p.aktivitas),
        goal=Goal(p.goal) if p.goal else None, alergi=p.alergi,
    )


def _sesi(pengguna_id: str) -> Sesi:
    """Ambil sesi dari cache; bila kosong, bangun ulang dari Supabase."""
    if pengguna_id in _cache:
        return _cache[pengguna_id]

    row = repo.ambil_pengguna(pengguna_id)
    if not row:
        raise HTTPException(404, "Pengguna tidak ditemukan")

    s = Sesi(_matcher, matcher_olahraga=_matcher_olahraga)
    s.set_profil(ProfilPengguna(
        nama=row.get("nama"),
        gender=Gender(row["gender"]) if row.get("gender") else None,
        umur=row.get("umur"),
        tinggi=float(row["tinggi"]) if row.get("tinggi") else None,
        berat=float(row["berat"]) if row.get("berat") else None,
        target_berat=float(row["target_berat"]) if row.get("target_berat") else None,
        aktivitas=Aktivitas(row["aktivitas"]) if row.get("aktivitas") else None,
        goal=Goal(row["goal"]) if row.get("goal") else None,
        alergi=row.get("alergi") or [],
    ))

    # Pulihkan state hari ini supaya angka tetap benar setelah restart.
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


# ------------------------------------------------------------ endpoint
@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "db": terkonfigurasi(),
            "model": _matcher is not None}


@app.post("/api/pengguna", status_code=201)
def buat_pengguna(p: ProfilMasuk) -> dict:
    """Onboarding: simpan profil, jalankan gerbang kelayakan + hitung target."""
    _cek_db()
    s = Sesi(_matcher, matcher_olahraga=_matcher_olahraga)
    s.set_profil(_profil_dari(p))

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
        pengguna_id = repo.buat_pengguna(data)
    except SupabaseError as e:
        raise HTTPException(503, str(e))

    _cache[pengguna_id] = s
    sambutan = s.sambutan()                       # memanggil LLM (bisa lambat)
    for teks in sambutan:
        repo.simpan_percakapan(pengguna_id, "asisten", teks)

    return {"pengguna_id": pengguna_id, "layak": not s.perlu_dokter,
            "sambutan": sambutan, "ringkasan": _ringkasan(s)}


@app.post("/api/chat")
def chat(m: PesanMasuk) -> dict:
    """Satu giliran percakapan; catatan baru ikut disimpan ke Supabase."""
    _cek_db()
    s = _sesi(m.pengguna_id)

    n_makan, n_olahraga = len(s._catatan_hari), len(s._olahraga_hari)
    balasan = s.pesan(m.teks)

    # Simpan hanya catatan BARU (selisih sebelum-sesudah).
    for nama, kalori in s._catatan_hari[n_makan:]:
        repo.simpan_makan(m.pengguna_id, nama, 1.0, kalori)
    for nama, jam, kalori in s._olahraga_hari[n_olahraga:]:
        repo.simpan_olahraga(m.pengguna_id, nama, jam, kalori)
    if len(s._catatan_hari) < n_makan:            # pengguna mengetik 'batal'
        repo.hapus_makan_terakhir(m.pengguna_id)

    repo.simpan_percakapan(m.pengguna_id, "pengguna", m.teks)
    repo.simpan_percakapan(m.pengguna_id, "asisten", balasan)
    repo.simpan_riwayat(m.pengguna_id, date.today(), s.total_kalori_hari_ini,
                        s.total_olahraga_hari_ini,
                        s.target.target_kalori if s.target else None)

    return {"balasan": balasan, "ringkasan": _ringkasan(s)}


@app.get("/api/dashboard/{pengguna_id}")
def dashboard(pengguna_id: str) -> dict:
    """Ringkasan hari ini + rincian catatan, untuk panel di samping chat."""
    _cek_db()
    s = _sesi(pengguna_id)
    makan, olahraga = repo.catatan_hari(pengguna_id)
    return {
        "ringkasan": _ringkasan(s),
        "catatan_makan": makan,
        "catatan_olahraga": olahraga,
        "profil": {"nama": s.profil.nama, "berat": s.profil.berat,
                   "target_berat": s.profil.target_berat},
    }


@app.get("/api/percakapan/{pengguna_id}")
def percakapan(pengguna_id: str, batas: int = 50) -> dict:
    _cek_db()
    return {"pesan": repo.ambil_percakapan(pengguna_id, batas)}


@app.get("/api/riwayat/{pengguna_id}")
def riwayat(pengguna_id: str, batas: int = 30) -> dict:
    _cek_db()
    return {"riwayat": repo.ambil_riwayat(pengguna_id, batas)}


@app.post("/api/tutup-hari/{pengguna_id}")
def tutup_hari(pengguna_id: str) -> dict:
    """Tutup hari: simpan ringkasan, reset hitungan harian."""
    _cek_db()
    s = _sesi(pengguna_id)
    repo.simpan_riwayat(pengguna_id, date.today(), s.total_kalori_hari_ini,
                        s.total_olahraga_hari_ini,
                        s.target.target_kalori if s.target else None)
    pesan = s.tutup_hari()
    repo.simpan_percakapan(pengguna_id, "asisten", pesan)
    return {"pesan": pesan, "ringkasan": _ringkasan(s)}
