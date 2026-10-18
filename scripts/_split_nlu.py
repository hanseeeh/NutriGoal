"""Split train/test GROUP-AWARE untuk data NLU (mencegah data leakage).

Dataset berisi kalimat asli (aug=False) dan varian augmentasi slang (aug=True);
setiap baris menyimpan `grp` = indeks kalimat asli asalnya.

Aturan split:
  - TEST  : hanya kalimat ASLI dari grup yang di-hold out (tanpa varian).
  - TRAIN : seluruh baris (asli + varian) dari grup sisanya.
  - Varian milik grup test DIBUANG, supaya model tak pernah melihat
    kalimat test dalam bentuk apa pun.

Dipakai bersama oleh train_intent.py dan eval_nlu.py agar split identik.
"""

from __future__ import annotations

import json
from pathlib import Path

from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/nlu/dataset.jsonl"
SEED, TEST_SIZE = 42, 0.2


def muat_baris(path: Path = DATA) -> list[dict]:
    if not path.exists():
        raise SystemExit(f"File tak ada: {path}. Jalankan build_nlu_dataset.py dulu.")
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def split_group_aware(rows: list[dict], seed: int = SEED,
                      test_size: float = TEST_SIZE) -> tuple[list[dict], list[dict]]:
    """Kembalikan (train, test) bebas leakage. Lihat aturan di docstring modul."""
    asli = [r for r in rows if not r.get("aug")]
    if not asli:
        raise SystemExit("Dataset tak punya penanda 'aug'/'grp'. Regenerasi dulu.")

    grp_tr, grp_te = train_test_split(
        [r["grp"] for r in asli], test_size=test_size,
        stratify=[r["intent"] for r in asli], random_state=seed,
    )
    set_tr, set_te = set(grp_tr), set(grp_te)

    train = [r for r in rows if r["grp"] in set_tr]
    test = [r for r in rows if r["grp"] in set_te and not r.get("aug")]
    return train, test
