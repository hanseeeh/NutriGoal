"""Evaluasi NLU intent: baseline (pattern-matching) vs IndoBERT fine-tuned.

Test set = split sama seperti training (seed 42, stratified) -> held-out untuk
IndoBERT, adil untuk baseline. Metrik: akurasi + macro-F1 + classification
report, masing-masing disertai selang kepercayaan karena test set-nya kecil.

Jalankan: python scripts/eval/eval_nlu.py
Tambahan : --ganggu  uji ketahanan terhadap ejaan tak rapi
           --uji BERKAS  test set dari luar, mis. ujaran nyata peserta"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from sklearn.metrics import accuracy_score, classification_report, f1_score

from scripts.shared.gangguan import GANGGUAN
from scripts.shared.split_dataset import muat_baris, split_group_aware
from scripts.shared.statistik import selang, tumpang_tindih
from app.nlu.intent import klasifikasi_intent
from app.nlu.intent_model import get_intent_model, tersedia

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/nlu/dataset.jsonl"
SEED, TEST_SIZE = 42, 0.2


def _muat_uji_luar(jalur: Path) -> list[dict]:
    """Test set dari luar dipakai UTUH, tanpa split: berkasnya memang sudah
    berisi ujaran nyata peserta yang tak pernah ikut melatih model."""
    with open(jalur, encoding="utf-8") as f:
        baris = [json.loads(b) for b in f if b.strip()]
    terlabel = [r for r in baris if r.get("intent")]
    if not terlabel:
        raise SystemExit(
            f"{jalur} belum punya label. Isi kolom \"intent\" tiap baris dulu "
            f"(lihat scripts/ops/ops_export_utterances.py).")
    kosong = len(baris) - len(terlabel)
    if kosong:
        print(f"CATATAN: {kosong} baris belum berlabel, dilewati.\n")
    return terlabel


def _nilai(y_benar: list[str], y_duga: list[str], labels: list[str]) -> tuple:
    benar = sum(1 for a, b in zip(y_benar, y_duga) if a == b)
    return (accuracy_score(y_benar, y_duga),
            f1_score(y_benar, y_duga, labels=labels, average="macro",
                     zero_division=0),
            benar)


def _laporkan(nilai_base: tuple, nilai_bert: tuple, n: int) -> None:
    acc_b, f1_b, benar_b = nilai_base
    acc_i, f1_i, benar_i = nilai_bert
    print("=== PERBANDINGAN INTENT ===")
    print(f"{'Metode':<22}{'Akurasi':>9}{'Macro-F1':>10}{'Benar':>9}"
          f"   {'Selang kepercayaan':<24}")
    print("-" * 74)
    print(f"{'Pattern-matching':<22}{acc_b:>9.3f}{f1_b:>10.3f}"
          f"{f'{benar_b}/{n}':>9}   {selang(benar_b, n)}")
    print(f"{'IndoBERT (fine-tune)':<22}{acc_i:>9.3f}{f1_i:>10.3f}"
          f"{f'{benar_i}/{n}':>9}   {selang(benar_i, n)}")
    print(f"\nSelisih akurasi: +{acc_i - acc_b:.3f} "
          f"({(acc_i - acc_b) * 100:.1f} poin)")

    lo = selang(benar_i, n)
    if benar_i == n:
        print(f"Akurasi {acc_i:.3f} pada n={n} berarti \"minimal "
              f"{lo.split('[')[1].split('%')[0]}%\", bukan tanpa kesalahan:")
        print("sampel sebesar ini tidak bisa membedakan model sempurna dari")
        print("model yang salah satu dari dua puluh kali.")
    if tumpang_tindih(benar_b, n, benar_i, n):
        print("Selang kedua metode BERTUMPANG-TINDIH: selisih di atas belum")
        print("bisa dipisahkan dari keragaman akibat test set yang kecil.")
    else:
        print("Selang kedua metode TIDAK bertumpang-tindih: selisih di atas")
        print("tidak bisa dijelaskan oleh kecilnya test set.")
    print()


def _uji_ketahanan(x_te: list[str], y_te: list[str], labels: list[str],
                   model) -> None:
    """Akurasi kedua metode pada kalimat uji yang sama tapi diganggu.

    Ini yang membuat pernyataan "test set internal terlalu mudah" jadi
    terukur: penurunan akurasinya adalah ukuran kemudahan itu.
    """
    print("=== UJI KETAHANAN TERHADAP EJAAN TAK RAPI ===")
    print(f"{len(x_te)} kalimat held-out yang sama, satu jenis gangguan "
          f"tiap baris.")
    print("Gangguan dipilih yang tidak mengubah maksud, jadi labelnya "
          "tetap sah.\n")
    print(f"{'Gangguan':<16}{'regex':>8}{'IndoBERT':>10}   contoh")
    print("-" * 74)
    for nama, fn in [("(asli)", lambda t: t)] + list(GANGGUAN.items()):
        x = [fn(t) for t in x_te]
        acc_b = accuracy_score(y_te, [klasifikasi_intent(t).value for t in x])
        acc_i = accuracy_score(y_te, [model.klasifikasi(t).value for t in x])
        print(f"{nama:<16}{acc_b:>8.3f}{acc_i:>10.3f}   {x[0][:34]}")
    print("\nPenurunan di kolom IndoBERT adalah ukuran seberapa banyak akurasi")
    print("di test set asli bergantung pada ejaan yang rapi.")
    print()


def main() -> None:
    p = argparse.ArgumentParser(description="Evaluasi klasifikasi intent.")
    p.add_argument("--uji", help="test set dari luar (mis. ujaran nyata "
                                 "peserta); dipakai utuh tanpa split")
    p.add_argument("--ganggu", action="store_true",
                   help="uji ketahanan terhadap ejaan tak rapi")
    a = p.parse_args()

    rows = muat_baris(DATA)
    labels = sorted({r["intent"] for r in rows})

    if a.uji:
        te = _muat_uji_luar(Path(a.uji))
        x_te, y_te = [r["text"] for r in te], [r["intent"] for r in te]
        labels = sorted(set(labels) | set(y_te))
        print(f"Test set LUAR: {len(x_te)} ujaran dari {a.uji}")
        print("Dipakai utuh; tak satu pun ikut melatih model.\n")
    else:
        tr, te = split_group_aware(rows, SEED, TEST_SIZE)
        x_te, y_te = [r["text"] for r in te], [r["intent"] for r in te]
        print(f"Test set: {len(x_te)} kalimat asli held-out ({len(labels)} intent) "
              f"| train: {len(tr)} baris\n")

    nilai_base = _nilai(y_te, [klasifikasi_intent(t).value for t in x_te], labels)

    if not tersedia():
        print("Model IndoBERT belum ada (jalankan train_intent.py). Hanya baseline dilaporkan.")
        print(f"Baseline  -> akurasi {nilai_base[0]:.3f} | macro-F1 "
              f"{nilai_base[1]:.3f} | {selang(nilai_base[2], len(x_te))}")
        return
    m = get_intent_model()
    pred_bert = [m.klasifikasi(t).value for t in x_te]
    nilai_bert = _nilai(y_te, pred_bert, labels)

    _laporkan(nilai_base, nilai_bert, len(x_te))

    print("=== Detail IndoBERT (per intent) ===")
    print(classification_report(y_te, pred_bert, labels=labels, zero_division=0))

    if a.ganggu:
        _uji_ketahanan(x_te, y_te, labels, m)


if __name__ == "__main__":
    main()
