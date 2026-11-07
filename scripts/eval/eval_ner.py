# Eval NER (Named Entity Recognition)

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from seqeval.metrics import classification_report, f1_score, precision_score, recall_score
from seqeval.metrics.sequence_labeling import get_entities

from scripts.shared.split_dataset import muat_baris, split_group_aware
from scripts.shared.statistik import selang
from scripts.eval.adjudikasi_ner import PILIHAN, muat_adjudikasi
from app.nlu.entity import cari_durasi_jam, ekstrak_makanan, ekstrak_olahraga
from app.nlu.ner_model import get_ner_model, tersedia
from app.nlu.nlu import _kata_isian

ROOT = Path(__file__).resolve().parents[2]
DATA_NER = ROOT / "data/nlu/ner_dataset.jsonl"
OUT_BEDA = ROOT / "data/nlu/ner_beda_dengan_regex.txt"

def hitung_span(y_true: list[list[str]], y_pred: list[list[str]]) -> tuple[int, int, int]:
    acuan: set[tuple[int, str, int, int]] = set()
    tebakan: set[tuple[int, str, int, int]] = set()
    for i, (gold, tags) in enumerate(zip(y_true, y_pred)):
        for jenis, awal, akhir in get_entities([gold]):
            acuan.add((i, jenis, awal, akhir))
        for jenis, awal, akhir in get_entities([tags]):
            tebakan.add((i, jenis, awal, akhir))
    return len(acuan & tebakan), len(tebakan), len(acuan)


def muat_ner() -> list[dict]:
    if not DATA_NER.exists():
        raise SystemExit(f"File tak ada: {DATA_NER}")
    return [json.loads(l) for l in DATA_NER.read_text(encoding="utf-8").splitlines() if l.strip()]

def main() -> None:
    if not tersedia():
        raise SystemExit("Model NER belum ada di models/ner_indobert/. "
                         "Jalankan scripts/train/train_ner.py dulu.")

    intent_rows = muat_baris()
    _, te_intent = split_group_aware(intent_rows)
    grup_test = {r["grp"] for r in te_intent}

    ner_rows = muat_ner()
    test = [r for r in ner_rows if r.get("grp") in grup_test and not r.get("aug")]
    print(f"Test set: {len(test)} kalimat asli held-out (bebas leakage)\n")

    model = get_ner_model()
    y_true: list[list[str]] = []
    y_pred: list[list[str]] = []
    lewat = 0

    for r in test:
        tokens, gold = r["tokens"], r["labels"]
        words, tags = model._tag(" ".join(tokens))
        if len(words) != len(tokens):
            lewat += 1
            continue
        y_true.append(gold)
        y_pred.append(tags)

    if not y_true:
        raise SystemExit("Tidak ada kalimat yang bisa dievaluasi.")

    tp, n_tebak, n_acuan = hitung_span(y_true, y_pred)

    print("=== HASIL NER (tingkat span) ===")
    print(f"Precision : {precision_score(y_true, y_pred):.3f}   "
          f"{tp}/{n_tebak} span tebakan   {selang(tp, n_tebak)}")
    print(f"Recall    : {recall_score(y_true, y_pred):.3f}   "
          f"{tp}/{n_acuan} span acuan     {selang(tp, n_acuan)}")
    print(f"F1-score  : {f1_score(y_true, y_pred):.3f}   "
          "(rata-rata harmonik, bukan proporsi; selangnya butuh bootstrap)")
    print("Selang di atas memakai satuan span, bukan kalimat. Beberapa span")
    print("berasal dari kalimat yang sama, jadi asumsi saling bebas tidak")
    print("sepenuhnya terpenuhi dan selang sebenarnya bisa sedikit lebih lebar.")
    if lewat:
        print(f"(dilewati karena tokenisasi tak sejajar: {lewat} kalimat)")

    print("\n=== Detail per entitas ===")
    print(classification_report(y_true, y_pred, digits=3, zero_division=0))

    print("CATATAN KEABSAHAN: label acuan dibuat weak supervision (regex),")
    print("bukan anotasi manusia. Angka di atas = tingkat KESESUAIAN IndoBERT")
    print("terhadap ekstraktor regex, BUKAN ketepatan NER. Jangan dilaporkan")
    print("sebagai akurasi NER tanpa anotasi manusia.")

    tulis_beda(test, model)
    lapor_peran_produksi(test, model)
    lapor_adjudikasi(test, model)

def _span(tokens: list[str], labels: list[str]) -> dict[str, list[str]]:
    hasil: dict[str, list[str]] = {}
    nama = None
    buf: list[str] = []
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

def tulis_beda(test: list[dict], model) -> None:
    baris = []
    for r in test:
        tokens, gold = r["tokens"], r["labels"]
        words, tags = model._tag(" ".join(tokens))
        if len(words) != len(tokens) or tags == gold:
            continue
        beda = [f"{t} (regex {a} / model {b})"
                for t, a, b in zip(tokens, gold, tags) if a != b]
        baris.append(" ".join(tokens))
        baris.append(f"  regex : {_span(tokens, gold)}")
        baris.append(f"  model : {_span(tokens, tags)}")
        baris.append(f"  token : {'; '.join(beda)}")
        baris.append("")
    OUT_BEDA.parent.mkdir(parents=True, exist_ok=True)
    OUT_BEDA.write_text(
        f"{len(baris) // 5} kalimat berbeda dari {len(test)} kalimat uji.\n\n"
        + "\n".join(baris), encoding="utf-8")
    print(f"\n=== KALIMAT YANG BERBEDA ===")
    print(f"{len(baris) // 5} dari {len(test)} kalimat uji ditulis ke")
    print(f"{OUT_BEDA.relative_to(ROOT)} untuk diperiksa mata.")


