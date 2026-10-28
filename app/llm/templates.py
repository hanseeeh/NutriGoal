
from __future__ import annotations
from app.core.models import NutritionTarget, Progress, Rekomendasi

EMOJI_MAKAN = "\U0001f37d\ufe0f" 
EMOJI_SEMANGAT = "\U0001f4aa"      
EMOJI_DOA = "\U0001f64f"            
EMOJI_LARI = "\U0001f3c3"           
EMOJI_AIR = "\U0001f4a7"            
EMOJI_PERINGATAN = "\u26a0\ufe0f" 


def butuh_data() -> str:
    return "Aku masih butuh data dirimu dulu ya sebelum bisa mulai."

def ajakan_mulai() -> str:
    return f"Silakan mulai laporkan makanan yang sudah kamu makan hari ini ya! {EMOJI_MAKAN}"

def motivasi() -> str:
    return f"Aku di sini buat dukung kamu ya. Tetap semangat! {EMOJI_SEMANGAT}"

def tidak_paham() -> str:
    return "Hmm, aku belum paham. Bisa ulangi dengan kalimat lain?"

def lengkapi_via_form() -> str:
    return "Yuk lengkapi dulu data dirimu lewat form ya."

def rujuk_dokter(alasan: str) -> str:
    return (f"Maaf ya, karena {alasan}, kebutuhan gizimu sebaiknya direncanakan bersama "
            "dokter atau ahli gizi — bukan lewat perhitungan otomatis. Aku tetap siap "
            f"nemenin & kasih semangat kok {EMOJI_DOA}")

def guardrail(alasan: str, batas_bawah: float, batas_atas: float) -> str:
    return (f"Hati-hati ya, {alasan} Coba tahan di rentang "
            f"{batas_bawah:.0f}-{batas_atas:.0f} kkal.")

def makanan_tidak_ketemu(query: str) -> str:
    return f"Waduh, aku belum punya data buat '{query}'. Coba nama lain ya."

def makanan_ambigu(klarifikasi: str, opsi: list[str]) -> str:
    return f"{klarifikasi} (pilihan: {', '.join(opsi)})"

def cek_kalori(nama: str, kalori: float) -> str:
    return f"{nama} sekitar {kalori:.0f} kkal ya."

def konfirmasi(nama: str, kalori: float) -> str:
    return (f"Hmm, maksudmu '{nama}' (~{kalori:.0f} kkal)? "
            "Ketik 'ya' kalau betul, atau sebutin nama yang lebih tepat.")

def lapor_makanan_tanpa_target(nama: str, kalori: float) -> str:
    return f"Oke, {nama} {kalori:.0f} kkal aku catat. Lengkapi profilmu ya."

def lapor_makanan(nama: str, kalori: float, sisa: float, target: float) -> str:
    return (f"{nama} {kalori:.0f} kkal dicatat. Sisa jatah "
            f"{sisa:.0f} kkal dari target {target:.0f}. (kalau salah, ketik 'batal')")

def undo(nama: str, kalori: float, sisa: float | None) -> str:
    if sisa is None:
        return f"Oke, '{nama}' ({kalori:.0f} kkal) aku hapus."
    return (f"Oke, '{nama}' ({kalori:.0f} kkal) aku hapus. "
            f"Sisa jatah balik ke {sisa:.0f} kkal.")

def multi_kosong() -> str:
    return "Hmm, aku belum nemu makanannya. Coba sebut satu-satu ya."

def multi_makanan(rincian: str, total: float, sisa: float | None,
                  target: float | None, gagal: list[str],
                  perlu_pastikan: list[tuple[str, list[str]]] | None = None) -> str:
    bagian = []
    if rincian:
        if sisa is not None and target is not None:
            bagian.append(f"Dicatat: {rincian}. Total {total:.0f} kkal. Sisa jatah "
                          f"{sisa:.0f} kkal dari target {target:.0f}.")
        else:
            bagian.append(f"{rincian}. Total sekitar {total:.0f} kkal.")
    if perlu_pastikan:
        rinci = "; ".join(f"{nama} (maksudmu {' / '.join(opsi)}?)"
                          for nama, opsi in perlu_pastikan)
        bagian.append(f"Belum aku catat karena perlu dipastikan dulu: {rinci}. "
                      "Sebutin satu-satu ya.")
    if gagal:
        bagian.append(f"(Belum nemu: {', '.join(gagal)}.)")
    return " ".join(bagian)

def olahraga_minta_jenis() -> str:
    return f"Olahraga apa nih? Sebutin jenis dan durasinya ya, contoh: 'lari 30 menit'. {EMOJI_LARI}"

def olahraga_minta_durasi(nama: str) -> str:
    return f"Oke, {nama}! Berapa lama olahraganya? Contoh: '{nama} 30 menit'."

def olahraga_minta_varian(nama: str, opsi: list[str]) -> str:
    return (f"{nama.capitalize()} yang seperti apa nih? Pilihannya: {', '.join(opsi)}. "
            "Soalnya kalorinya beda jauh.")

