'use client';

import { useEffect, useState } from "react";

type Props = { onTutup: () => void };

const HALAMAN = ["Yang perlu diperhatikan", "Apa itu NutriGoal",
                 "Cara menggunakannya"] as const;

const LANGKAH = [
  {
    judul: "Lengkapi data dirimu",
    isi: "Saat pertama masuk kamu mengisi nama, jenis kelamin, tanggal lahir, "
      + "tinggi, berat, tingkat aktivitas, dan tujuan. Dari situ NutriGoal "
      + "menghitung BMR, TDEE, dan target kalori harianmu.",
  },
  {
    judul: "Laporkan makanan dengan kalimat biasa",
    isi: "Tulis apa adanya, misalnya “gua abis makan nasi goreng 1 porsi” "
      + "atau “sarapan bubur ayam tadi pagi”. Tidak perlu memilih dari "
      + "daftar panjang.",
  },
  {
    judul: "Catat olahragamu juga",
    isi: "Misalnya “tadi lari 30 menit”. Kalori yang terbakar dihitung "
      + "dari nilai MET olahraga tersebut dan berat badanmu.",
  },
  {
    judul: "Pantau sisa kalorimu",
    isi: "Panel ringkasan di sebelah kanan menampilkan kalori masuk, kalori "
      + "terbakar, dan sisa jatah hari ini. Ikon ⓘ di tiap istilah "
      + "menjelaskan artinya.",
  },
  {
    judul: "Minta saran kalau bingung",
    isi: "Tanya hal seperti “makan apa untuk sisa kaloriku” atau "
      + "“buatkan meal plan”, dan NutriGoal menyusun pilihan yang "
      + "muat di sisa kalorimu.",
  },
];

export default function BantuanDialog({ onTutup }: Props) {
  const [halaman, setHalaman] = useState(0);
  const terakhir = halaman === HALAMAN.length - 1;

  useEffect(() => {
    const tombol = (e: KeyboardEvent) => { if (e.key === "Escape") onTutup(); };
    document.addEventListener("keydown", tombol);
    return () => document.removeEventListener("keydown", tombol);
  }, [onTutup]);

  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-black/40
                    p-0 backdrop-blur-sm sm:items-center sm:p-6"
      onClick={onTutup}>
      <div role="dialog" aria-modal aria-labelledby="judul-bantuan"
        onClick={(e) => e.stopPropagation()}
        className="muncul muncul-tampil flex h-[88vh] w-full max-w-xl flex-col
                   rounded-t-3xl bg-white shadow-2xl sm:h-[34rem] sm:rounded-3xl">
        <div className="flex items-start justify-between gap-4 p-6 pb-4">
          <div>
            <p className="text-[10px] font-semibold uppercase tracking-[0.14em]
                          text-neutral-400">
              Bantuan &middot; {halaman + 1} dari {HALAMAN.length}
            </p>
            <h2 id="judul-bantuan"
              className="mt-1 text-lg font-bold tracking-tight text-black">
              {HALAMAN[halaman]}
            </h2>
          </div>
          <button type="button" onClick={onTutup} aria-label="Tutup bantuan"
            className="shrink-0 rounded-full p-2 text-neutral-400 transition
                       hover:bg-neutral-100 hover:text-black">
            <svg viewBox="0 0 24 24" aria-hidden className="h-5 w-5" fill="none"
                 stroke="currentColor" strokeWidth="2.2" strokeLinecap="round">
              <path d="m6 6 12 12M18 6 6 18" />
            </svg>
          </button>
        </div>

        <div className="flex gap-1.5 px-6" role="tablist" aria-label="Bagian bantuan">
          {HALAMAN.map((nama, i) => (
            <button key={nama} type="button" role="tab" aria-selected={i === halaman}
              aria-label={nama} onClick={() => setHalaman(i)}
              className={`h-1.5 flex-1 rounded-full transition-colors ${
                i === halaman ? "bg-black" : "bg-neutral-200 hover:bg-neutral-300"}`} />
          ))}
        </div>

        <div className="flex-1 overflow-y-auto overscroll-contain p-6">
          {halaman === 0 && <Perhatian />}
          {halaman === 1 && <Perkenalan />}
          {halaman === 2 && <Panduan />}
        </div>

        <div className="flex gap-3 border-t border-neutral-200 p-6 pt-4">
          {halaman > 0 && (
            <button type="button" onClick={() => setHalaman((h) => h - 1)}
              className="rounded-full border border-neutral-300 px-7 py-3.5 text-sm
                         font-semibold text-neutral-700 transition
                         hover:border-black hover:text-black">
              Kembali
            </button>
          )}
          <button type="button"
            onClick={() => terakhir ? onTutup() : setHalaman((h) => h + 1)}
            className="flex-1 rounded-full bg-black px-5 py-3.5 text-sm
                       font-semibold text-white shadow-sm shadow-black/20
                       transition hover:bg-neutral-800 active:scale-[0.99]">
            {terakhir ? "Mengerti" : "Lanjut"}
          </button>
        </div>
      </div>
    </div>
  );
}

