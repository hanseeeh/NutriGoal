from __future__ import annotations
import re
from datetime import date, datetime, time, timedelta
from typing import Any
from app.db.supabase_client import coba_ulang, get_supabase

def _jalankan(kueri):
    return coba_ulang(kueri.execute)

# User Management
def buat_pengguna(data: dict[str, Any]) -> str:
    hasil = _jalankan(get_supabase().table("pengguna").insert(data))
    return hasil.data[0]["id"]

def buat_pengguna_kosong(auth_id: str, email: str) -> str:
    hasil = _jalankan(get_supabase().table("pengguna").insert({"auth_id": auth_id, "email": email}))
    return hasil.data[0]["id"]

def ambil_pengguna_by_auth(auth_id: str) -> dict | None:
    hasil = _jalankan(get_supabase().table("pengguna").select("*").eq("auth_id", auth_id).limit(1))
    return hasil.data[0] if hasil.data else None

def ambil_pengguna(pengguna_id: str) -> dict | None:
    hasil = _jalankan(get_supabase().table("pengguna").select("*").eq("id", pengguna_id).limit(1))
    return hasil.data[0] if hasil.data else None

def ubah_pengguna(pengguna_id: str, data: dict[str, Any]) -> None:
    _jalankan(get_supabase().table("pengguna").update(data).eq("id", pengguna_id))

# Daily Records Management
def simpan_makan(pengguna_id: str, nama: str, porsi: float, kalori: float, tanggal: date | None = None) -> None:_jalankan(get_supabase().table("catatan_makan").insert({
        "pengguna_id": pengguna_id, "nama": nama, "porsi": porsi,
        "kalori": kalori, "tanggal": str(tanggal or date.today()),
    }))

def simpan_olahraga(pengguna_id: str, nama: str, jam: float, kalori: float,
                    tanggal: date | None = None) -> None:
    _jalankan(get_supabase().table("catatan_olahraga").insert({
        "pengguna_id": pengguna_id, "nama": nama, "durasi_jam": jam,
        "kalori": kalori, "tanggal": str(tanggal or date.today()),
    }))

def catatan_hari(pengguna_id: str, tanggal: date | None = None) -> tuple[list, list]:
    hari = str(tanggal or date.today())
    sb = get_supabase()
    makan = _jalankan(sb.table("catatan_makan").select("*")
                      .eq("pengguna_id", pengguna_id).eq("tanggal", hari)
                      .order("dicatat_pada")).data
    olahraga = _jalankan(sb.table("catatan_olahraga").select("*")
                         .eq("pengguna_id", pengguna_id).eq("tanggal", hari)
                         .order("dicatat_pada")).data
    return makan, olahraga

# Delete Records
def hapus_makan_terakhir(pengguna_id: str, tanggal: date | None = None) -> None:
    hari = str(tanggal or date.today())
    sb = get_supabase()
    baris = _jalankan(sb.table("catatan_makan").select("id")
                      .eq("pengguna_id", pengguna_id).eq("tanggal", hari)
                      .order("dicatat_pada", desc=True).limit(1)).data
    if baris:
        _jalankan(sb.table("catatan_makan").delete().eq("id", baris[0]["id"]))

def _hapus_catatan(tabel: str, pengguna_id: str, catatan_id: str) -> bool:
    baris = _jalankan(get_supabase().table(tabel).select("id")
                      .eq("id", catatan_id).eq("pengguna_id", pengguna_id)).data
    if not baris:
        return False
    _jalankan(get_supabase().table(tabel).delete()
              .eq("id", catatan_id).eq("pengguna_id", pengguna_id))
    return True

def hapus_makan(pengguna_id: str, catatan_id: str) -> bool:
    return _hapus_catatan("catatan_makan", pengguna_id, catatan_id)

def hapus_olahraga(pengguna_id: str, catatan_id: str) -> bool:
    return _hapus_catatan("catatan_olahraga", pengguna_id, catatan_id)

# Feedback & Conversation
def simpan_percakapan(pengguna_id: str, peran: str, teks: str) -> None:
    _jalankan(get_supabase().table("percakapan").insert({
        "pengguna_id": pengguna_id, "peran": peran, "teks": teks,
    }))

def _awal_hari(hari: date) -> str:
    return datetime.combine(hari, time.min).astimezone().isoformat()

_PECAHAN_DETIK = re.compile(r"\.(\d+)")

