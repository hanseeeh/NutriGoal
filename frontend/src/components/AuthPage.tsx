"use client";

import { useEffect, useState } from "react";
import { ILUSTRASI } from "@/components/IlustrasiKemampuan";
import { SOSIAL } from "@/components/IkonSosial";
import { api, token } from "@/lib/api";

const JEDA_SLIDE = 6000;      // ms per slide

// Input: latar abu lembut yang memutih saat fokus + cincin tipis — memberi
// kedalaman tanpa menambah warna, jadi tema hitam-putih tetap terjaga.
const KELAS_INPUT =
  "w-full rounded-full border border-neutral-200 bg-neutral-50 py-3.5 pl-12 pr-5 " +
  "text-sm text-black placeholder-neutral-400 outline-none transition " +
  "focus:border-neutral-900 focus:bg-white focus:ring-4 focus:ring-black/5";

const KELAS_IKON =
  "pointer-events-none absolute left-4 top-1/2 h-[18px] w-[18px] -translate-y-1/2 text-neutral-400";

function IkonSurel() {
  return (
    <svg viewBox="0 0 24 24" className={KELAS_IKON} fill="none"
         stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" aria-hidden>
      <rect x="3" y="5" width="18" height="14" rx="3" />
      <path d="m3.5 7 8.5 6 8.5-6" />
    </svg>
  );
}

function IkonGembok() {
  return (
    <svg viewBox="0 0 24 24" className={KELAS_IKON} fill="none"
         stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" aria-hidden>
      <rect x="4" y="10" width="16" height="10" rx="3" />
      <path d="M8 10V7.5a4 4 0 1 1 8 0V10" />
    </svg>
  );
}

type Props = { onMasuk: (punyaProfil: boolean) => void };

// Teks dibuat pendek & berorientasi manfaat — ini halaman pertama yang dilihat
// calon pengguna, jadi yang dijual "apa untungnya", bukan istilah teknis.
const KEMAMPUAN = [
  { judul: "Cukup cerita, tanpa formulir", isi: "Tulis seperti ngobrol biasa." },
  { judul: "Olahragamu langsung terhitung", isi: "Sebut jenis dan durasinya saja." },
  { judul: "Tahu sisa jatah tanpa menebak", isi: "Diperbarui tiap kamu lapor." },
  { judul: "Bingung mau makan apa?", isi: "Minta menu seimbang sehari penuh." },
];

/** Tampilkan ilustrasi unDraw dari /public/ilustrasi/{1..4}.svg bila ada.
 *  Selama berkasnya belum ditaruh, pakai grafik diagram bawaan — jadi tidak
 *  pernah ada gambar rusak, dan otomatis terpakai begitu berkas ditambahkan.
 *  Grayscale menjaga halaman tetap hitam-putih apa pun warna asli berkasnya. */
function GambarSlide({ indeks, Cadangan }: { indeks: number; Cadangan: () => React.ReactElement }) {
  const [gagal, setGagal] = useState(false);
  if (gagal) return <Cadangan />;
  return (
    // eslint-disable-next-line @next/next/no-img-element -- SVG statis, tak perlu optimasi next/image
    <img
      src={`/ilustrasi/${indeks + 1}.svg`}
      alt=""
      onError={() => setGagal(true)}
      className="h-full w-full object-contain grayscale"
    />
  );
}

