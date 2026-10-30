
from __future__ import annotations
from dataclasses import dataclass
from app.core.models import Goal, Profile
from app.rule_engine.calculator import hitung_bmr, hitung_tdee

BATAS_SURPLUS_EKSTREM = 900
BATAS_SURPLUS_BULKING = BATAS_SURPLUS_EKSTREM 

@dataclass
class HasilGuardrail:
    aman: bool
    alasan: str
    batas_bawah: float | None = None
    batas_atas: float | None = None

def periksa_asupan(profile: Profile, goal: Goal, asupan_kalori: float) -> HasilGuardrail:
    bmr = round(hitung_bmr(profile), 1)
    tdee = round(hitung_tdee(profile), 1)
    batas_atas = round(tdee + BATAS_SURPLUS_EKSTREM, 1)

    if asupan_kalori < bmr:
        return HasilGuardrail(
            False,
            f"Asupan {asupan_kalori:.0f} kkal di bawah BMR ({bmr:.0f} kkal). "
            "Defisit terlalu ekstrem dan berisiko untuk kesehatan.",
            batas_bawah=bmr, batas_atas=batas_atas,
        )
    if asupan_kalori > batas_atas:
        return HasilGuardrail(
            False,
            f"Asupan {asupan_kalori:.0f} kkal melebihi batas aman ({batas_atas:.0f} kkal "
            f"= TDEE + {BATAS_SURPLUS_EKSTREM}). Surplus terlalu ekstrem.",
            batas_bawah=bmr, batas_atas=batas_atas,
        )
    return HasilGuardrail(
        True, f"Asupan {asupan_kalori:.0f} kkal masih aman untuk {goal.value}.",
        batas_bawah=bmr, batas_atas=batas_atas,
    )
