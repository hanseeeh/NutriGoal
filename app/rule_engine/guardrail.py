"""Guardrail dua arah: tolak defisit/surplus ekstrem. Keputusan rule-based."""

from __future__ import annotations

from dataclasses import dataclass

from app.core.models import Goal, Profile
from app.rule_engine.calculator import hitung_bmr, hitung_tdee

BATAS_SURPLUS_BULKING = 900  # batas surplus di atas TDEE


@dataclass
class HasilGuardrail:
    aman: bool
    alasan: str
    batas_bawah: float | None = None
    batas_atas: float | None = None


def periksa_asupan(profile: Profile, goal: Goal, asupan_kalori: float) -> HasilGuardrail:
    """Cek apakah rencana asupan harian masih di rentang aman."""
    bmr = round(hitung_bmr(profile), 1)
    tdee = round(hitung_tdee(profile), 1)

    if goal == Goal.CUTTING:
        if asupan_kalori < bmr:
            return HasilGuardrail(
                False,
                f"Asupan {asupan_kalori:.0f} kkal di bawah BMR ({bmr:.0f} kkal). "
                "Defisit terlalu ekstrem dan berisiko untuk kesehatan.",
                batas_bawah=bmr, batas_atas=tdee,
            )
        return HasilGuardrail(
            True, f"Asupan {asupan_kalori:.0f} kkal masih aman untuk cutting.",
            batas_bawah=bmr, batas_atas=tdee,
        )

    batas_atas = round(tdee + BATAS_SURPLUS_BULKING, 1)
    if asupan_kalori > batas_atas:
        return HasilGuardrail(
            False,
            f"Asupan {asupan_kalori:.0f} kkal melebihi batas aman ({batas_atas:.0f} kkal "
            f"= TDEE + {BATAS_SURPLUS_BULKING}). Surplus terlalu ekstrem.",
            batas_bawah=tdee, batas_atas=batas_atas,
        )
    return HasilGuardrail(
        True, f"Asupan {asupan_kalori:.0f} kkal masih aman untuk bulking.",
        batas_bawah=tdee, batas_atas=batas_atas,
    )