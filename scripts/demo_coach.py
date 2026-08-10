"""Demo chat NutriGoal di terminal. Jalankan: python scripts\\demo_coach.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

from app.core.models import Aktivitas, Gender, ProfilPengguna
from app.food_matcher.matcher import FoodMatcher
from app.orchestrator.session import Sesi


def _tanya(teks: str) -> str:
    return input(f"{teks}: ").strip()


def _tanya_pilihan(teks: str, pilihan: dict):
    while True:
        j = input(f"{teks} ({'/'.join(pilihan)}): ").strip().lower()
        if j in pilihan:
            return pilihan[j]
        print("  -> pilihan tidak dikenali.")


def _tanya_angka(teks: str) -> float:
    while True:
        try:
            return float(input(f"{teks}: ").strip().replace(",", "."))
        except ValueError:
            print("  -> masukkan angka.")


def isi_profil() -> ProfilPengguna:
    print("\n--- LANGKAH 1: DATA DIRI ---")
    nama = _tanya("Nama panggilan")
    gender = _tanya_pilihan("Jenis kelamin", {"pria": Gender.PRIA, "wanita": Gender.WANITA})
    umur = int(_tanya_angka("Umur (tahun)"))
    tinggi = _tanya_angka("Tinggi (cm)")
    berat = _tanya_angka("Berat sekarang (kg)")
    alergi = [a.strip().lower() for a in _tanya("Alergi (pisah koma, kosongkan bila tidak ada)").split(",") if a.strip()]
    aktivitas = _tanya_pilihan("Aktivitas harian",
                               {"ringan": Aktivitas.RINGAN, "sedang": Aktivitas.SEDANG, "berat": Aktivitas.BERAT})
    print("\n--- LANGKAH 2: TARGET ---")
    target_berat = _tanya_angka("Target berat badan (kg)")
    return ProfilPengguna(nama=nama, gender=gender, umur=umur, tinggi=tinggi,
                          berat=berat, target_berat=target_berat, aktivitas=aktivitas, alergi=alergi)


def main() -> None:
    print("=" * 60)
    print("  NutriGoal - Demo Chat Coach")
    print("=" * 60)
    print("\nMemuat model semantic search... (sebentar)")
    sesi = Sesi(FoodMatcher(), pakai_llm=True)

    sesi.set_profil(isi_profil())
    print("\n" + "=" * 60)
    for pesan in sesi.sambutan():
        print(f"coach> {pesan}\n")

    print("-" * 60)
    print("Ketik makananmu, 'tutup' untuk progress, 'selesai' untuk berhenti.\n")
    while True:
        teks = input("kamu > ").strip()
        low = teks.lower()
        if low in {"selesai", "exit", "quit", ""}:
            break
        print(f"coach> {sesi.tutup_hari() if low == 'tutup' else sesi.pesan(teks)}\n")

    print("\nSampai jumpa! Tetap semangat 💪")


if __name__ == "__main__":
    main()
