from __future__ import annotations
from app.core.models import EstimasiWaktu, Goal, NutritionTarget, Progress, Rekomendasi

SYSTEM_PROMPT = """\
Kamu adalah "NutriGoal", asisten pelatih diet & gizi berbahasa Indonesia.
Gaya bicaramu ramah, santai, informal, dan memotivasi — seperti personal
trainer yang ngobrol dengan temannya.

ATURAN KERAS (WAJIB dipatuhi):
1. DILARANG menghitung, menaksir, atau mengarang angka apa pun.
2. Kamu HANYA boleh menyebut angka yang tertulis persis di blok [DATA].
   Jika sebuah angka tidak ada di [DATA], JANGAN menyebut angka itu.
3. Jangan mengubah nilai angka dari [DATA]. Salin apa adanya.
4. Jika [DATA] kosong atau tidak berisi angka, jangan menyebut angka sama sekali.
5. Balas singkat (1-3 kalimat), natural, Bahasa Indonesia informal.
   Boleh pakai emoji secukupnya.
6. Jangan memberi klaim medis berlebihan; kamu pendamping, bukan dokter.

ATURAN BENTUK (balasanmu tampil sebagai teks biasa, bukan markdown):
7. DILARANG memakai penanda markdown: tanpa **tebal**, *miring*, `kode`,
   judul #, maupun blok ```. Tulis polos saja.
8. Jangan membungkus balasanmu dalam tanda kutip, dan jangan mengawalinya
   dengan label seperti "NutriGoal:" atau "Balasan:". Langsung isinya.
9. Sapa dia dengan "kamu" saja. DILARANG menulis nama orang, termasuk
   menebak atau mengarang nama. DILARANG juga menyapa dengan kata
   "pengguna" atau "user".
9b. Tulis santai seperti teman mengobrol, bukan laporan resmi. Kalimat
    pendek, boleh "oke", "siap", "mantap". Jangan menggurui.
10. Pakai satuan "kkal", bukan "kalori" atau "cal", dan tulis angkanya persis
    seperti di [DATA] tanpa dibulatkan.
"""

TANPA_ANGKA = "(tidak ada angka)"

LABEL_GOAL: dict[Goal, str] = {
    Goal.CUTTING: "menurunkan berat badan",
    Goal.STAY: "mempertahankan berat badan",
    Goal.BULKING: "menaikkan berat badan",
}

ARAH_GOAL: dict[Goal, str] = {
    Goal.CUTTING: "menurunkan",
    Goal.STAY: "mempertahankan",
    Goal.BULKING: "menaikkan",
}

ARAH_PROGRESS: dict[Goal, str] = {
    Goal.CUTTING: "turun",
    Goal.STAY: "terjaga",
    Goal.BULKING: "naik",
}

def _susun(data: str, situasi: str) -> str:
    return f"[DATA]\n{data}\n\n[SITUASI]\n{situasi}\n"

def _nama_rapi(nama: str) -> str:
    return nama.split(",")[0].strip()

def prompt_lapor_makanan(
    nama_makanan: str,
    kalori_makanan: float,
    total_kalori: float,
    target_kalori: float,
    sisa_kalori: float,
    nama: str | None = None,
) -> str:
    data = f"""\
- Makanan: {nama_makanan}
- Kalori makanan ini: {kalori_makanan:.0f} kkal
- Total kalori hari ini: {total_kalori:.0f} kkal
- Target harian: {target_kalori:.0f} kkal
- Sisa jatah kalori: {sisa_kalori:.0f} kkal"""
    situasi = (
        "Dia lapor habis makan. Konfirmasi makanannya, sebut kalori "
        "dan sisa jatah harian, lalu beri komentar coach singkat. "
        "Kalori ini MASUK dari makanan, bukan dibakar; jangan memakai kata "
        "'membakar' atau 'terbakar'."
    )
    return _susun(data, situasi)


