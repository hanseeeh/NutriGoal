from __future__ import annotations
import logging
from contextlib import asynccontextmanager
from datetime import date, timedelta
from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, model_validator
from app.api.rate_limit import PembatasLaju, periksa_sandi
from app.core.models import (Aktivitas, Gender, Goal, Makanan, ProfilPengguna)
from app.db import repo
from app.llm import templates
from app.db.auth import (AuthError, auth_id_dari_token, daftar, kirim_reset_sandi, masuk)
from app.db.supabase_client import SupabaseError, terkonfigurasi
from app.food_matcher.matcher import FoodMatcher
from app.orchestrator.session import Sesi
from app.rule_engine.eligibility import (UMUR_DEWASA_MIN, UMUR_LANSIA,
                                         hitung_umur, periksa_kelayakan)
from app.rule_engine.exercise import OlahragaMatcher

_matcher: FoodMatcher | None = None
_matcher_olahraga: OlahragaMatcher | None = None
_cache: dict[str, Sesi] = {}
_tanggal_sesi: dict[str, date] = {}

BATAS_SUSUL_HARI = 60

@asynccontextmanager
async def lifespan(app: FastAPI):
    global _matcher, _matcher_olahraga
    _matcher = FoodMatcher()
    _matcher_olahraga = OlahragaMatcher()
    _panaskan_llm()
    yield
    _cache.clear()
    _tanggal_sesi.clear()

def _muat_makanan_pribadi(s: Sesi, pengguna_id: str) -> None:
    if not terkonfigurasi():
        return
    try:
        baris = repo.ambil_makanan_pengguna(pengguna_id)
    except Exception:
        log.exception("gagal memuat makanan tambahan pengguna")
        return
    for b in baris:
        s.tambah_makanan_pribadi(str(b["nama"]), float(b["kalori"]),float(b.get("porsi_gram") or 100))

def _panaskan_llm() -> None:
    try:
        from app.llm.client import generate
        generate("Jawab satu kata.", "Halo", max_output_tokens=5)
    except Exception:
        pass

log = logging.getLogger("nutrigoal")
app = FastAPI(title="NutriGoal API", version="1.1", lifespan=lifespan)

# Jaring pengaman galat
@app.exception_handler(Exception)
async def _galat_tak_terduga(request: Request, exc: Exception) -> JSONResponse:
    log.exception("galat tak tertangani: %s %s", request.method, request.url.path)
    return JSONResponse(
        {"detail": "Terjadi kesalahan di server. Coba lagi sebentar lagi."},
        status_code=500,
    )
app.add_middleware(PembatasLaju)
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1):\d+",
    allow_methods=["*"], allow_headers=["*"],
)

# Login Section
class AkunMasuk(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=254)
    sandi: str = Field(min_length=6, max_length=72)
    captcha_token: str | None = None

def _umur_sah(lahir: date) -> int:
    umur = hitung_umur(lahir)
    if lahir > date.today():
        raise ValueError("Tanggal lahir tidak boleh di masa depan.")
    if not 1 <= umur <= 120:
        raise ValueError("Tanggal lahir tidak wajar.")
    return umur

# Register Profile
class ProfilMasuk(BaseModel):
    nama: str = Field(min_length=1, max_length=40)
    gender: str = Field(pattern="^(pria|wanita)$")
    tanggal_lahir: date | None = None
    umur: int | None = Field(default=None, ge=1, le=120)
    tinggi: float = Field(ge=50, le=250)
    berat: float = Field(ge=20, le=400)
    target_berat: float | None = Field(default=None, ge=20, le=400)
    aktivitas: str = Field(pattern="^(sangat_ringan|ringan|sedang|berat)$")
    goal: str | None = Field(default=None, pattern="^(cutting|stay|bulking)$")
    alergi: list[str] = []

    @model_validator(mode="after")
    def _turunkan_umur(self):
        self.nama = self.nama.strip()
        if not self.nama:
            raise ValueError("Nama panggilan wajib diisi.")
        if self.tanggal_lahir:
            self.umur = _umur_sah(self.tanggal_lahir)
        elif self.umur is None:
            raise ValueError("Tanggal lahir wajib diisi.")
        return self

