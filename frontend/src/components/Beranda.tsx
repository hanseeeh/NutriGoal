"use client";

import { useEffect, useState } from "react";
import Angka from "@/components/Angka";
import DemoLapor from "@/components/DemoLapor";
import { ILUSTRASI } from "@/components/IlustrasiKemampuan";
import { IlustrasiTujuan, IlustrasiUkuran } from "@/components/IlustrasiOnboarding";
import Logo from "@/components/Logo";
import Muncul from "@/components/Muncul";
import Footer from "@/components/layout/Footer";

type Props = { onMasuk: () => void; onDaftar: () => void };

const ANGKA = [
  { nilai: 3188, akhiran: "", label: "makanan & minuman", isi: "Dari bahan mentah sampai masakan warung." },
  { nilai: 820, akhiran: "", label: "jenis aktivitas", isi: "Nilai MET resmi dari Compendium." },
  { nilai: 3763, akhiran: "", label: "kata slang dikenali", isi: "“Nasgor”, “mijon”, “gorengan”." },
  { nilai: 0, akhiran: "", label: "angka karangan", isi: "Semua dihitung mesin, bukan ditebak." },
];

const [Bahasa, Olahraga, Progres, Menu] = ILUSTRASI;

const FITUR = [
  {
    Gambar: Bahasa,
    judul: "Lapor makan dengan bahasa sendiri",
    isi: "Tulis seperti mengobrol — “gua abis makan nasgor 1 porsi”. " +
      "Kalimatmu dibaca model bahasa Indonesia untuk menebak maksudnya, lalu " +
      "nama makanannya dicocokkan ke basis data. Tidak ada formulir, tidak " +
      "perlu memilih dari daftar panjang, dan singkatan seperti “nasgor” " +
      "atau “mijon” tetap dikenali.",
    poin: ["Mengerti slang dan salah ketik", "Bisa dibatalkan kalau salah lapor",
           "Menanyakan ulang kalau nama makanannya ambigu"],
  },
  {
    Gambar: Olahraga,
    judul: "Olahraga ikut dihitung, bukan ditebak",
    isi: "Sebut jenis dan durasinya saja, misalnya “tadi jogging 30 menit”. " +
      "Kalori yang terbakar dihitung memakai nilai MET dari Compendium of " +
      "Physical Activities, dikalikan berat badan dan lama latihanmu — bukan " +
      "angka kira-kira.",
    poin: ["Ratusan jenis aktivitas", "Rumus MET × berat × jam",
           "Langsung mengurangi kalori bersih harian"],
  },
  {
    Gambar: Progres,
    judul: "Tahu sisa jatah tanpa menebak",
    isi: "Setiap laporan langsung memperbarui hitungan hari itu: berapa yang " +
      "masuk, berapa yang keluar, dan berapa sisa jatah kalorimu. Targetnya " +
      "bukan angka umum — dihitung dari BMR, tingkat aktivitas, dan tujuanmu.",
    poin: ["BMR Mifflin-St Jeor dan TDEE", "Target cutting atau bulking",
           "Riwayat harian untuk melihat tren"],
  },
  {
    Gambar: Menu,
    judul: "Bingung mau makan apa?",
    isi: "Minta menu, dan kamu akan diberi rencana makan sehari penuh: tiga " +
      "kali makan dan dua selingan. Tiap paket disusun seimbang — makanan " +
      "pokok, lauk protein, sayur, dan buah — mengikuti pola yang lazim " +
      "dianjurkan ahli gizi, dan menghindari bahan yang kamu alergi.",
    poin: ["3 makan + 2 selingan", "Pokok, protein, sayur, buah",
           "Menyesuaikan sisa kalori dan alergi"],
  },
  {
    Gambar: IlustrasiTujuan,
    judul: "Target yang masuk akal, bukan ekstrem",
    isi: "Dari berat sekarang dan berat yang kamu tuju, NutriGoal " +
      "memperkirakan berapa lama perjalanannya pada laju yang aman. " +
      "Kalau datamu menunjukkan kondisi yang sebaiknya ditangani tenaga " +
      "kesehatan, kamu akan diberi tahu dan diarahkan ke dokter — bukan " +
      "diberi angka diet.",
    poin: ["Perkiraan durasi dari selisih berat", "Menolak defisit yang terlalu ekstrem",
           "Mengarahkan ke dokter bila perlu"],
  },
];