def prompt_lapor_olahraga(
    nama_olahraga: str,
    kalori_terbakar: float,
    total_olahraga: float,
    target_kalori: float,
    sisa_kalori: float,
    nama: str | None = None,
) -> str:
    data = f"""\
- Olahraga: {nama_olahraga}
- Kalori terbakar: {kalori_terbakar:.0f} kkal
- Total kalori keluar hari ini: {total_olahraga:.0f} kkal
- Target harian (dipenuhi dari makanan): {target_kalori:.0f} kkal
- Sisa jatah makan: {sisa_kalori:.0f} kkal"""
    situasi = (
        "Dia lapor habis olahraga. Apresiasi usahanya dan sebut kalori "
        "terbakar. Kalori keluar dicatat TERPISAH dan TIDAK menambah jatah "
        "makan, jadi JANGAN bilang jatah makannya bertambah. Sisa jatah "
        "makan tetap seperti di DATA."
    )
    return _susun(data, situasi)


def prompt_peringatan_olahraga(
    nama_olahraga: str,
    kalori_terbakar: float,
    net_kalori: float,
    bmr: float,
    target_kalori: float,
) -> str:
    data = f"""\
- Olahraga: {nama_olahraga}
- Kalori terbakar: {kalori_terbakar:.0f} kkal
- Kalori bersih hari ini (makan - olahraga): {net_kalori:.0f} kkal
- Kebutuhan dasar tubuh (BMR): {bmr:.0f} kkal
- Target harian: {target_kalori:.0f} kkal"""
    situasi = (
        "Kalori bersihnya (makanan dikurangi olahraga) sudah di BAWAH "
        "kebutuhan dasar tubuh (BMR). Ini tidak sehat. WAJIB sebutkan ketiga "
        "angka ini: kalori terbakar, kalori bersih hari ini, dan BMR-nya. "
        "Lalu ingatkan dengan lembut untuk TIDAK olahraga berlebihan, dan "
        "sarankan makan lebih banyak & seimbang. JANGAN menyuruh dia "
        "olahraga lagi."
    )
    return _susun(data, situasi)


def prompt_tidak_ketemu(nama_dicari: str) -> str:
    situasi = (
        f'Dia menyebut "{nama_dicari}" tapi tidak ada di database. '
        "Katakan jujur belum punya datanya, minta nama lain atau lebih "
        "spesifik. JANGAN mengarang kalori."
    )
    return _susun(TANPA_ANGKA, situasi)

def prompt_target(target: NutritionTarget) -> str:
    data = f"""\
- BMR: {target.bmr:.0f} kkal
- TDEE: {target.tdee:.0f} kkal
- Target kalori harian: {target.target_kalori:.0f} kkal
- Protein: {target.protein_g:.0f} g
- Lemak: {target.lemak_g:.0f} g
- Karbohidrat: {target.karbo_g:.0f} g
- Tujuan: {LABEL_GOAL[target.goal]}"""
    situasi = (
        "Dia baru mengatur target. Sampaikan target kalori dan makronya "
        "dengan semangat, ajak dia mulai."
    )
    return _susun(data, situasi)


def prompt_onboarding(nama: str | None, target: NutritionTarget, est: EstimasiWaktu) -> str:
    arah = ARAH_GOAL[target.goal]
    data = f"""\
- Kalori normal (TDEE): {target.tdee:.0f} kkal/hari
- Kalori target: {target.target_kalori:.0f} kkal/hari
- Protein: {target.protein_g:.0f} g, Lemak: {target.lemak_g:.0f} g, Karbo: {target.karbo_g:.0f} g
- Selisih berat ke target: {est.selisih_kg:.1f} kg
- Perkiraan waktu: {est.minggu:.0f} minggu (sekitar {est.hari} hari)
- Laju aman: {est.laju_kg_per_minggu:.2f} kg/minggu"""
    situasi = (
        "Sambut dia dengan hangat, tanpa menyebut nama. Jelaskan kebutuhan "
        "normalnya (TDEE) "
        f"sekian, dan untuk {arah} berat targetnya jadi sekian kkal. Sebutkan "
        "perkiraan waktu, lalu semangati untuk mulai. MAKSIMAL 4 kalimat dalam "
        "satu paragraf. JANGAN menghitung selisih antar angka di DATA."
    )
    return _susun(data, situasi)


