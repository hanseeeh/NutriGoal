"""Siapkan berkas adjudikasi untuk setiap ketidaksepakatan model vs regex.

F1 pada eval_ner.py mengukur kesesuaian dengan acuan regex, bukan ketepatan,
karena acuannya bukan anotasi manusia. Memberi label tangan pada seluruh
dataset mahal, tapi tidak perlu: model dan regex hanya berbeda pada sebagian
kecil kalimat, dan hanya pada kalimat itulah penilaian manusia mengubah
angka. Skrip ini mengumpulkan seluruh beda tersebut, satu baris tiap jenis
entitas, lalu eval_ner.py membacanya kembali untuk menghitung ketepatan
model DAN ketepatan regex.

Isi kolom "benar" dengan salah satu: regex | model | dua-duanya_salah
Baris yang kolomnya masih kosong diabaikan saat berhitung, jadi berkasnya
boleh diisi bertahap.

Jalankan: python scripts/eval/adjudikasi_ner.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.shared.split_dataset import muat_baris, split_group_aware
from app.nlu.ner_model import get_ner_model, tersedia

ROOT = Path(__file__).resolve().parents[2]
DATA_NER = ROOT / "data/nlu/ner_dataset.jsonl"
BERKAS = ROOT / "data/nlu/adjudikasi_ner.jsonl"

PILIHAN = ("regex", "model", "dua-duanya_salah")

DIPAKAI_PRODUKSI = {
    "FOOD": "model dipakai; parser hanya kalau model kosong",
    "ACTIVITY": "parser menang kalau model kosong atau berisi kata pengisi",
    "DURATION": "parser selalu menang; model hanya kalau parser kosong",
}


def span(tokens: list[str], labels: list[str]) -> dict[str, list[str]]:
    hasil: dict[str, list[str]] = {}
    nama, buf = None, []
    for t, l in zip(tokens, labels):
        if l.startswith("B-"):
            if nama:
                hasil.setdefault(nama, []).append(" ".join(buf))
            nama, buf = l[2:], [t]
        elif l.startswith("I-") and nama == l[2:]:
            buf.append(t)
        else:
            if nama:
                hasil.setdefault(nama, []).append(" ".join(buf))
            nama, buf = None, []
    if nama:
        hasil.setdefault(nama, []).append(" ".join(buf))
    return hasil


def muat_ner() -> list[dict]:
    if not DATA_NER.exists():
        raise SystemExit(f"File tak ada: {DATA_NER}")
    return [json.loads(l) for l in
            DATA_NER.read_text(encoding="utf-8").splitlines() if l.strip()]


def muat_adjudikasi(jalur: Path = BERKAS) -> list[dict]:
    """Baca berkas adjudikasi apa pun bentuknya.

    Berkas ini diisi tangan, jadi bentuknya bisa berubah: senarai JSON
    berindentasi, satu objek per baris, atau campuran keduanya setelah
    sebagian dirapikan editor. Pemindaian objek demi objek menerima
    ketiganya, sehingga label yang sudah diisi tidak pernah hilang.
    """
    if not jalur.exists():
        return []
    isi = jalur.read_text(encoding="utf-8").strip()
    if not isi:
        return []
    try:
        data = json.loads(isi)
    except json.JSONDecodeError:
        return _pindai_objek(isi)
    return data if isinstance(data, list) else [data]


def _pindai_objek(isi: str) -> list[dict]:
    pembaca = json.JSONDecoder()
    hasil: list[dict] = []
    i, n = 0, len(isi)
    while i < n:
        while i < n and isi[i] in ' \t\r\n,':
            i += 1
        if i >= n:
            break
        obj, i = pembaca.raw_decode(isi, i)
        hasil.append(obj)
    return hasil


def kunci(baris: dict) -> tuple[str, str]:
    return baris["teks"], baris["entitas"]


def kumpulkan(rows: list[dict], grup_test: set[str], model) -> list[dict]:
    keluar: list[dict] = []
    for r in rows:
        if r.get("aug"):
            continue
        tokens, gold = r["tokens"], r["labels"]
        teks = " ".join(tokens)
        words, tags = model._tag(teks)
        if len(words) != len(tokens) or tags == gold:
            continue
        acuan, duga = span(tokens, gold), span(tokens, tags)
        for jenis in sorted(set(acuan) | set(duga)):
            a, b = acuan.get(jenis, []), duga.get(jenis, [])
            if a == b:
                continue
            keluar.append({
                "teks": teks,
                "entitas": jenis,
                "regex": a,
                "model": b,
                "held_out": r.get("grp") in grup_test,
                "peran_produksi": DIPAKAI_PRODUKSI.get(jenis, "tidak dipakai langsung"),
                "benar": "",
            })
    return keluar


def main() -> None:
    if not tersedia():
        raise SystemExit("Model NER belum ada di models/ner_indobert/. "
                         "Jalankan scripts/train/train_ner.py dulu.")

    _, te_intent = split_group_aware(muat_baris())
    grup_test = {r["grp"] for r in te_intent}

    model = get_ner_model()
    baru = kumpulkan(muat_ner(), grup_test, model)

    lama = {kunci(b): b.get("benar", "") for b in muat_adjudikasi()}
    terisi = 0
    for b in baru:
        jawab = lama.get(kunci(b), "")
        if jawab in PILIHAN:
            b["benar"] = jawab
            terisi += 1

    BERKAS.parent.mkdir(parents=True, exist_ok=True)
    BERKAS.write_text(
        "\n".join(json.dumps(b, ensure_ascii=False) for b in baru) + "\n",
        encoding="utf-8")

    print(f"{len(baru)} ketidaksepakatan ditulis ke "
          f"{BERKAS.relative_to(ROOT)}")
    print(f"sudah berlabel: {terisi}   perlu diisi: {len(baru) - terisi}\n")

    per_jenis: dict[str, int] = {}
    held = 0
    for b in baru:
        per_jenis[b["entitas"]] = per_jenis.get(b["entitas"], 0) + 1
        held += bool(b["held_out"])
    print("Per jenis entitas:")
    for jenis, n in sorted(per_jenis.items(), key=lambda kv: -kv[1]):
        print(f"  {jenis:<16}{n:>4}   {DIPAKAI_PRODUKSI.get(jenis, '-')}")
    print(f"\n{held} di antaranya berada di test set held-out.")
    print(f"Isi kolom \"benar\" dengan: {' | '.join(PILIHAN)}")


if __name__ == "__main__":
    main()
