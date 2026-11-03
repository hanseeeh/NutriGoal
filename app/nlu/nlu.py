
from __future__ import annotations
import os
from app.core.models import Intent, NLUResult
from app.nlu.entity import (KATA_BUANG_OLAHRAGA, cari_durasi_jam,
                            ekstrak_entitas, ekstrak_makanan, ekstrak_olahraga)
from app.nlu.intent import klasifikasi_intent

INTENT_BUTUH_MAKANAN = {Intent.LAPOR_MAKANAN, Intent.TANYA_KALORI}

def _pakai_model(env: str) -> bool:
    """Model IndoBERT jadi jalur utama; regex jadi cadangan."""
    return os.getenv(env, "1") != "0"


def _kata_isian(nama: str) -> bool:
    """Nama yang seluruh katanya kata pembuka, mis. "olahraga" sendirian.

    Pengenal entitas kadang mengembalikan kata itu sebagai nama olahraganya,
    sehingga yang dicari di tabel MET adalah kata "olahraga" dan selalu gagal.
    """
    kata = str(nama).lower().split()
    return bool(kata) and all(k in KATA_BUANG_OLAHRAGA for k in kata)


def _klasifikasi(teks: str) -> Intent:
    """FALLBACK dari model berarti tidak tahu, jadi diserahkan ke regex."""
    if _pakai_model("NLU_MODEL"):
        from app.nlu.intent_model import get_intent_model, tersedia
        if tersedia():
            try:
                hasil = get_intent_model().klasifikasi(teks)
                if hasil is not Intent.FALLBACK:
                    return hasil
            except Exception:
                pass
    return klasifikasi_intent(teks)

def _ekstrak_entitas(teks: str, intent: Intent):
    if _pakai_model("NLU_NER"):
        from app.nlu.ner_model import get_ner_model, tersedia
        if tersedia():
            try:
                ent = get_ner_model().prediksi(teks)
                if intent in INTENT_BUTUH_MAKANAN and not ent.makanan:
                    ent.makanan = ekstrak_makanan(teks)
                if intent == Intent.LAPOR_OLAHRAGA:
                    if not ent.olahraga or _kata_isian(ent.olahraga):
                        ent.olahraga = ekstrak_olahraga(teks) or ent.olahraga
                    ent.durasi_jam = cari_durasi_jam(teks) or ent.durasi_jam
                return ent
            except Exception:
                pass
    entities = ekstrak_entitas(teks, ada_konteks_goal=(intent == Intent.SET_GOAL))
    if intent in INTENT_BUTUH_MAKANAN:
        entities.makanan = ekstrak_makanan(teks)
    if intent == Intent.LAPOR_OLAHRAGA:
        entities.olahraga = ekstrak_olahraga(teks)
        entities.durasi_jam = cari_durasi_jam(teks)
    return entities

def analisis(teks: str) -> NLUResult:
    intent = _klasifikasi(teks)
    entities = _ekstrak_entitas(teks, intent)
    return NLUResult(intent=intent, entities=entities, teks_asli=teks)