class KelayakanMasuk(BaseModel):
    tanggal_lahir: date | None = None
    umur: int | None = Field(default=None, ge=1, le=120)
    tinggi: float | None = Field(default=None, ge=50, le=250)
    berat: float | None = Field(default=None, ge=20, le=400)

    @model_validator(mode="after")
    def _turunkan_umur(self):
        if self.tanggal_lahir:
            self.umur = _umur_sah(self.tanggal_lahir)
        elif self.umur is None:
            raise ValueError("Tanggal lahir wajib diisi.")
        return self

class EmailSaja(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=254)

# Welcome Text
class PesanMasuk(BaseModel):
    teks: str = Field(min_length=1, max_length=500)

class MasukanMasuk(BaseModel):
    teks: str = Field(min_length=3, max_length=2000)
    halaman: str | None = Field(default=None, max_length=40)

# Pembantu internal
def _cek_db() -> None:
    if not terkonfigurasi():
        raise HTTPException(503, "Supabase belum dikonfigurasi. Lihat bagian Supabase di README.md")

def pengguna_saat_ini(authorization: str = Header(default="")) -> dict:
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

def _umur_row(row: dict) -> int | None:
    lahir = row.get("tanggal_lahir")
    if not lahir:
        return row.get("umur")
    if isinstance(lahir, str):
        try:
            lahir = date.fromisoformat(lahir)
        except ValueError:
            return row.get("umur")
    return hitung_umur(lahir)

def _profil_dari_row(row: dict) -> ProfilPengguna:
    return ProfilPengguna(
        nama=row.get("nama"),
        gender=Gender(row["gender"]) if row.get("gender") else None,
        umur=_umur_row(row),
        tinggi=float(row["tinggi"]) if row.get("tinggi") else None,
        berat=float(row["berat"]) if row.get("berat") else None,
        target_berat=float(row["target_berat"]) if row.get("target_berat") else None,
        aktivitas=Aktivitas(row["aktivitas"]) if row.get("aktivitas") else None,
        goal=Goal(row["goal"]) if row.get("goal") else None,
        alergi=row.get("alergi") or [],
    )

def _tutup_hari_tertinggal(row: dict) -> None:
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
    _muat_makanan_pribadi(s, pengguna_id)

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
        "sisa_kalori": round(t.target_kalori - s.total_kalori_hari_ini, 1) if t else None,
        "bmr": round(t.bmr, 1) if t else None,
        "tdee": round(t.tdee, 1) if t else None,
        "protein_g": round(t.protein_g, 1) if t else None,
        "lemak_g": round(t.lemak_g, 1) if t else None,
        "karbo_g": round(t.karbo_g, 1) if t else None,
        "goal": t.goal.value if t else None,
    }

# Endpoint: kesehatan & autentikasi
@app.get("/api/health")
def health() -> dict:
    from app.llm.client import status as status_llm
    return {"status": "ok", "db": terkonfigurasi(),
            "matcher": _matcher is not None, "llm": status_llm(),
            "model": _matcher is not None}

@app.post("/api/auth/daftar", status_code=201)
def auth_daftar(a: AkunMasuk) -> dict:
    _cek_db()
    try:
        auth_id, token = daftar(a.email, a.sandi, a.captcha_token)
    except AuthError as e:
        raise HTTPException(400, str(e))

    if not repo.ambil_pengguna_by_auth(auth_id):
        repo.buat_pengguna_kosong(auth_id, a.email)

    if not token:
        return {"token": None, 
                "punya_profil": False,
                "pesan": "Akun dibuat. Cek email untuk konfirmasi, lalu masuk."}
    return {"token": token, 
            "punya_profil": False, 
            "pesan": "Akun berhasil dibuat."}

@app.post("/api/auth/masuk")
def auth_masuk(a: AkunMasuk) -> dict:
    _cek_db()
    periksa_sandi(a.email)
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
    _cek_db()
    kirim_reset_sandi(a.email)
    return {"pesan": "Pemulihan sudah terkirim ke Email-mu."}

# Endpoint: profil pengguna
@app.get("/api/saya")
def saya(row: dict = Depends(pengguna_saat_ini)) -> dict:
    ada = _punya_profil(row)
    s = _sesi(row) if ada else None
    layak = not (s and s.perlu_dokter)
    return {"email": row.get("email"), "nama": row.get("nama"),
            "punya_profil": ada,
            "ringkasan": _ringkasan(s) if ada else None,
            "layak": layak,
            "rujukan": _rujukan(s) if not layak else None}

def _rujukan(s) -> dict | None:
    if not s or not s.rujuk:
        return None
    return {"kategori": s.rujuk.kategori, "alasan": s.rujuk.alasan,
            "bmi": round(s.rujuk.bmi, 1) if s.rujuk.bmi else None,
            "pesan": templates.rujuk_dokter(s.rujuk.alasan)}

