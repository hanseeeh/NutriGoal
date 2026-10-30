
from __future__ import annotations
from app.core.models import NutritionTarget, Progress, Rekomendasi

EMOJI_MAKAN = "\U0001f37d\ufe0f" 
EMOJI_SEMANGAT = "\U0001f4aa"      
EMOJI_DOA = "\U0001f64f"            
EMOJI_LARI = "\U0001f3c3"           
EMOJI_AIR = "\U0001f4a7"            
EMOJI_PERINGATAN = "\u26a0\ufe0f" 


def _nama_rapi(nama: str) -> str:
    return nama.split(",")[0].strip()

def _kkal(nilai: float) -> str:
    return f"minus {abs(nilai):.0f} kkal" if nilai < 0 else f"{nilai:.0f} kkal"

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

def tawarkan_tambah(nama: str) -> str:
    return (f"Aku belum punya data buat '{nama}'. Mau aku tambahkan? "
            "Kira-kira berapa kkal untuk satu porsinya? Tulis angkanya aja, "
            "atau ketik 'batal' kalau tidak jadi.")

def tambah_batal(nama: str) -> str:
    return f"Oke, '{nama}' tidak jadi aku tambahkan."

def tambah_tak_wajar(nilai: float, minimum: float, maksimum: float) -> str:
    return (f"{nilai:.0f} kkal per porsi kelihatannya tidak masuk akal. "
            f"Coba angka antara {minimum:.0f} dan {maksimum:.0f} ya.")

def tambah_tersimpan(nama: str, kalori: float) -> str:
    return (f"Makasih! '{nama}' ({kalori:.0f} kkal per porsi) aku simpan, "
            "jadi lain kali langsung dikenali.")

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
            f"{_kkal(sisa)} dari target {target:.0f}. (kalau salah, ketik 'batal')")

def lapor_makanan_perkiraan(nama: str, kalori: float, sisa: float,
                            target: float) -> str:
    return (f"Siap, aku catat sebagai {nama} ({kalori:.0f} kkal). Sisa jatah "
            f"{_kkal(sisa)} dari target {target:.0f}. (kalau meleset, ketik 'batal')")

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
                          f"{_kkal(sisa)} dari target {target:.0f}.")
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

def saran_olahraga(nama: str | None, daftar, berat: float) -> str:
    sapa = f"{nama}, " if nama else ""
    baris = [f"{EMOJI_LARI} {sapa}ini perkiraan kalori yang kebakar per jam buat berat {berat:.0f} kg:", ""]
    baris.extend(f"- {n} ±{k:.0f} kkal/jam" for n, _, k in daftar)
    baris.append("")
    baris.append("Pilih yang kamu suka aja. Kalau udah selesai, sebutin jenis dan durasinya ya, nanti aku hitung yang sebenarnya.")
    return "\n".join(baris)

def siapa_kamu() -> str:
    return ("Aku NutriGoal, teman ngobrol buat ngatur makanmu. Aku bisa catat makanan dan olahragamu dari kalimat biasa, hitung sisa jatah kalori harian, dan susun menu seimbang. Semua angkanya dihitung mesin dari basis data, bukan aku karang.")

def bisa_apa() -> str:
    return ("Yang bisa aku bantu: catat makanan (\"abis makan nasi goreng\"), catat olahraga (\"jogging 30 menit\"), cek sisa jatah kalori, minta menu sehari atau satu waktu makan aja, dan ganti komponen menunya kalau ada yang kamu nggak suka.")

def siapa_saya(profil) -> str:
    if not profil or not profil.nama:
        return "Aku belum tahu nama kamu. Lengkapi dulu data dirimu lewat form ya."
    bagian = [f"Kamu {profil.nama}"]
    if profil.umur:
        bagian.append(f"{profil.umur} tahun")
    if profil.tinggi and profil.berat:
        bagian.append(f"{profil.tinggi:.0f} cm, {profil.berat:.0f} kg")
    inti = ", ".join(bagian)
    if profil.target_berat:
        inti += f", dengan target {profil.target_berat:.0f} kg"
    return f"{inti}. Itu yang kamu isi di form profil."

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
    return (f"{nama} bakar {kalori:.0f} kkal. Tapi asupan bersihmu {_kkal(net)}, "
            f"di bawah kebutuhan dasar {bmr:.0f} kkal. "
            f"Jangan olahraga berlebihan ya, mending makan lebih banyak & seimbang dulu {EMOJI_DOA}")