def lapor_peran_produksi(test: list[dict], model) -> None:

    sama = dipakai_parser = hanya_model = 0
    for r in test:
        teks = " ".join(r["tokens"])
        acuan = _span(r["tokens"], r["labels"])
        ent = model.prediksi(teks)
        pasangan = []
        if "FOOD" in acuan:
            pasangan.append((ent.makanan, ekstrak_makanan(teks)))
        if "ACTIVITY" in acuan:
            pasangan.append((ent.olahraga, ekstrak_olahraga(teks)))
        if "DURATION" in acuan:
            pasangan.append((ent.durasi_jam, cari_durasi_jam(teks)))
        for dari_model, dari_parser in pasangan:
            if dari_parser is None:
                if dari_model is not None:
                    hanya_model += 1
                continue
            if dari_model is None or str(dari_model) != str(dari_parser) or (
                    isinstance(dari_model, str) and _kata_isian(dari_model)):
                dipakai_parser += 1
            else:
                sama += 1

    total = sama + dipakai_parser + hanya_model
    print("\n=== PERAN NER DI JALUR PRODUKSI ===")
    print("Hanya entitas yang memang disebut kalimatnya menurut label acuan:")
    print(f"nama makanan / nama olahraga / durasi -> {total} perbandingan")
    if not total:
        return
    print(f"  model sama dengan parser : {sama:4}  ({sama / total * 100:.1f}%)")
    print(f"  parser yang dipakai      : {dipakai_parser:4}  "
          f"({dipakai_parser / total * 100:.1f}%)  <- model diabaikan di sini")
    print(f"  hanya model yang punya   : {hanya_model:4}  "
          f"({hanya_model / total * 100:.1f}%)  <- sumbangan asli NER")
    print("Tanpa anotasi manusia, baris kedua bukan berarti model salah;")
    print("artinya keputusan akhir tidak bergantung padanya.")


def lapor_adjudikasi(test: list[dict], model) -> None:
    """Ketepatan model DAN ketepatan regex, dari penilaian manusia.

    Hanya kalimat yang keduanya berbeda yang perlu dinilai orang; sisanya
    dianggap benar karena model dan regex sepakat. Asumsi itu harus disebut
    saat melaporkan angkanya, karena ia belum diverifikasi.
    """
    adj = [b for b in muat_adjudikasi()
           if b.get("held_out") and b.get("benar") in PILIHAN]
    print()
    print("=== KETEPATAN SETELAH ADJUDIKASI MANUSIA ===")
    if not adj:
        print("Belum ada baris berlabel. Jalankan scripts/eval/adjudikasi_ner.py,")
        print("lalu isi kolom \"benar\" pada data/nlu/adjudikasi_ner.jsonl.")
        return

    sepakat: dict[str, int] = {}
    for r in test:
        tokens = r["tokens"]
        words, tags = model._tag(" ".join(tokens))
        if len(words) != len(tokens):
            continue
        acuan, duga = _span(tokens, r["labels"]), _span(tokens, tags)
        for jenis in set(acuan) | set(duga):
            if acuan.get(jenis, []) == duga.get(jenis, []):
                sepakat[jenis] = sepakat.get(jenis, 0) + 1

    beda: dict[str, dict[str, int]] = {}
    for b in adj:
        beda.setdefault(b["entitas"], {}).setdefault(b["benar"], 0)
        beda[b["entitas"]][b["benar"]] += 1

    jenis_semua = sorted(set(sepakat) | set(beda))
    print(f"{'Entitas':<16}{'sepakat':>9}{'beda':>6}"
          f"{'model benar':>13}{'regex benar':>13}")
    print("-" * 74)
    t_sepakat = t_model = t_regex = t_beda = 0
    for jenis in jenis_semua:
        s_ = sepakat.get(jenis, 0)
        d = beda.get(jenis, {})
        n_beda = sum(d.values())
        dua = d.get("dua-duanya_benar", 0)
        m = d.get("model", 0) + dua
        g = d.get("regex", 0) + dua
        t_sepakat += s_
        t_beda += n_beda
        t_model += m
        t_regex += g
        print(f"{jenis:<16}{s_:>9}{n_beda:>6}{m:>13}{g:>13}")

    total = t_sepakat + t_beda
    if not total:
        return
    km, kg = t_sepakat + t_model, t_sepakat + t_regex
    print("-" * 74)
    print(f"{'TOTAL':<16}{t_sepakat:>9}{t_beda:>6}{t_model:>13}{t_regex:>13}")
    print()
    print(f"Ketepatan NER   : {km}/{total} = {km / total * 100:.1f}%  "
          f"{selang(km, total)}")
    print(f"Ketepatan regex : {kg}/{total} = {kg / total * 100:.1f}%  "
          f"{selang(kg, total)}")
    print()
    print("Satuan hitungnya pasangan (kalimat, jenis entitas), dan "
          f"{t_sepakat} pasangan")
    print("yang keduanya sepakat dianggap benar tanpa diperiksa manusia.")
    print("Baris berlabel dua-duanya_benar dihitung benar untuk keduanya;")
    print("dua-duanya_salah tidak dihitung benar untuk satu pun.")
    print("Angka ini menggantikan F1 kesesuaian di atas sebagai ketepatan,")
    print("sebatas asumsi tersebut.")


if __name__ == "__main__":
    main()