@app.get("/api/batas-usia")
def batas_usia() -> dict:
    return {"umur_min": UMUR_DEWASA_MIN, "umur_maks": UMUR_LANSIA - 1}

@app.post("/api/kelayakan")
def cek_kelayakan(k: KelayakanMasuk, row: dict = Depends(pengguna_saat_ini)) -> dict:
    h = periksa_kelayakan(k.umur, k.berat, k.tinggi)
    if h.layak:
        return {"layak": True, "rujukan": None}
    return {"layak": False,
            "rujukan": {"kategori": h.kategori, "alasan": h.alasan,
                        "bmi": h.bmi,
                        "pesan": templates.rujuk_dokter(h.alasan)}}

@app.get("/api/profil")
def ambil_profil(row: dict = Depends(pengguna_saat_ini)) -> dict:
    if not _punya_profil(row):
        raise HTTPException(404, "Profil belum diisi.")
    return {
        "nama": row.get("nama"), "gender": row.get("gender"),
        "umur": _umur_row(row),
        "tanggal_lahir": str(row["tanggal_lahir"]) if row.get("tanggal_lahir") else None,
        "tinggi": float(row["tinggi"]) if row.get("tinggi") else None,
        "berat": float(row["berat"]) if row.get("berat") else None,
        "target_berat": float(row["target_berat"]) if row.get("target_berat") else None,
        "aktivitas": row.get("aktivitas"), "goal": row.get("goal"),
        "alergi": row.get("alergi") or [], "email": row.get("email"),
    }

@app.post("/api/profil")
def simpan_profil(p: ProfilMasuk, row: dict = Depends(pengguna_saat_ini)) -> dict:
    perbarui = _punya_profil(row)
    profil = ProfilPengguna(
        nama=p.nama, gender=Gender(p.gender), umur=p.umur,
        tinggi=p.tinggi, berat=p.berat, target_berat=p.target_berat,
        aktivitas=Aktivitas(p.aktivitas),
        goal=Goal(p.goal) if p.goal else None, alergi=p.alergi,
    )
    arah = profil.goal_bertentangan()
    if arah and periksa_kelayakan(p.umur, p.berat, p.tinggi).layak:
        raise HTTPException(400, templates.goal_bertentangan(
            profil.goal, arah, p.berat, p.target_berat))

    s = _sesi(row) if perbarui else Sesi(_matcher, matcher_olahraga=_matcher_olahraga)
    s.set_profil(profil)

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
    if p.tanggal_lahir:
        data["tanggal_lahir"] = str(p.tanggal_lahir)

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
            "ringkasan": _ringkasan(s),
            "peringatan": None if (perbarui or s.perlu_dokter)
                          else templates.catatan_perkiraan(),
            "rujukan": _rujukan(s) if s.perlu_dokter else None}

# Endpoint: percakapan
@app.get("/api/saran")
def saran(row: dict = Depends(pengguna_saat_ini)) -> dict:
    s = _sesi(row)
    if s.perlu_dokter or not s.target:
        return {"saran": None}
    teks = s.saran_makanan()
    repo.simpan_percakapan(row["id"], "asisten", teks)
    return {"saran": teks}

@app.post("/api/chat")
def chat(m: PesanMasuk, row: dict = Depends(pengguna_saat_ini)) -> dict:
    pengguna_id = row["id"]
    s = _sesi(row)

    n_makan, n_olahraga = len(s._catatan_hari), len(s._olahraga_hari)
    balasan = s.pesan(m.teks)

    for nama, kalori in s._catatan_hari[n_makan:]:
        repo.simpan_makan(pengguna_id, nama, 1.0, kalori)
    for nama, jam, kalori in s._olahraga_hari[n_olahraga:]:
        repo.simpan_olahraga(pengguna_id, nama, jam, kalori)
    for nama, kalori in s._makanan_baru:
        try:
            repo.tambah_makanan_pengguna(nama, kalori, pengguna_id)
        except Exception:
            log.exception("gagal menyimpan makanan pengguna: %s", nama)
    s._makanan_baru.clear()
    if len(s._catatan_hari) < n_makan:
        repo.hapus_makan_terakhir(pengguna_id)

    bagian = [b for b in balasan.split(templates.PEMISAH_BUBBLE) if b.strip()]
    repo.simpan_percakapan(pengguna_id, "pengguna", m.teks)
    for teks in bagian:
        repo.simpan_percakapan(pengguna_id, "asisten", teks)
    repo.simpan_riwayat(pengguna_id, date.today(), s.total_kalori_hari_ini,
                        s.total_olahraga_hari_ini,
                        s.target.target_kalori if s.target else None)

    return {"balasan": bagian[0] if bagian else balasan, "pesan": bagian,
            "opsi": s.opsi_balasan, "ringkasan": _ringkasan(s)}

