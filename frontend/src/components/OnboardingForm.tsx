"use client";

import { useState } from "react";
import { ILUSTRASI_ONBOARDING } from "@/components/IlustrasiOnboarding";
import {
  IsianAktivitas, IsianAlergi, IsianBerat, IsianGender, IsianNama,
  IsianTargetBerat, IsianTinggi, IsianTujuan, IsianUmur,
} from "@/components/IsianProfil";
import { api } from "@/lib/api";
import { ISIAN_KOSONG, keProfilMasuk, type Isian } from "@/lib/profil";

import type { Rujukan } from "@/lib/api";

type Props = {
  onSelesai: (sambutan: string[], rujukan: Rujukan | null) => void;
  onKeluar: () => void;
};

const LANGKAH = [
  { judul: "Kenalan dulu", info: "Dipakai untuk menyapamu dan menghitung BMR." },
  { judul: "Ukuran tubuh", info: "Dasar perhitungan kebutuhan kalori harianmu." },
  { judul: "Tujuan kamu", info: "Menentukan target kalori harian dan saran menunya." },
];

export default function OnboardingForm({ onSelesai, onKeluar }: Props) {
  const [langkah, setLangkah] = useState(0);
  const [form, setForm] = useState<Isian>(ISIAN_KOSONG);
  const [memuat, setMemuat] = useState(false);
  const [galat, setGalat] = useState<string | null>(null);

  const ubah = (k: keyof Isian, v: string) => setForm((f) => ({ ...f, [k]: v }));
  const terakhir = langkah === LANGKAH.length - 1;
  const Gambar = ILUSTRASI_ONBOARDING[langkah];
  const bidang = { form, ubah };

  async function kirim(e: React.FormEvent) {
    e.preventDefault();
    setGalat(null);
    if (!terakhir) {
      setLangkah((l) => l + 1);
      return;
    }
    setMemuat(true);
    try {
      const hasil = await api.simpanProfil(keProfilMasuk(form));
      onSelesai(hasil.sambutan, hasil.layak ? null : hasil.rujukan);
    } catch (err) {
      setGalat(err instanceof Error ? err.message : "Gagal menghubungi server");
    } finally {
      setMemuat(false);
    }
  }

  return (
    <div className="grid min-h-screen grid-cols-1 bg-white lg:grid-cols-2">
      <div className="hidden lg:block">
        <div className="flex h-full flex-col justify-center rounded-r-[3.5rem]
                        bg-neutral-100 px-14 py-16">
          <div className="mx-auto h-[300px] w-full max-w-[560px]">
            <Gambar tinggi={form.tinggi} berat={form.berat}
                    target={form.target_berat} />
          </div>
          <p className="mx-auto mt-12 max-w-[26rem] text-center text-lg leading-relaxed
                        text-neutral-600">
            {LANGKAH[langkah].info}
          </p>
        </div>
      </div>

      <div className="flex items-center justify-center px-6 py-14">
        <div className="w-full max-w-[460px]">
          <p className="text-[11px] font-semibold uppercase tracking-[0.22em]
                        text-neutral-400">
            Langkah {langkah + 1} dari {LANGKAH.length}
          </p>
          <h1 className="mt-3 text-[2.4rem] font-bold leading-[1.1] tracking-tight text-black">
            {LANGKAH[langkah].judul}
          </h1>
          <p className="mt-3 text-base leading-relaxed text-neutral-500 lg:hidden">
            {LANGKAH[langkah].info}
          </p>

          <div className="mt-7 flex gap-2">
            {LANGKAH.map((l, i) => (
              <span key={l.judul}
                className={`h-1.5 flex-1 rounded-full transition-colors ${
                  i <= langkah ? "bg-black" : "bg-neutral-200"}`} />
            ))}
          </div>

          <form onSubmit={kirim} className="mt-8 grid grid-cols-1 gap-5 sm:grid-cols-2">
            {langkah === 0 && (
              <>
                <IsianNama {...bidang} kelas="sm:col-span-2" autoFocus />
                <IsianGender {...bidang} />
                <IsianUmur {...bidang} placeholder="25" />
              </>
            )}

            {langkah === 1 && (
              <>
                <IsianTinggi {...bidang} placeholder="175" autoFocus />
                <IsianBerat {...bidang} placeholder="70" />
                <IsianAktivitas {...bidang} kelas="sm:col-span-2" />
              </>
            )}

            {langkah === 2 && (
              <>
                <IsianTujuan {...bidang} />
                <IsianTargetBerat {...bidang} />
                <IsianAlergi {...bidang} kelas="sm:col-span-2" />
              </>
            )}

            {galat && (
              <p className="rounded-xl bg-neutral-100 px-4 py-3 text-sm text-black
                            sm:col-span-2">
                {galat}
              </p>
            )}

            <div className="mt-1 flex gap-3 sm:col-span-2">
              {langkah > 0 && (
                <button type="button" disabled={memuat}
                  onClick={() => { setGalat(null); setLangkah((l) => l - 1); }}
                  className="rounded-full border border-neutral-300 px-7 py-3.5 text-sm
                             font-semibold text-neutral-700 transition
                             hover:border-black hover:text-black
                             disabled:cursor-not-allowed disabled:text-neutral-400">
                  Kembali
                </button>
              )}
              <button type="submit" disabled={memuat}
                className="flex-1 rounded-full bg-black px-5 py-3.5 text-sm font-semibold
                           text-white shadow-sm shadow-black/20 transition
                           hover:bg-neutral-800 active:scale-[0.99]
                           disabled:cursor-not-allowed disabled:bg-neutral-300
                           disabled:shadow-none">
                {memuat
                  ? "Menghitung target & menyiapkan saran…"
                  : terakhir ? "Mulai" : "Lanjut"}
              </button>
            </div>

            {memuat && (
              <p className="text-center text-xs text-neutral-500 sm:col-span-2">
                Butuh ±15 detik karena jawaban dirangkai LLM lokal.
              </p>
            )}
          </form>

          <p className="mt-10 text-center text-sm text-neutral-500">
            Bukan akunmu?{" "}
            <button onClick={onKeluar}
              className="font-semibold text-black underline underline-offset-4">
              Keluar
            </button>
          </p>
        </div>
      </div>
    </div>
  );
}
