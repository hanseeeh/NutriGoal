"""Orkestrator NLU: gabung intent + entitas jadi NLUResult."""

from __future__ import annotations

from app.core.models import Intent, NLUResult
from app.nlu.entity import (
    cari_durasi_jam,
    ekstrak_entitas,
    ekstrak_makanan,
    ekstrak_olahraga,
)
from app.nlu.intent import klasifikasi_intent

INTENT_BUTUH_MAKANAN = {Intent.LAPOR_MAKANAN, Intent.TANYA_KALORI}


def analisis(teks: str) -> NLUResult:
    intent = klasifikasi_intent(teks)
    entities = ekstrak_entitas(teks, ada_konteks_goal=(intent == Intent.SET_GOAL))
    if intent in INTENT_BUTUH_MAKANAN:
        entities.makanan = ekstrak_makanan(teks)
    if intent == Intent.LAPOR_OLAHRAGA:
        entities.olahraga = ekstrak_olahraga(teks)
        entities.durasi_jam = cari_durasi_jam(teks)
    return NLUResult(intent=intent, entities=entities, teks_asli=teks)