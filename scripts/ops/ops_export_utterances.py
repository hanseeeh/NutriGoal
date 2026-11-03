"""Ekspor ujaran nyata peserta dari tabel percakapan jadi bakal test set NLU.

Kolom `intent` ditulis kosong untuk dilabel manual, lalu dipakai lewat
`python scripts\eval_nlu.py --uji <berkas>`.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.db.supabase_client import coba_ulang, get_supabase, terkonfigurasi

ROOT = Path(__file__).resolve().parents[2]
LATIH = ROOT / "data/nlu/dataset.jsonl"
KELUAR = ROOT / "data/nlu/ujaran_nyata.jsonl"

INTENT = ("lapor_makanan", "lapor_olahraga", "tanya_kalori", "minta_mealplan",
          "cek_progress", "set_profile", "set_goal", "butuh_motivasi",
          "fallback")

HALAMAN = 1000


def _rapikan(t: str) -> str:
    return " ".join(str(t).split()).strip().lower()


def _ujaran_peserta(sb) -> list[str]:
    hasil: list[str] = []
    mulai = 0
    while True:
        baris = coba_ulang(
            sb.table("percakapan").select("teks, peran")
            .eq("peran", "pengguna")
            .range(mulai, mulai + HALAMAN - 1).execute
        ).data
        hasil.extend(b["teks"] for b in baris if b.get("teks"))
        if len(baris) < HALAMAN:
            return hasil
        mulai += HALAMAN


def _sudah_dilatih() -> set[str]:
    if not LATIH.exists():
        return set()
    with open(LATIH, encoding="utf-8") as f:
        return {_rapikan(json.loads(b)["text"]) for b in f if b.strip()}


def _sudah_dilabel(jalur: Path) -> dict[str, str]:
    if not jalur.exists():
        return {}
    with open(jalur, encoding="utf-8") as f:
        baris = [json.loads(b) for b in f if b.strip()]
    return {_rapikan(r["text"]): r.get("intent", "") for r in baris}


def main() -> None:
    p = argparse.ArgumentParser(
        description="Ekspor ujaran nyata peserta untuk dilabel manual.")
    p.add_argument("--keluar", default=str(KELUAR), help="berkas tujuan")
    p.add_argument("--min-kata", type=int, default=1,
                   help="buang ujaran lebih pendek dari ini")
    a = p.parse_args()

    if not terkonfigurasi():
        raise SystemExit(
            "SUPABASE_URL / SUPABASE_SERVICE_KEY belum diisi di .env.\n"
            "Lihat bagian Supabase di README.md")

    tujuan = Path(a.keluar)
    lama = _sudah_dilabel(tujuan)
    latih = _sudah_dilatih()

    mentah = _ujaran_peserta(get_supabase())
    unik: dict[str, str] = {}
    for t in mentah:
        k = _rapikan(t)
        if k and len(k.split()) >= a.min_kata and k not in unik:
            unik[k] = t.strip()

    baru = {k: v for k, v in unik.items() if k not in latih}
    terlabel = sum(1 for k in baru if lama.get(k))

    tujuan.parent.mkdir(parents=True, exist_ok=True)
    with open(tujuan, "w", encoding="utf-8") as f:
        for k, asli in sorted(baru.items()):
            f.write(json.dumps(
                {"text": asli, "intent": lama.get(k, ""), "sumber": "peserta"},
                ensure_ascii=False) + "\n")

    print(f"ujaran peserta mentah     : {len(mentah)}")
    print(f"unik setelah dirapikan    : {len(unik)}")
    print(f"sudah ada di data latih   : {len(unik) - len(baru)} (dibuang)")
    print(f"ditulis ke berkas         : {len(baru)}")
    print(f"  sudah berlabel          : {terlabel}")
    print(f"  menunggu dilabel        : {len(baru) - terlabel}")
    print(f"\nTersimpan di {tujuan}")
    print("Isi kolom \"intent\" pada tiap baris dengan salah satu:")
    print("  " + ", ".join(INTENT))
    print("\nLalu: python scripts/eval/eval_nlu.py --uji " + str(tujuan))


if __name__ == "__main__":
    main()