const LANGKAH = [
  { no: "01", judul: "Buat akun", isi: "Cukup email dan kata sandi." },
  { no: "02", judul: "Isi data diri", isi: "Tiga langkah singkat: identitas, ukuran tubuh, tujuan." },
  { no: "03", judul: "Lapor tiap hari", isi: "Ceritakan apa yang kamu makan dan olahraga apa saja." },
  { no: "04", judul: "Tutup hari", isi: "Ringkasan disimpan jadi riwayat, progresmu terlihat." },
];

const KEUNGGULAN = [
  {
    judul: "Angka tidak pernah dikarang",
    isi: "Seluruh perhitungan dikerjakan mesin aturan dan basis data. Model " +
      "bahasa hanya merangkai kalimatnya. Setiap angka pada balasan diperiksa " +
      "ulang — kalau ada angka yang tidak berasal dari data, balasan itu " +
      "diganti dengan jawaban baku.",
  },
  {
    judul: "Makanan Indonesia, bukan terjemahan",
    isi: "Basis datanya disusun dari Tabel Komposisi Pangan Indonesia dan " +
      "beberapa sumber masakan lokal, jadi rendang, gado-gado, dan pecel lele " +
      "memang ada — lengkap dengan takaran per porsi.",
  },
  {
    judul: "Model bahasa berjalan lokal",
    isi: "Percakapanmu dirangkai model yang berjalan di server sendiri, " +
      "sehingga isi obrolan tidak dikirim ke penyedia model pihak ketiga.",
  },
];

const FAQ = [
  {
    tanya: "Apakah NutriGoal gratis?",
    jawab: "Ya. Cukup daftar dengan email dan kata sandi, tanpa kartu kredit " +
      "dan tanpa masa percobaan. Aplikasi ini dibangun sebagai prototipe " +
      "penelitian, bukan produk berbayar.",
  },
  {
    tanya: "Bagaimana kalau makanan yang saya makan tidak ada di daftar?",
    jawab: "NutriGoal akan bilang terus terang kalau makanannya tidak ditemukan, " +
      "bukan menebak angka. Kalau namanya mirip dengan beberapa makanan " +
      "sekaligus, kamu akan ditanya dulu maksudnya yang mana. Basis datanya " +
      "mencakup ribuan bahan dan masakan Indonesia, tapi tetap ada batasnya.",
  },
  {
    tanya: "Seberapa akurat perhitungan kalorinya?",
    jawab: "Angkanya berasal dari tabel komposisi pangan dan rumus gizi baku, " +
      "bukan karangan model bahasa. Tapi perlu diingat, ini tetap perkiraan: " +
      "porsi nasi goreng di satu warung bisa berbeda jauh dari warung lain, " +
      "dan takaran yang kamu laporkan ikut memengaruhi hasilnya.",
  },
  {
    tanya: "Apakah ini bisa menggantikan ahli gizi atau dokter?",
    jawab: "Tidak. NutriGoal dibuat untuk orang dewasa yang sehat dan ingin " +
      "menjaga berat badan. Kalau data yang kamu isi menunjukkan kondisi di " +
      "luar cakupan itu, kamu akan diarahkan berkonsultasi dengan tenaga " +
      "kesehatan dan tidak diberi target kalori.",
  },
  {
    tanya: "Data kesehatan saya disimpan di mana?",
    jawab: "Di basis data milik peneliti sendiri, dengan akses terkunci dan " +
      "hanya bisa dibuka lewat server aplikasi. Isi percakapanmu dirangkai " +
      "model bahasa yang berjalan di server sendiri, jadi obrolanmu tidak " +
      "dikirim ke penyedia model pihak ketiga.",
  },
];

function GambarFitur({ nomor, Cadangan }:
  { nomor: number; Cadangan: () => React.ReactElement }) {
  const [gagal, setGagal] = useState(false);
  if (gagal) return <Cadangan />;
  return (
    <img src={`/ilustrasi/${nomor}.svg`} alt="" onError={() => setGagal(true)}
      className="h-full w-full object-contain grayscale" />
  );
}

const LEBAR = "max-w-[1240px] px-[2.5%] lg:px-8";

function Bagian({ id, anak }: { id?: string; anak: React.ReactNode }) {
  return (
    <section id={id} className={`mx-auto w-full ${LEBAR}`}>{anak}</section>
  );
}