def olahraga_tanpa_sisa(nama: str, kalori: float) -> str:
    return (f"Mantap, {nama} bakar {kalori:.0f} kkal! "
            "Lengkapi profilmu ya biar bisa hitung sisa jatah.")

def olahraga_lapor(nama: str, kalori: float, net: float, sisa: float, target: float) -> str:
    return (f"Mantap, {nama} bakar {kalori:.0f} kkal! Asupan bersihmu jadi {_kkal(net)}, "
            f"sisa jatah {_kkal(sisa)} dari target {target:.0f}.")

def status_kalori(makan: float, olahraga: float, net: float, sisa: float, target: float) -> str:
    return (f"Hari ini: makan {makan:.0f} kkal, olahraga −{olahraga:.0f} kkal → "
            f"bersih {_kkal(net)}. Sisa jatah {_kkal(sisa)} dari target {target:.0f} kkal.")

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
    daftar = ", ".join(f"{_nama_rapi(r.makanan.nama)} ({r.makanan.kalori:.0f} kkal)"
                       for r in rek)
    return f"Rekomendasi menu buat kamu: {daftar}."

def mealplan_belum_lengkap() -> str:
    return "Yuk lengkapi dulu data dirimu ya, biar aku bisa susun menunya."

def mealplan_gagal() -> str:
    return "Maaf, aku belum bisa menyusun menu seimbang dari data yang ada."

def _baris_slot(s) -> list[str]:
    baris = [f"{s.nama} (±{s.total_kalori:.0f} kkal)"]
    baris.extend(f"- {it.nama} {it.gram:.0f} g ({it.kalori:.0f} kkal)" for it in s.items)
    return baris

def mealplan_slot(slot, mp) -> str:
    baris = [f"{EMOJI_MAKAN} Menu {slot.nama.lower()}mu (±{slot.total_kalori:.0f} kkal "
             f"dari jatah {slot.target_kalori:.0f} kkal):", ""]
    baris.extend(f"- {it.nama} {it.gram:.0f} g ({it.kalori:.0f} kkal)" for it in slot.items)
    baris.append("")
    baris.append(f"Total menu harianmu ±{mp.total_kalori:.0f} kkal dari target "
                 f"{mp.target_kalori:.0f} kkal.")
    return "\n".join(baris)

def ikut_menu_slot_mana(slot: list[str]) -> str:
    return (f"Waktu makan yang mana? Pilihannya: {', '.join(slot)}. "
            "Sebutin satu ya, biar aku catat isinya.")

def ikut_menu_sudah(nama_slot: str) -> str:
    return (f"{nama_slot} sudah aku catat dari menu tadi, jadi tidak aku "
            "hitung dua kali. Kalau mau dihapus, ketik 'batal'.")

def ikut_menu(nama_slot: str, items, total: float, sisa: float | None,
              target: float | None) -> str:
    rinci = ", ".join(f"{it.nama} {it.gram:.0f} g ({it.kalori:.0f} kkal)" for it in items)
    inti = f"Oke, {nama_slot.lower()} sesuai menu aku catat: {rinci}. Total {total:.0f} kkal."
    if sisa is None or target is None:
        return inti
    return f"{inti} Sisa jatah {_kkal(sisa)} dari target {target:.0f}."

