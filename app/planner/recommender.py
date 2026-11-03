
from __future__ import annotations
from app.core.models import Goal, Makanan, Rekomendasi
from app.planner.mealplan import _olahan, _umum, dikurasi, layak

BUKAN_MENU_UTAMA = {"sambal", "kopi hitam", "teh manis", "kerupuk", "nasi putih"}
_KELOMPOK_SEHAT = {"pokok", "protein_hewani", "protein_nabati", "sayur", "buah"}

def _sehat(m: Makanan) -> bool:
    return m.sumber == "tkpi" and m.kategori in _KELOMPOK_SEHAT and layak(m.nama)

def _mengandung_alergen(makanan: Makanan, alergi: set[str]) -> bool:
    if not alergi:
        return False
    return (any(tag in alergi for tag in makanan.alergen)
            or any(a in makanan.nama for a in alergi))

def _skor(makanan: Makanan, goal: Goal) -> float:
    if goal == Goal.BULKING:
        return makanan.kalori + makanan.protein_g * 4
    return makanan.protein_g / makanan.kalori if makanan.kalori else 0.0

def _alasan(makanan: Makanan, goal: Goal) -> str:
    if goal == Goal.BULKING:
        return f"padat energi ({makanan.kalori:.0f} kkal/100g) & berprotein ({makanan.protein_g:.0f}g)"
    if goal == Goal.STAY:
        return f"berprotein ({makanan.protein_g:.0f}g) dengan kalori wajar ({makanan.kalori:.0f} kkal/100g)"
    return f"tinggi protein ({makanan.protein_g:.0f}g), kalori terkontrol ({makanan.kalori:.0f} kkal/100g)"

def rekomendasikan(daftar_makanan: list[Makanan], goal: Goal,
                   alergi: list[str] | None = None, jumlah: int = 3) -> list[Rekomendasi]:
    alergi_set = {a.strip().lower() for a in (alergi or [])}
    sehat = [m for m in daftar_makanan if _sehat(m)] or daftar_makanan
    kandidat = [
        m for m in sehat
        if m.nama not in BUKAN_MENU_UTAMA and not _mengandung_alergen(m, alergi_set)
    ]
    pilihan = [m for m in kandidat if dikurasi(m.nama)] or kandidat
    pilihan.sort(key=lambda m: (_umum(m.nama), _olahan(m.nama), -_skor(m, goal)))
    return [Rekomendasi(makanan=m, alasan=_alasan(m, goal)) for m in pilihan[:jumlah]]