def olahraga_tidak_ketemu(query: str) -> str:
    return f"Waduh, aku belum punya data MET buat '{query}'. Coba sebut olahraga lain ya."

def olahraga_tanpa_berat(nama: str) -> str:
    return f"Oke, {nama} aku catat. Lengkapi berat badanmu dulu ya biar bisa hitung kalorinya."

def olahraga_peringatan(nama: str, kalori: float, net: float, bmr: float) -> str:
    return (f"{nama} bakar {kalori:.0f} kkal. Tapi asupan bersihmu tinggal {net:.0f} kkal, "
            f"di bawah kebutuhan dasar {bmr:.0f} kkal. "
            f"Jangan olahraga berlebihan ya, mending makan lebih banyak & seimbang dulu {EMOJI_DOA}")

def olahraga_tanpa_sisa(nama: str, kalori: float) -> str:
    return (f"Mantap, {nama} bakar {kalori:.0f} kkal! "
            "Lengkapi profilmu ya biar bisa hitung sisa jatah.")

def olahraga_lapor(nama: str, kalori: float, net: float, sisa: float, target: float) -> str:
    return (f"Mantap, {nama} bakar {kalori:.0f} kkal! Asupan bersihmu jadi {net:.0f} kkal, "
            f"sisa jatah {sisa:.0f} kkal dari target {target:.0f}.")

def status_kalori(makan: float, olahraga: float, net: float, sisa: float, target: float) -> str:
    return (f"Hari ini: makan {makan:.0f} kkal, olahraga −{olahraga:.0f} kkal → "
            f"bersih {net:.0f} kkal. Sisa jatah {sisa:.0f} kkal dari target {target:.0f} kkal.")

def progress_belum_lengkap() -> str:
    return "Aku belum bisa hitung; lengkapi profil & target beratmu ya."

def dengan_peringatan(peringatan: str, pesan: str) -> str:
    return f"{EMOJI_PERINGATAN} {peringatan}\n\n{pesan}"

def progress(p: Progress) -> str:
    return (f"Progress berat kamu {p.persen:.0f}%. Estimasi sekarang "
            f"{p.berat_estimasi_sekarang:.1f} kg dari awal {p.berat_awal:.1f} kg "
            f"menuju {p.target_berat:.1f} kg (sisa {p.sisa_kg:.1f} kg).")

def onboarding(nama: str | None, t: NutritionTarget, est) -> str:
    nama = nama or "kamu"
    dasar = (f"Halo {nama}! Kebutuhan normalmu sekitar {t.tdee:.0f} kkal/hari. "
             f"Untuk {t.goal.value}, targetmu jadi {t.target_kalori:.0f} kkal/hari "
             f"(protein {t.protein_g:.0f}g, lemak {t.lemak_g:.0f}g, karbo {t.karbo_g:.0f}g).")
    if est and est.minggu:
        dasar += (f" Perkiraan {est.minggu:.0f} minggu untuk {est.selisih_kg:.1f} kg "
                  f"({est.laju_kg_per_minggu:.2f} kg/minggu).")
    return dasar

def target_tak_aman() -> str:
    return ("Catatan: target beratmu masuk kategori kurang sehat, jadi aku tidak "
            "menyusun rencana ke angka itu. Target kalorimu dihitung dari berat "
            "sekarang saja. Kalau memang ingin ke sana, bicarakan dulu dengan "
            "dokter atau ahli gizi ya.")

def rekomendasi_kosong() -> str:
    return "Maaf, aku belum nemu menu yang cocok & aman dari alergimu."

def rekomendasi(rek: list[Rekomendasi]) -> str:
    daftar = ", ".join(f"{r.makanan.nama} ({r.makanan.kalori:.0f} kkal)" for r in rek)
    return f"Rekomendasi menu buat kamu: {daftar}."

def mealplan_belum_lengkap() -> str:
    return "Yuk lengkapi dulu data dirimu ya, biar aku bisa susun menunya."

def mealplan_gagal() -> str:
    return "Maaf, aku belum bisa menyusun menu seimbang dari data yang ada."

def mealplan(mp) -> str:
    baris = [f"{EMOJI_MAKAN} Menu seimbang harianmu (±{mp.total_kalori:.0f} kkal dari target "
             f"{mp.target_kalori:.0f} kkal):"]
    for s in mp.slots:
        baris.append("")
        baris.append(f"{s.nama} (±{s.total_kalori:.0f} kkal)")
        baris.extend(f"- {it.nama} {it.gram:.0f} g ({it.kalori:.0f} kkal)" for it in s.items)
    baris.append("")
    baris.append(f"Jangan lupa minum air minimal 8 gelas ya! {EMOJI_AIR} "
                 "Boleh makan yang ini atau menu lain—nanti tinggal lapor aja.")
    return "\n".join(baris)
