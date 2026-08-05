"""Rekomendasi makanan sesuai goal, disaring dari alergen pengguna (rule-based)."""

from __future__ import annotations

from app.core.models import Goal, Makanan, Rekomendasi

BUKAN_MENU_UTAMA = {"sambal", "kopi hitam", "teh manis", "kerupuk", "nasi putih"}


def _mengandung_alergen(makanan: Makanan, alergi: list[str]) -> bool:
    if not alergi:
        return False
    dihindari = {a.strip().lower() for a in alergi}
    return any(tag in dihindari for tag in makanan.alergen)


def _skor(makanan: Makanan, goal: Goal) -> float:
    # cutting: protein per kalori; bulking: kalori + protein
    if goal == Goal.CUTTING:
        return makanan.protein_g / makanan.kalori if makanan.kalori else 0.0
    return makanan.kalori + makanan.protein_g * 4


def _alasan(makanan: Makanan, goal: Goal) -> str:
    if goal == Goal.CUTTING:
        return f"tinggi protein ({makanan.protein_g:.0f}g), kalori terkontrol ({makanan.kalori:.0f} kkal/100g)"
    return f"padat energi ({makanan.kalori:.0f} kkal/100g) & berprotein ({makanan.protein_g:.0f}g)"


def rekomendasikan(daftar_makanan: list[Makanan], goal: Goal,
                   alergi: list[str] | None = None, jumlah: int = 3) -> list[Rekomendasi]:
    """Kembalikan `jumlah` rekomendasi teratas sesuai goal, bebas alergen."""
    alergi = alergi or []
    kandidat = [
        m for m in daftar_makanan
        if m.nama not in BUKAN_MENU_UTAMA and not _mengandung_alergen(m, alergi)
    ]
    kandidat.sort(key=lambda m: _skor(m, goal), reverse=True)
    return [Rekomendasi(makanan=m, alasan=_alasan(m, goal)) for m in kandidat[:jumlah]]
