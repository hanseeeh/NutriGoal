"""Perluas dataset NLU (intent classification) -> data/nlu/dataset.jsonl.
Gabung contoh lama (punya entitas) + contoh baru per intent, dedup by text.
Jalankan: python scripts\\build_nlu_dataset.py"""

import collections
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data/nlu/dataset.jsonl"

# Contoh tambahan per intent (teks saja; ekstraksi entitas ditangani regex NLU).
BARU: dict[str, list[str]] = {
    "lapor_makanan": [
        "tadi siang aku makan nasi ayam", "barusan sarapan nasi uduk",
        "gua abis makan pecel lele", "abis nyantap mie goreng tadi",
        "makan malam tadi ikan bakar", "aku ngemil martabak manis",
        "tadi makan ketoprak seporsi", "gw barusan makan capcay",
        "abis makan nasi goreng spesial", "siang ini makan gado-gado",
        "udah sarapan roti bakar tadi", "gua makan nasi kuning pagi ini",
        "tadi minum es teh manis", "abis makan burger sama kentang goreng",
        "makan tempe goreng tiga potong",
    ],
    "lapor_olahraga": [
        "gua abis lari 30 menit", "tadi olahraga gym 1 jam",
        "barusan renang setengah jam", "abis futsal tadi sore",
        "gw jogging tadi pagi 45 menit", "habis angkat beban di gym",
        "tadi main badminton 1 jam", "abis senam aerobik 30 menit",
        "gua yoga tadi pagi", "barusan gowes 20 km",
        "abis lari pagi keliling komplek", "tadi workout di rumah 40 menit",
        "gw main basket 2 jam tadi", "abis push up sama sit up",
        "habis naik sepeda ke kantor", "tadi zumba 1 jam",
        "gua abis hiit 20 menit", "barusan plank sama squat",
        "abis mendaki tadi pagi", "tadi lari di treadmill 30 menit",
        "gw abis muay thai latihan", "habis berenang 10 lap",
        "abis main bola sama temen", "tadi olahraga lari 5 km",
        "gua senam pagi tadi", "abis skipping 15 menit",
        "barusan latihan beban 1 jam", "tadi jalan cepat 30 menit",
        "gw abis fitness tadi malam", "habis pencak silat latihan tadi",
        "abis nge-gym 90 menit", "tadi dayung 40 menit",
        "gua abis pilates tadi", "barusan tenis sama bos",
        "abis jalan santai sore-sore",
    ],
    "tanya_kalori": [
        "nasi goreng berapa kalori sih", "kalori sepiring nasi padang berapa",
        "berapa kalori bakso semangkok", "ayam geprek kalorinya berapa ya",
        "kandungan gizi tempe goreng apa aja", "berapa kalori dalam sate ayam",
        "mie ayam berapa kalori", "kalori martabak manis berapa",
        "berapa protein di dada ayam", "gizi nasi uduk gimana",
        "es teh manis berapa kalori", "berapa kalori gorengan satu",
        "kalorinya pisang berapa", "sepiring gado-gado berapa kalori",
        "berapa kalori roti tawar", "kalori indomie satu bungkus",
        "berapa kalori susu segelas", "kandungan kalori pecel lele",
        "berapa kalori kentang goreng", "telur rebus berapa kalori",
    ],
    "set_profile": [
        "aku cowok umur 22 tinggi 170 berat 65", "gua cewek 28 tahun tinggi 158",
        "berat badan aku 80 kg tinggi 175", "umur gue 30 tahun berat 90",
        "saya pria tinggi 168 berat 72", "aku perempuan umur 24",
        "tinggi gua 180 berat 78 kg", "gw laki-laki 26 tahun",
        "berat aku 55 kg umur 21", "cewek nih umur 19 tinggi 160",
        "gua 25 tahun tinggi 173 cm", "aktivitas gua sedang kerja kantoran",
        "aku jarang olahraga aktivitas ringan", "gue aktif banget tiap hari",
        "berat badanku 68 tinggi 165", "pria umur 35 berat 85 kg tinggi 178",
        "aku mager banget jarang gerak", "tinggi 155 berat 50 umur 20",
        "gua cowok berat 70 aktivitas berat", "usia saya 40 tinggi 170 berat 75",
    ],
    "set_goal": [
        "gua mau turun 5 kg", "pengen bulking naikin massa otot",
        "target berat aku 60 kg", "mau cutting nih bulan ini",
        "pengen kurusan lagi", "aku mau naik berat ke 70",
        "target gua 55 kg dari 65", "mau diet turunin berat",
        "pengen gemukin badan", "gw mau defisit kalori",
        "tujuan aku nurunin lemak perut", "mau surplus buat naik massa",
        "pengen berat ideal 58 kg", "target mau langsing",
        "gua mau naik 3 kg", "pengen berotot bulking",
        "mau turunin 10 kg dalam 3 bulan", "target berat badan 62 kg",
        "aku pengen cutting turun berat", "mau nambah berat badan",
    ],
    "cek_progress": [
        "progres gua gimana hari ini", "udah berapa kalori gua hari ini",
        "sisa jatah kalori aku berapa", "cek dong progress diet gua",
        "berat gua udah turun belum", "sejauh ini gimana perkembangan",
        "rekap makan gua hari ini dong", "udah sampe mana target gua",
        "sisa kalori gua tinggal berapa", "gimana progress minggu ini",
        "aku udah defisit berapa", "cek perkembangan berat badan",
        "hari ini udah makan berapa kalori", "berapa lagi ke target gua",
        "progress penurunan berat gimana", "udah berapa persen ke target",
        "rekap kalori hari ini gimana", "gua masih on track ga",
        "estimasi berat gua sekarang berapa", "cek status diet aku",
    ],
    "minta_mealplan": [
        "enaknya makan apa buat diet", "rekomendasi menu sarapan dong",
        "saranin makanan rendah kalori", "menu apa yang bagus buat bulking",
        "mau makan apa ya biar sehat", "usul menu makan siang dong",
        "kasih saran makanan tinggi protein", "sebaiknya gua makan apa",
        "rekomendasiin cemilan sehat", "menu diet buat malam apa",
        "makan apa yang cocok buat cutting", "saran menu buat naik massa",
        "bagusnya makan apa abis olahraga", "kasih ide menu makan dong",
        "mau menu murah tapi bergizi", "rekomendasi makanan buat sarapan",
        "enaknya sarapan apa ya", "saranin lauk sehat dong",
        "menu apa yang mengenyangkan tapi rendah kalori", "usulin makanan buat diet gua",
    ],
    "butuh_motivasi": [
        "gua capek banget pengen berhenti diet", "males olahraga hari ini",
        "susah banget nurunin berat", "aku ngerasa gagal terus",
        "pengen nyerah aja nih", "gabisa nahan laper terus",
        "diet gua gak ada hasilnya", "bosen makan sehat mulu",
        "stress banget mikirin berat badan", "gua lemes gamau ngapa-ngapain",
        "berat banget jalanin ini", "putus asa sama badan gua",
        "kayaknya gua gabisa deh", "cape mental gua",
        "gamau olahraga males banget", "aku butuh semangat nih",
        "motivasi dong biar ga nyerah", "ngerasa berat badan naik terus",
        "sedih liat timbangan", "pengen makan junk food terus",
    ],
    "fallback": [
        "halo bang apa kabar", "kamu siapa sih", "lagi ngapain nih",
        "hari ini cuaca gimana ya", "makasih ya infonya", "oke sip mantap",
        "wkwk lucu juga", "besok libur ga ya", "bot ini bisa apa aja",
        "selamat pagi", "test test", "kamu pinter juga ya",
        "boleh nanya-nanya ga", "gimana caranya pake ini", "oh gitu ya oke",
        "hmm menarik", "lagi sibuk ga", "namamu siapa",
        "aku bingung nih", "terima kasih banyak",
    ],
}


def main() -> None:
    data, seen = [], set()
    if OUT.exists():
        for line in OUT.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            d = json.loads(line)
            if d["text"] not in seen:
                seen.add(d["text"])
                data.append(d)
    for intent, contoh in BARU.items():
        for t in contoh:
            t = t.strip()
            if t and t not in seen:
                seen.add(t)
                data.append({"text": t, "intent": intent})

    OUT.write_text("\n".join(json.dumps(d, ensure_ascii=False) for d in data) + "\n",
                   encoding="utf-8")

    c = collections.Counter(d["intent"] for d in data)
    print(f"dataset.jsonl: {len(data)} contoh")
    for k, v in c.most_common():
        print(f"  {k:16} {v}")


if __name__ == "__main__":
    main()