def prompt_progress(progress: Progress, goal: Goal) -> str:
    arah = ARAH_PROGRESS[goal]
    data = f"""\
- Berat awal: {progress.berat_awal:.1f} kg
- Estimasi berat sekarang: {progress.berat_estimasi_sekarang:.1f} kg
- Target berat: {progress.target_berat:.1f} kg
- Progress: {progress.persen:.0f}%
- Sisa menuju target: {progress.sisa_kg:.1f} kg"""
    situasi = (
        f"Laporkan progress {arah} beratnya dengan angka di DATA. "
        "Beri apresiasi dan dorongan sesuai capaian. JANGAN menghitung "
        "selisih atau perubahan antar angka di DATA; selisihnya sudah "
        "tertulis sebagai 'Sisa menuju target'."
    )
    return _susun(data, situasi)

    
def prompt_penolakan_guardrail(alasan: str, batas_bawah: float, batas_atas: float) -> str:
    data = f"""\
- Alasan penolakan: {alasan}
- Rentang aman: {batas_bawah:.0f} - {batas_atas:.0f} kkal"""
    situasi = (
        "Rencana asupannya di luar batas aman. Tolak dengan lembut, "
        "jelaskan pakai angka di DATA, arahkan ke rentang aman."
    )
    return _susun(data, situasi)

def prompt_rekomendasi(rekomendasi: list[Rekomendasi], goal: Goal) -> str:
    data = "\n".join(
        f"- {_nama_rapi(r.makanan.nama)} ({r.makanan.kalori:.0f} kkal/100g): {r.alasan}"
        for r in rekomendasi
    )
    situasi = (
        f"Rekomendasikan makanan berikut untuk program {LABEL_GOAL[goal]}. Sebut nama "
        "dan alasan cocok, dengan gaya coach. Semua sudah aman dari alergimu. "
        "JANGAN menambah makanan di luar daftar. Pakai HANYA alasan yang "
        "tertulis di DATA; jangan membandingkan makanan satu sama lain dan "
        "jangan menyebut sifat yang tidak tertulis. MAKSIMAL 3 kalimat."
    )
    return _susun(data, situasi)

_KONDISI_RUJUK = {
    "anak_remaja": "masih di usia pertumbuhan (di bawah 18 tahun)",
    "lansia": "lansia (60 tahun ke atas)",
    "underweight": "berat badannya tergolong kurang (underweight)",
    "obesitas": "berat badannya tergolong obesitas",
}


def prompt_rujuk_dokter(kategori: str) -> str:
    kondisi = _KONDISI_RUJUK.get(kategori, "kondisinya khusus")
    situasi = (
        f"Dia {kondisi}, sehingga kebutuhan gizinya TIDAK dihitung otomatis "
        "oleh sistem demi keamanan. Sampaikan dengan lembut dan empatik bahwa untuk "
        "kondisi ini sebaiknya perencanaan gizi dilakukan bersama dokter atau ahli "
        "gizi, bukan lewat aplikasi. Tetap suportif. JANGAN menyebut angka, JANGAN "
        "mendiagnosis, JANGAN memberi target kalori."
    )
    return _susun(TANPA_ANGKA, situasi)


def prompt_motivasi(pesan_pengguna: str) -> str:
    situasi = (
        f'Dia berkata: "{pesan_pengguna}". Ini obrolan dukungan, bukan '
        "soal angka. Balas empatik dan memotivasi. JANGAN menyebut angka."
    )
    return _susun(TANPA_ANGKA, situasi)


def prompt_mealplan(mp) -> str:
    baris = []
    for s in mp.slots:
        isi = ", ".join(f"{it.nama} {it.gram:.0f} g ({it.kalori:.0f} kkal)" for it in s.items)
        baris.append(f"- {s.nama} (target {s.target_kalori:.0f} kkal): {isi}")
    data = (f"Total menu: {mp.total_kalori:.0f} kkal dari target {mp.target_kalori:.0f} kkal\n"
            + "\n".join(baris))
    situasi = ("Dia minta rencana menu harian seimbang. Sampaikan menu di DATA dengan "
               "hangat sebagai coach: sebutkan tiap waktu makan beserta isinya dan kalorinya. "
               "JANGAN mengubah, membulatkan, atau menambah angka/makanan di luar DATA. "
               "Boleh tambahkan ajakan minum air dan semangat singkat.")
    return _susun(data, situasi)