function Perhatian() {
  return (
    <ul className="space-y-3.5 text-sm leading-relaxed text-neutral-600">
      <li className="rounded-2xl bg-neutral-100 p-4">
        Semua angka di NutriGoal adalah <strong className="font-semibold
        text-black">perkiraan, bukan nilai pasti</strong>. Pakai sebagai
        pedoman, bukan patokan utama.
      </li>
      <li className="rounded-2xl bg-neutral-100 p-4">
        Kalori makanan diambil dari tabel komposisi pangan dan kalori olahraga
        dari nilai MET, jadi hasilnya bisa berbeda dari kondisi tubuhmu yang
        sebenarnya.
      </li>
      <li className="rounded-2xl bg-neutral-100 p-4">
        NutriGoal <strong className="font-semibold text-black">bukan pengganti
        nasihat tenaga kesehatan</strong>. Perhitungannya hanya untuk orang
        dewasa sehat. Kalau kamu punya kondisi medis tertentu, sedang hamil
        atau menyusui, bicarakan dulu dengan dokter atau ahli gizi.
      </li>
      <li className="rounded-2xl bg-neutral-100 p-4">
        Daftar alergi menyaring menu berdasarkan nama bahannya, jadi makanan
        olahan yang namanya tidak menyebut bahan itu bisa lolos. Tetap periksa
        sendiri sebelum makan.
      </li>
    </ul>
  );
}

function Perkenalan() {
  return (
    <div className="space-y-4 text-sm leading-relaxed text-neutral-600">
      <p>
        NutriGoal adalah asisten pencatat makanan dan pelatih diet yang kamu
        ajak bicara dengan bahasa sehari-hari. Kamu cukup menulis apa yang kamu
        makan, dan NutriGoal yang mengurus perhitungannya.
      </p>
      <p className="rounded-2xl bg-neutral-100 p-4">
        <strong className="font-semibold text-black">Angkanya tidak dikarang
        oleh AI.</strong> Kalori diambil dari basis data komposisi pangan, dan
        target harian dihitung dengan rumus gizi yang baku. AI hanya bertugas
        memahami kalimatmu dan merangkai jawabannya, sehingga angka yang kamu
        terima selalu berasal dari sumber yang sama.
      </p>
      <div>
        <p className="font-semibold text-black">Yang bisa dilakukan</p>
        <ul className="mt-2 space-y-1.5">
          <li>Mencatat makanan dan olahraga lewat percakapan biasa.</li>
          <li>Menghitung kebutuhan kalori dan gizi harianmu.</li>
          <li>Memantau sisa jatah kalori hari ini.</li>
          <li>Menyusun saran menu yang muat di sisa kalorimu.</li>
        </ul>
      </div>
    </div>
  );
}

function Panduan() {
  return (
    <ol className="space-y-4">
      {LANGKAH.map((l, i) => (
        <li key={l.judul} className="flex gap-3.5">
          <span className="flex h-7 w-7 shrink-0 items-center justify-center
                           rounded-full bg-black text-xs font-bold text-white">
            {i + 1}
          </span>
          <div>
            <p className="text-sm font-semibold text-black">{l.judul}</p>
            <p className="mt-1 text-sm leading-relaxed text-neutral-600">
              {l.isi}
            </p>
          </div>
        </li>
      ))}
    </ol>
  );
}