def mealplan(mp) -> str:
    baris = [f"{EMOJI_MAKAN} Menu seimbang harianmu (±{mp.total_kalori:.0f} kkal dari target "
             f"{mp.target_kalori:.0f} kkal):"]
    for s in mp.slots:
        baris.append("")
        baris.extend(_baris_slot(s))
    baris.append("")
    baris.append(f"Jangan lupa minum air minimal 8 gelas ya! {EMOJI_AIR} "
                 "Boleh makan yang ini atau menu lain—nanti tinggal lapor aja.")
    return "\n".join(baris)

LABEL_KATEGORI = {
    "pokok": "makanan pokok", "protein_hewani": "protein hewani",
    "protein_nabati": "protein nabati", "sayur": "sayur", "buah": "buah",
}

LABEL_PERAN = {
    "pokok": "makanan pokok", "protein_hewani": "protein",
    "protein_nabati": "protein", "sayur": "sayur", "buah": "buah",
}

def ganti_slot_mana(pilihan: list[tuple[str, str]]) -> str:
    rinci = "; ".join(f"{slot} ({item})" for slot, item in pilihan)
    return f"Yang mana yang mau diganti? {rinci}."

def ganti_bukan_di_menu(nama: str, semua: list[str]) -> str:
    return (f"{nama} tidak ada di menumu sekarang. Yang ada: {', '.join(semua)}. "
            "Sebutin yang mana yang mau diganti ya.")

def ganti_beda_kategori(lama: str, kat_lama: str, baru: str, kat_baru: str,
                        opsi: list[str]) -> str:
    return (f"{baru} itu {LABEL_KATEGORI[kat_baru]}, sedangkan {lama} mengisi peran "
            f"{LABEL_PERAN[kat_lama]} di waktu makan itu. Kalau ditukar, komposisi "
            f"seimbangnya hilang. Pilihan {LABEL_PERAN[kat_lama]} lain: "
            f"{', '.join(opsi)}.")

def ganti_pengganti_asing(nama: str, opsi: list[str]) -> str:
    return (f"Aku belum punya '{nama}' sebagai pilihan menu sehat. "
            f"Yang ada: {', '.join(opsi)}.")

def ganti_tak_ada_pengganti(nama: str) -> str:
    return f"Waduh, aku belum punya pengganti lain untuk {nama}."

def ganti_berhasil(lama: str, baru: str, slot, mp) -> str:
    baris = [f"Oke, {lama} di {slot.nama.lower()} aku ganti jadi {baru}.", ""]
    baris.extend(_baris_slot(slot))
    baris.append("")
    baris.append(f"Total harian jadi ±{mp.total_kalori:.0f} kkal dari target "
                 f"{mp.target_kalori:.0f} kkal.")
    return "\n".join(baris)

def ganti_menu_belum_ada() -> str:
    return ("Kalau mau ganti salah satu komponen menu, aku perlu menunya tampil dulu "
            "ya. Minta menunya lagi, baru sebutin mana yang mau diganti.")

def pesan_kosong() -> str:
    return ("Pesannya kosong nih. Coba tulis makanan yang kamu makan, olahraganya, "
            "atau tanya sisa jatah kalorimu ya.")

def ubah_profil_via_form() -> str:
    return ("Data dirimu diubah lewat form profil ya, bukan dari chat, biar semua "
            "perhitungannya ikut diperbarui. Ini angkamu yang sekarang:")

def luar_cakupan() -> str:
    return ("Soal kondisi medis, obat, dan suplemen itu di luar yang boleh aku bantu "
            "ya, itu wilayah dokter atau ahli gizi. Aku bisa bantu catat makanan, "
            "hitung kalori, dan susun menu seimbang.")

def laju_tak_aman(kg: float, laju: float, batas: float) -> str:
    return (f"Turun {kg:.0f} kg secepat itu berarti sekitar {laju:.1f} kg per minggu, "
            f"di atas batas aman {batas:.1f} kg per minggu. Aku tidak menyusun rencana "
            "ke situ ya. Kalau memang mau sedrastis itu, bicarakan dulu dengan dokter "
            "atau ahli gizi.")

def porsi_tanpa_catatan() -> str:
    return "Porsi untuk makanan yang mana? Sebutin nama makanannya ya."