def _setelah_hapus(row: dict) -> dict:
    _cache.pop(row["id"], None)
    s = _sesi(row)
    makan, olahraga = repo.catatan_hari(row["id"])
    repo.simpan_riwayat(row["id"], date.today(), 
                        s.total_kalori_hari_ini,
                        s.total_olahraga_hari_ini,
                        s.target.target_kalori if s.target else None)
    return {"ringkasan": _ringkasan(s), 
            "catatan_makan": makan,
            "catatan_olahraga": olahraga}

@app.delete("/api/catatan/makan/{catatan_id}")
def hapus_catatan_makan(catatan_id: str, row: dict = Depends(pengguna_saat_ini)) -> dict:
    if not repo.hapus_makan(row["id"], catatan_id):
        raise HTTPException(status_code=404, detail="Catatan tidak ditemukan.")
    return _setelah_hapus(row)

@app.delete("/api/catatan/olahraga/{catatan_id}")
def hapus_catatan_olahraga(catatan_id: str, row: dict = Depends(pengguna_saat_ini)) -> dict:
    if not repo.hapus_olahraga(row["id"], catatan_id):
        raise HTTPException(status_code=404, detail="Catatan tidak ditemukan.")
    return _setelah_hapus(row)

@app.get("/api/dashboard")
def dashboard(row: dict = Depends(pengguna_saat_ini)) -> dict:
    s = _sesi(row)
    makan, olahraga = repo.catatan_hari(row["id"])
    return {
        "ringkasan": _ringkasan(s),
        "catatan_makan": makan,
        "catatan_olahraga": olahraga,
        "profil": {"nama": s.profil.nama, 
                   "berat": s.profil.berat,
                   "target_berat": s.profil.target_berat},
    }

def _pembuka_hari(row: dict, s: Sesi, hari: date,
                  pesan: list[dict]) -> list[dict]:
    if pesan or hari != date.today() or s.perlu_dokter or not s.target:
        return pesan
    baru = [templates.sapaan_harian(s.profil.nama, s.target),
            templates.ajakan_mulai()]
    for teks in baru:
        repo.simpan_percakapan(row["id"], "asisten", teks)
    return [{"peran": "asisten", "teks": teks} for teks in baru]

@app.get("/api/percakapan")
def percakapan(batas: int = 50, tanggal: str | None = None,
               row: dict = Depends(pengguna_saat_ini)) -> dict:
    s = _sesi(row)
    if tanggal:
        try:
            hari = date.fromisoformat(tanggal)
        except ValueError:
            raise HTTPException(400, "Format tanggal harus YYYY-MM-DD.")
    else:
        hari = date.today()
    pesan = repo.ambil_percakapan(row["id"], batas, hari)
    return {"tanggal": hari.isoformat(),
            "pesan": _pembuka_hari(row, s, hari, pesan)}

@app.get("/api/percakapan-riwayat")
def percakapan_riwayat(batas_hari: int = 14,
                       row: dict = Depends(pengguna_saat_ini)) -> dict:
    return {"hari": repo.riwayat_percakapan(row["id"], batas_hari)}

@app.post("/api/masukan", status_code=201)
def kirim_masukan(m: MasukanMasuk,
                  row: dict = Depends(pengguna_saat_ini)) -> dict:
    teks = m.teks.strip()
    if not teks:
        raise HTTPException(400, "Masukan tidak boleh kosong.")
    repo.simpan_masukan(row["id"], teks, m.halaman)
    return {"pesan": "Masukan terkirim. Terima kasih!"}

# Endpoint: riwayat harian
@app.get("/api/riwayat")
def riwayat(batas: int = 30, row: dict = Depends(pengguna_saat_ini)) -> dict:
    return {"riwayat": repo.ambil_riwayat(row["id"], batas)}

@app.get("/api/riwayat/{tanggal}")
def riwayat_satu_hari(tanggal: str, row: dict = Depends(pengguna_saat_ini)) -> dict:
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