def _ke_waktu(teks: str) -> datetime:
    rapi = _PECAHAN_DETIK.sub(
        lambda m: "." + m.group(1)[:6].ljust(6, "0"),
        teks.replace("Z", "+00:00"), count=1)
    return datetime.fromisoformat(rapi)

def _tanggal_lokal(waktu: str) -> str:
    return _ke_waktu(waktu).astimezone().date().isoformat()

def ambil_percakapan(pengguna_id: str, batas: int = 50,
                     pada: date | None = None) -> list[dict]:
    kueri = (get_supabase().table("percakapan").select("peran, teks, waktu")
             .eq("pengguna_id", pengguna_id))
    if pada:
        kueri = (kueri.gte("waktu", _awal_hari(pada))
                      .lt("waktu", _awal_hari(pada + timedelta(days=1))))
    return _jalankan(kueri.order("waktu").limit(batas)).data

# Convorsation History
def riwayat_percakapan(pengguna_id: str, batas_hari: int = 14) -> list[dict]:
    baris = _jalankan(get_supabase().table("percakapan")
                      .select("peran, teks, waktu")
                      .eq("pengguna_id", pengguna_id)
                      .order("waktu", desc=True).limit(500)).data

    per_hari: dict[str, dict] = {}
    for b in baris:
        hari = _tanggal_lokal(b["waktu"])
        isi = per_hari.setdefault(
            hari, {"tanggal": hari, "jumlah": 0, "cuplikan": ""})
        isi["jumlah"] += 1
        if b["peran"] == "pengguna":
            isi["cuplikan"] = b["teks"][:90]

    urut = sorted(per_hari.values(), key=lambda d: d["tanggal"], reverse=True)
    return urut[:batas_hari]

def simpan_riwayat(pengguna_id: str, tanggal: date, total_makan: float,
                   total_olahraga: float, target_kalori: float | None) -> None:
    net = total_makan - total_olahraga
    _jalankan(get_supabase().table("riwayat_harian").upsert({
        "pengguna_id": pengguna_id, "tanggal": str(tanggal),
        "total_makan": total_makan, "total_olahraga": total_olahraga,
        "net_kalori": net, "target_kalori": target_kalori,
        "selisih": (target_kalori - net) if target_kalori else None,
    }, on_conflict="pengguna_id,tanggal"))

def ambil_riwayat(pengguna_id: str, batas: int = 30) -> list[dict]:
    hasil = _jalankan(get_supabase().table("riwayat_harian").select("*")
                      .eq("pengguna_id", pengguna_id)
                      .order("tanggal", desc=True).limit(batas))
    return list(reversed(hasil.data))

def ambil_riwayat_tanggal(pengguna_id: str, tanggal: date) -> dict | None:
    hasil = _jalankan(get_supabase().table("riwayat_harian").select("*")
                      .eq("pengguna_id", pengguna_id).eq("tanggal", str(tanggal))
                      .limit(1))
    return hasil.data[0] if hasil.data else None

def tanggal_bercatatan(pengguna_id: str, sejak: date) -> list[str]:
    sb = get_supabase()
    kumpulan: set[str] = set()
    for tabel in ("catatan_makan", "catatan_olahraga"):
        baris = _jalankan(sb.table(tabel).select("tanggal")
                          .eq("pengguna_id", pengguna_id) .gte("tanggal", str(sejak))).data
        kumpulan.update(b["tanggal"] for b in baris if b.get("tanggal"))
    return sorted(kumpulan)


def tanggal_riwayat(pengguna_id: str, sejak: date) -> set[str]:
    baris = _jalankan(get_supabase().table("riwayat_harian").select("tanggal")
                      .eq("pengguna_id", pengguna_id)
                      .gte("tanggal", str(sejak))).data
    return {b["tanggal"] for b in baris if b.get("tanggal")}

# User-defined Foods
def ambil_makanan_pengguna(pengguna_id: str) -> list[dict]:
    return _jalankan(get_supabase().table("makanan_pengguna")
                     .select("nama, kalori, porsi_gram")
                     .eq("ditambah_oleh", pengguna_id)).data

def tambah_makanan_pengguna(nama: str, kalori: float,
                            pengguna_id: str | None = None) -> None:
    _jalankan(get_supabase().table("makanan_pengguna").insert({
        "nama": nama, "kalori": kalori, "ditambah_oleh": pengguna_id,
    }))

# Feedback
def simpan_masukan(pengguna_id: str, teks: str, halaman: str | None) -> None:
    _jalankan(get_supabase().table("masukan").insert({
        "pengguna_id": pengguna_id, "teks": teks, "halaman": halaman,
    }))