export default function Beranda({ onMasuk, onDaftar }: Props) {
  const [dibuka, setDibuka] = useState<number | null>(0);
  const [maju, setMaju] = useState(0);

  useEffect(() => {
    function hitung() {
      const total = document.documentElement.scrollHeight - window.innerHeight;
      setMaju(total > 0 ? (window.scrollY / total) * 100 : 0);
    }
    window.addEventListener("scroll", hitung, { passive: true });
    return () => window.removeEventListener("scroll", hitung);
  }, []);

  return (
    <div className="min-h-screen bg-white">
      <div className="fixed inset-x-0 top-0 z-40 h-0.5 bg-transparent">
        <div className="h-full bg-black transition-[width] duration-150"
          style={{ width: `${maju}%` }} />
      </div>

      <header className="sticky top-0 z-30 border-b border-neutral-200/80 bg-white/80
                         backdrop-blur-xl">
        <div className={`mx-auto flex w-full items-center justify-between py-4 ${LEBAR}`}>
          <Logo />

          <nav className="hidden items-center gap-8 md:flex">
            {[["Fitur", "#fitur"], ["Cara kerja", "#cara-kerja"],
              ["Kenapa Kita", "#kenapa"], ["FAQ", "#faq"]].map(([label, tautan]) => (
              <a key={tautan} href={tautan}
                className="text-sm text-neutral-600 transition hover:text-black">
                {label}
              </a>
            ))}
          </nav>

          <button onClick={onDaftar}
            className="rounded-full bg-black px-5 py-2.5 text-sm font-semibold text-white
                       transition hover:bg-neutral-800 active:scale-[0.98]">
            Coba Sekarang!
          </button>
        </div>
      </header>

      <div className="latar-titik relative overflow-hidden">
        <div className="pointer-events-none absolute inset-x-0 bottom-0 h-40
                        bg-gradient-to-b from-transparent to-white" />
        <Bagian anak={
          <div className="relative grid items-center gap-14 py-16 lg:grid-cols-[1.05fr_1fr]
                          lg:gap-20 lg:py-24">
            <Muncul anak={
              <div>
                <span className="inline-flex items-center gap-2 rounded-full border
                                 border-neutral-300 bg-white/80 px-3.5 py-1.5 text-xs
                                 font-semibold uppercase tracking-[0.14em] text-neutral-500">
                  <span className="h-1.5 w-1.5 rounded-full bg-black" />
                  AI Meal Planner &amp; Diet Coach
                </span>
                <h1 className="mt-6 text-[2.9rem] font-bold leading-[1.04] tracking-tight
                               text-black sm:text-6xl xl:text-7xl">
                  Catat makanmu<br />
                  <span className="bg-gradient-to-r from-black via-neutral-700
                                   to-neutral-400 bg-clip-text text-transparent">
                    dengan ngobrol saja.
                  </span>
                </h1>
                <p className="mt-7 max-w-xl text-lg leading-relaxed text-neutral-600">
                  NutriGoal menghitung kalori, menyusun menu seimbang, dan memantau
                  target beratmu — semuanya dari kalimat biasa yang kamu tulis
                  sehari-hari.
                </p>
                <div className="mt-9 flex flex-wrap gap-3">
                  <button onClick={onDaftar}
                    className="group flex items-center gap-2 rounded-full bg-black px-8
                               py-4 text-sm font-semibold text-white shadow-lg
                               shadow-black/15 transition hover:bg-neutral-800
                               hover:shadow-xl active:scale-[0.99]">
                    Daftar Sekarang
                    <svg viewBox="0 0 24 24" aria-hidden
                         className="h-4 w-4 transition-transform group-hover:translate-x-1"
                         fill="none" stroke="currentColor" strokeWidth="2.2"
                         strokeLinecap="round" strokeLinejoin="round">
                      <path d="M5 12h13M12 5l7 7-7 7" />
                    </svg>
                  </button>
                  <button onClick={onMasuk}
                    className="rounded-full border border-neutral-300 bg-white/70 px-8 py-4
                               text-sm font-semibold text-neutral-700 transition
                               hover:border-black hover:text-black">
                    Sudah punya akun
                  </button>
                </div>
                <p className="mt-5 text-sm text-neutral-400">
                  Gratis · Tanpa kartu kredit · Bahasa Indonesia
                </p>
              </div>
            } />

            <Muncul jeda={120} className="flex justify-center lg:justify-end"
              anak={<DemoLapor />} />
          </div>
        } />
      </div>

      <Bagian anak={
        <div className="grid gap-px overflow-hidden rounded-3xl bg-neutral-200 py-0
                        sm:grid-cols-2 lg:grid-cols-4 my-16 lg:my-20">
          {ANGKA.map(({ nilai, akhiran, label, isi }, i) => (
            <Muncul key={label} jeda={i * 90} className="bg-white"
              anak={
                <div className="h-full px-7 py-8">
                  <p className="text-4xl font-bold tracking-tight text-black lg:text-5xl">
                    <Angka nilai={nilai} akhiran={akhiran} />
                  </p>
                  <p className="mt-2 text-sm font-semibold text-black">{label}</p>
                  <p className="mt-1 text-sm leading-relaxed text-neutral-500">{isi}</p>
                </div>
              } />
          ))}
        </div>
      } />

      <Bagian id="fitur" anak={
        <div className="border-t border-neutral-200 py-20 lg:py-28">
          <div className="max-w-2xl">
            <span className="text-xs font-semibold uppercase tracking-[0.2em]
                             text-neutral-400">
              Fitur
            </span>
            <h2 className="mt-4 text-4xl font-bold tracking-tight text-black sm:text-5xl">
              Semua yang dibutuhkan untuk menjaga pola makan
            </h2>
            <p className="mt-5 text-lg leading-relaxed text-neutral-600">
              Lima hal yang bisa dilakukan NutriGoal, dari mencatat sampai
              memberi arah.
            </p>
          </div>

          <div className="mt-16 space-y-20 lg:space-y-28">
            {FITUR.map(({ Gambar, judul, isi, poin }, i) => (
              <Muncul key={judul} anak={
                <div className="group grid items-center gap-10 lg:grid-cols-2 lg:gap-16">
                  <div className={`overflow-hidden rounded-[2rem] bg-neutral-100 p-8
                                   transition-colors duration-500
                                   group-hover:bg-neutral-200/70 lg:p-12 ${
                    i % 2 ? "lg:order-2" : ""}`}>
                    <div className="mx-auto h-[260px] w-full max-w-[460px] transition-transform
                                    duration-700 group-hover:scale-[1.04]">
                      <GambarFitur nomor={i + 1} Cadangan={Gambar} />
                    </div>
                  </div>

                  <div className={i % 2 ? "lg:order-1" : ""}>
                    <span className="inline-flex h-9 w-9 items-center justify-center
                                     rounded-full border border-neutral-300 text-xs
                                     font-bold text-neutral-500 transition
                                     group-hover:border-black group-hover:bg-black
                                     group-hover:text-white">
                      {String(i + 1).padStart(2, "0")}
                    </span>
                    <h3 className="mt-4 text-2xl font-bold tracking-tight text-black
                                   sm:text-3xl">
                      {judul}
                    </h3>
                    <p className="mt-4 text-base leading-relaxed text-neutral-600">{isi}</p>
                    <ul className="mt-6 space-y-2.5">
                      {poin.map((p) => (
                        <li key={p} className="flex items-start gap-3 text-sm text-neutral-700">
                          <svg viewBox="0 0 24 24" aria-hidden
                               className="mt-0.5 h-4 w-4 shrink-0 text-black" fill="none"
                               stroke="currentColor" strokeWidth="2.5" strokeLinecap="round"
                               strokeLinejoin="round">
                            <path d="m5 12.5 4.5 4.5L19 7" />
                          </svg>
                          {p}
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>
              } />
            ))}
          </div>
        </div>
      } />

      <Bagian id="cara-kerja" anak={
        <div className="border-t border-neutral-200 py-20 lg:py-28">
          <div className="grid gap-12 lg:grid-cols-[1fr_1.1fr] lg:gap-20">
            <div>
              <span className="text-xs font-semibold uppercase tracking-[0.2em]
                               text-neutral-400">
                Cara kerja
              </span>
              <h2 className="mt-4 text-4xl font-bold tracking-tight text-black sm:text-5xl">
                Empat langkah, lalu tinggal jalani
              </h2>
              <p className="mt-5 text-lg leading-relaxed text-neutral-600">
                Pengaturan awalnya selesai dalam hitungan menit. Setelah itu
                kamu cukup bercerita seperti biasa.
              </p>
              <div className="mt-10 h-[200px] w-full max-w-[420px]">
                <IlustrasiUkuran />
              </div>
            </div>

            <ol className="divide-y divide-neutral-200 border-y border-neutral-200">
              {LANGKAH.map(({ no, judul, isi }, i) => (
                <Muncul key={no} jeda={i * 80} anak={
                  <li className="group flex items-start gap-6 py-7 transition-colors
                                 hover:bg-neutral-50">
                    <span className="mt-0.5 flex h-10 w-10 shrink-0 items-center
                                     justify-center rounded-full bg-neutral-100 text-sm
                                     font-bold text-neutral-400 transition
                                     group-hover:bg-black group-hover:text-white">
                      {no}
                    </span>
                    <div>
                      <h3 className="text-lg font-bold text-black">{judul}</h3>
                      <p className="mt-1.5 text-base text-neutral-600">{isi}</p>
                    </div>
                  </li>
                } />
              ))}
            </ol>
          </div>
        </div>
      } />

      <Bagian id="kenapa" anak={
        <div className="border-t border-neutral-200 py-20 lg:py-28">
          <div className="max-w-2xl">
            <span className="text-xs font-semibold uppercase tracking-[0.2em]
                             text-neutral-400">
              Kenapa Kita
            </span>
            <h2 className="mt-4 text-4xl font-bold tracking-tight text-black sm:text-5xl">
              Dibangun supaya angkanya bisa dipercaya
            </h2>
          </div>

          <div className="mt-14 grid gap-5 lg:grid-cols-3">
            <Muncul className="lg:col-span-2 lg:row-span-2" anak={
              <div className="relative flex h-full flex-col justify-center overflow-hidden
                              rounded-[2rem] bg-black p-9 text-white lg:p-12">
                <div className="pointer-events-none absolute -right-24 -top-24 h-72 w-72
                                rounded-full bg-white/10 blur-3xl" />
                <h3 className="relative text-2xl font-bold leading-snug sm:text-3xl
                               lg:text-4xl">
                  {KEUNGGULAN[0].judul}
                </h3>
                <p className="relative mt-4 max-w-xl text-base leading-relaxed text-white/60">
                  {KEUNGGULAN[0].isi}
                </p>
                <div className="relative mt-8 flex flex-wrap gap-2.5">
                  {["Mesin aturan", "Basis data", "Guardrail", "Template cadangan"].map((t) => (
                    <span key={t} className="rounded-full border border-white/20 px-3.5
                                             py-1.5 text-xs font-medium text-white/70">
                      {t}
                    </span>
                  ))}
                </div>
              </div>
            } />

            {KEUNGGULAN.slice(1).map(({ judul, isi }, i) => (
              <Muncul key={judul} jeda={(i + 1) * 100} anak={
                <div className="h-full rounded-[2rem] border border-neutral-200 p-8
                                transition duration-300 hover:-translate-y-1
                                hover:border-black hover:shadow-xl hover:shadow-black/5">
                  <h3 className="text-lg font-bold leading-snug text-black">{judul}</h3>
                  <p className="mt-3 text-sm leading-relaxed text-neutral-600">{isi}</p>
                </div>
              } />
            ))}
          </div>
        </div>
      } />

      <Bagian id="faq" anak={
        <div className="border-t border-neutral-200 py-20 lg:py-28">
          <div className="grid gap-10 lg:grid-cols-[1fr_1.4fr] lg:gap-20">
            <div>
              <span className="text-xs font-semibold uppercase tracking-[0.2em]
                               text-neutral-400">
                FAQ
              </span>
              <h2 className="mt-4 text-4xl font-bold tracking-tight text-black sm:text-5xl">
                Pertanyaan yang sering muncul
              </h2>
            </div>

            <div className="border-t border-neutral-200">
              {FAQ.map(({ tanya, jawab }, i) => {
                const terbuka = i === dibuka;
                return (
                  <div key={tanya} className="border-b border-neutral-200">
                    <button
                      onClick={() => setDibuka(terbuka ? null : i)}
                      aria-expanded={terbuka}
                      className="flex w-full items-center justify-between gap-6 py-6
                                 text-left transition hover:opacity-70">
                      <span className="text-lg font-bold text-black">{tanya}</span>
                      <svg viewBox="0 0 24 24" aria-hidden
                           className={`h-5 w-5 shrink-0 text-neutral-400
                                       transition-transform ${terbuka ? "rotate-45" : ""}`}
                           fill="none" stroke="currentColor" strokeWidth="2"
                           strokeLinecap="round">
                        <path d="M12 5v14M5 12h14" />
                      </svg>
                    </button>
                    {terbuka && (
                      <p className="-mt-1 pb-6 pr-10 text-base leading-relaxed
                                    text-neutral-600">
                        {jawab}
                      </p>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      } />

      <Footer />
    </div>
  );
}