export default function AuthPage({ onMasuk }: Props) {
  const [mode, setMode] = useState<"masuk" | "daftar">("masuk");
  const [email, setEmail] = useState("");
  const [sandi, setSandi] = useState("");
  const [lihatSandi, setLihatSandi] = useState(false);
  const [sibuk, setSibuk] = useState(false);
  const [galat, setGalat] = useState<string | null>(null);
  const [info, setInfo] = useState<string | null>(null);
  const [slide, setSlide] = useState(0);

  const daftarMode = mode === "daftar";

  // Slideshow panel kiri: satu grafik per kemampuan, berganti otomatis.
  // Bergantung pada `slide` supaya hitungan mundur DIULANG setiap kali slide
  // berubah — termasuk saat pengguna mengeklik titik navigasi, sehingga
  // pilihannya tidak langsung terlompati timer yang sedang berjalan.
  useEffect(() => {
    const t = setTimeout(
      () => setSlide((s) => (s + 1) % KEMAMPUAN.length), JEDA_SLIDE);
    return () => clearTimeout(t);
  }, [slide]);

  async function lupaSandi() {
    setGalat(null);
    if (!email.trim()) { setInfo("Isi dulu emailmu, lalu klik lagi."); return; }
    setSibuk(true);
    try {
      const h = await api.lupaSandi(email);
      setInfo(h.pesan);
    } catch (err) {
      setGalat(err instanceof Error ? err.message : "Gagal mengirim tautan.");
    } finally {
      setSibuk(false);
    }
  }

  async function kirim(e: React.FormEvent) {
    e.preventDefault();
    setGalat(null);
    setInfo(null);
    setSibuk(true);
    try {
      if (daftarMode) {
        const h = await api.daftar(email, sandi);
        if (!h.token) {
          setInfo(h.pesan);          // perlu konfirmasi email dulu
          setMode("masuk");
          return;
        }
        token.simpan(h.token);
        onMasuk(h.punya_profil);
      } else {
        const h = await api.masuk(email, sandi);
        token.simpan(h.token);
        onMasuk(h.punya_profil);
      }
    } catch (err) {
      setGalat(err instanceof Error ? err.message : "Terjadi kesalahan.");
    } finally {
      setSibuk(false);
    }
  }

  return (
    <div className="grid min-h-screen grid-cols-1 bg-white lg:grid-cols-2">
      {/* --------- FORMULIR: tampil di KANAN (lg:order-2) ---------
          Tetap didahulukan di DOM supaya pembaca layar & keyboard langsung
          sampai ke formulir, tanpa melewati panel penjelasan. */}
      <div className="flex items-center justify-center px-6 py-14 lg:order-2">
        <div className="w-full max-w-[380px]">
          <p className="text-center text-[11px] font-semibold uppercase tracking-[0.22em] text-neutral-400">
            NutriGoal
          </p>
          <h1 className="mt-4 text-center text-[2.6rem] font-bold leading-[1.1] tracking-tight text-black">
            {daftarMode ? "Buat Akun" : "Selamat Datang!"}
          </h1>
          <p className="mx-auto mt-3.5 max-w-[20rem] text-center text-sm leading-relaxed text-neutral-500">
            {daftarMode
              ? "Mulai catat makanan dan pantau target kalorimu."
              : "Lanjutkan pencatatan dan lihat progres harianmu."}
          </p>

          <form onSubmit={kirim} className="mt-10 space-y-3.5">
            <div className="relative">
              <IkonSurel />
              <input
                type="email" required value={email} placeholder="Email"
                onChange={(e) => setEmail(e.target.value)}
                className={KELAS_INPUT}
              />
            </div>

            <div className="relative">
              <IkonGembok />
              <input
                type={lihatSandi ? "text" : "password"} required minLength={6}
                value={sandi} placeholder="Kata sandi"
                onChange={(e) => setSandi(e.target.value)}
                className={`${KELAS_INPUT} pr-12`}
              />
              <button
                type="button" onClick={() => setLihatSandi((v) => !v)}
                aria-label={lihatSandi ? "Sembunyikan kata sandi" : "Tampilkan kata sandi"}
                className="absolute right-4 top-1/2 -translate-y-1/2
                           text-neutral-400 hover:text-black"
              >
                {lihatSandi ? (
                  <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none"
                       stroke="currentColor" strokeWidth="1.7" strokeLinecap="round">
                    <path d="M3 3l18 18" />
                    <path d="M10.6 10.6a2 2 0 002.8 2.8" />
                    <path d="M9.4 5.3A9.6 9.6 0 0112 5c5 0 9 4.5 9 7 0 .9-.6 2.1-1.6 3.3
                             M6.3 6.8C4 8.3 3 10.3 3 12c0 2.5 4 7 9 7 1.4 0 2.6-.3 3.7-.8" />
                  </svg>
                ) : (
                  <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none"
                       stroke="currentColor" strokeWidth="1.7" strokeLinecap="round">
                    <path d="M3 12s3.6-7 9-7 9 7 9 7-3.6 7-9 7-9-7-9-7Z" />
                    <circle cx="12" cy="12" r="2.6" />
                  </svg>
                )}
              </button>
            </div>

            {daftarMode ? (
              <p className="px-2 text-xs text-neutral-400">Minimal 6 karakter.</p>
            ) : (
              <div className="flex justify-end pt-0.5">
                <button type="button" onClick={lupaSandi}
                  className="px-2 text-xs text-neutral-500 hover:text-black
                             hover:underline hover:underline-offset-4">
                  Lupa kata sandi?
                </button>
              </div>
            )}

            {galat && (
              <p className="rounded-xl bg-neutral-100 px-4 py-2.5 text-xs text-black">
                {galat}
              </p>
            )}
            {info && (
              <p className="rounded-xl border border-neutral-300 px-4 py-2.5 text-xs text-neutral-700">
                {info}
              </p>
            )}

            <button
              type="submit" disabled={sibuk}
              className="mt-1 w-full rounded-full bg-black px-5 py-3.5 text-sm font-semibold
                         text-white shadow-sm shadow-black/20 transition
                         hover:bg-neutral-800 active:scale-[0.99]
                         disabled:cursor-not-allowed disabled:bg-neutral-300
                         disabled:shadow-none"
            >
              {sibuk ? "Memproses…" : daftarMode ? "Daftar" : "Masuk"}
            </button>
          </form>

          {/* pemisah */}
          <div className="mt-9 flex items-center gap-4">
            <span className="h-px flex-1 bg-neutral-200" />
            <span className="text-[11px] uppercase tracking-[0.14em] text-neutral-400">
              atau lanjut dengan
            </span>
            <span className="h-px flex-1 bg-neutral-200" />
          </div>

          {/* Login sosial — tampilan saja; OAuth belum dikonfigurasi. */}
          <div className="mt-6 flex justify-center gap-3.5">
            {SOSIAL.map(({ nama, Ikon }) => (
              <button key={nama} type="button"
                onClick={() => {
                  setGalat(null);
                  setInfo(`Masuk dengan ${nama} belum tersedia. Gunakan email & kata sandi dulu ya.`);
                }}
                aria-label={`Masuk dengan ${nama}`}
                className="flex h-[46px] w-[46px] items-center justify-center rounded-full
                           bg-black text-white shadow-sm shadow-black/15 transition
                           hover:-translate-y-0.5 hover:bg-neutral-800 active:translate-y-0">
                <Ikon />
              </button>
            ))}
          </div>

          <p className="mt-9 text-center text-sm text-neutral-500">
            {daftarMode ? "Sudah punya akun? " : "Belum punya akun? "}
            <button
              onClick={() => { setMode(daftarMode ? "masuk" : "daftar"); setGalat(null); setInfo(null); }}
              className="font-semibold text-black underline underline-offset-4"
            >
              {daftarMode ? "Masuk" : "Daftar sekarang"}
            </button>
          </p>
        </div>
      </div>

      {/* --------- PENJELASAN: tampil di KIRI (lg:order-1) ---------
          Menempel penuh ke tepi layar; hanya sisi dalam yang membulat besar. */}
      <div className="hidden lg:order-1 lg:block">
        {/* Gambar mendominasi; hanya judul + deskripsi singkat di bawahnya. */}
        <div className="flex h-full flex-col rounded-r-[3.5rem] bg-neutral-100 px-12 pb-14 pt-12">
          {/* area gambar — mengisi seluruh ruang yang tersisa */}
          <div className="relative min-h-0 flex-1">
            {ILUSTRASI.map((Gambar, i) => (
              <div key={i}
                className={`absolute inset-0 flex items-center justify-center
                            transition-opacity duration-500 ${
                  i === slide ? "opacity-100" : "pointer-events-none opacity-0"}`}
                aria-hidden={i !== slide}>
                {/* dibatasi agar ilustrasi tidak terlalu mendominasi panel */}
                <div className="h-full max-h-[480px] w-[94%] max-w-[620px]">
                  <GambarSlide indeks={i} Cadangan={Gambar} />
                </div>
              </div>
            ))}
          </div>

          {/* judul + deskripsi singkat */}
          {/* Teks sengaja pendek supaya judul & deskripsi masing-masing 1 baris. */}
          <div className="mt-10 min-h-[76px] text-center">
            <h2 className="text-2xl font-bold text-black">{KEMAMPUAN[slide].judul}</h2>
            <p className="mt-2 text-base leading-relaxed text-neutral-600">
              {KEMAMPUAN[slide].isi}
            </p>
          </div>

          {/* titik navigasi — area sentuh diperbesar lewat padding */}
          <div className="mt-7 flex justify-center">
            {KEMAMPUAN.map((k, i) => (
              <button key={k.judul} onClick={() => setSlide(i)}
                aria-label={`Tampilkan ${k.judul}`}
                aria-current={i === slide}
                className="group px-2 py-3">
                <span className={`block h-2 rounded-full transition-all ${
                  i === slide ? "w-7 bg-black"
                              : "w-2 bg-neutral-400 group-hover:bg-neutral-600"}`} />
              </button>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
