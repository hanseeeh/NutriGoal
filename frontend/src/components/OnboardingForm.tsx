"use client";

import { useState } from "react";
import { ILUSTRASI_ONBOARDING } from "@/components/IlustrasiOnboarding";
import Pilihan from "@/components/Pilihan";
import { api, type ProfilMasuk } from "@/lib/api";

import type { Rujukan } from "@/lib/api";

type Props = {
  onSelesai: (sambutan: string[], rujukan: Rujukan | null) => void;
  onKeluar: () => void;
};

const inputKelas =
  "w-full rounded-2xl border border-neutral-200 bg-neutral-50 px-4 py-3.5 text-base " +
  "text-black placeholder-neutral-400 outline-none transition " +
  "focus:border-neutral-900 focus:bg-white focus:ring-4 focus:ring-black/5";
const labelKelas = "mb-2 block text-sm font-semibold text-neutral-700";

const GENDER = [
  { nilai: "pria", label: "Pria" },
  { nilai: "wanita", label: "Wanita" },
] as const;

const AKTIVITAS = [
  { nilai: "ringan", label: "Ringan (jarang olahraga)" },
  { nilai: "sedang", label: "Sedang (3-5x seminggu)" },
  { nilai: "berat", label: "Berat (hampir tiap hari)" },
] as const;

const TUJUAN = [
  { nilai: "cutting", label: "Cutting (turun berat)" },
  { nilai: "stay", label: "Stay (jaga berat)" },
  { nilai: "bulking", label: "Bulking (naik berat)" },
] as const;

const LANGKAH = [
  { judul: "Kenalan dulu", info: "Dipakai untuk menyapamu dan menghitung BMR." },
  { judul: "Ukuran tubuh", info: "Dasar perhitungan kebutuhan kalori harianmu." },
  { judul: "Tujuan kamu", info: "Menentukan target kalori harian dan saran menunya." },
];

export default function OnboardingForm({ onSelesai, onKeluar }: Props) {
  const [langkah, setLangkah] = useState(0);
  const [form, setForm] = useState({
    nama: "", gender: "pria", umur: "", tinggi: "", berat: "",
    target_berat: "", aktivitas: "sedang", goal: "cutting", alergi: "",
  });
  const [memuat, setMemuat] = useState(false);
  const [galat, setGalat] = useState<string | null>(null);

  const ubah = (k: string, v: string) => setForm((f) => ({ ...f, [k]: v }));
  const terakhir = langkah === LANGKAH.length - 1;
  const Gambar = ILUSTRASI_ONBOARDING[langkah];

  async function kirim(e: React.FormEvent) {
    e.preventDefault();
    setGalat(null);
    if (!terakhir) {
      setLangkah((l) => l + 1);
      return;
    }
    setMemuat(true);
    try {
      const data: ProfilMasuk = {
        nama: form.nama.trim() || "kamu",
        gender: form.gender as ProfilMasuk["gender"],
        umur: Number(form.umur),
        tinggi: Number(form.tinggi),
        berat: Number(form.berat),
        target_berat: form.goal === "stay"
          ? Number(form.berat)
          : form.target_berat ? Number(form.target_berat) : null,
        aktivitas: form.aktivitas as ProfilMasuk["aktivitas"],
        goal: form.goal as ProfilMasuk["goal"],
        alergi: form.alergi.split(",").map((a) => a.trim()).filter(Boolean),
      };
      const hasil = await api.simpanProfil(data);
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
                <div className="sm:col-span-2">
                  <label className={labelKelas}>Nama panggilan</label>
                  <input className={inputKelas} value={form.nama} autoFocus
                    onChange={(e) => ubah("nama", e.target.value)} placeholder="Budi" />
                </div>

                <div>
                  <label className={labelKelas}>Jenis kelamin</label>
                  <Pilihan label="Jenis kelamin" opsi={GENDER} nilai={form.gender}
                    onPilih={(v) => ubah("gender", v)} />
                </div>

                <div>
                  <label className={labelKelas}>Umur (tahun)</label>
                  <input className={inputKelas} type="number" required min={1} max={120}
                    value={form.umur} onChange={(e) => ubah("umur", e.target.value)}
                    placeholder="25" />
                </div>
              </>
            )}

            {langkah === 1 && (
              <>
                <div>
                  <label className={labelKelas}>Tinggi (cm)</label>
                  <input className={inputKelas} type="number" required min={50} max={250}
                    step="0.1" autoFocus value={form.tinggi}
                    onChange={(e) => ubah("tinggi", e.target.value)} placeholder="175" />
                </div>

                <div>
                  <label className={labelKelas}>Berat (kg)</label>
                  <input className={inputKelas} type="number" required min={20} max={400}
                    step="0.1" value={form.berat}
                    onChange={(e) => ubah("berat", e.target.value)} placeholder="70" />
                </div>

                <div className="sm:col-span-2">
                  <label className={labelKelas}>Aktivitas harian</label>
                  <Pilihan label="Aktivitas harian" opsi={AKTIVITAS} nilai={form.aktivitas}
                    onPilih={(v) => ubah("aktivitas", v)} />
                </div>
              </>
            )}

            {langkah === 2 && (
              <>
                <div>
                  <label className={labelKelas}>Tujuan</label>
                  <Pilihan label="Tujuan" opsi={TUJUAN} nilai={form.goal}
                    onPilih={(v) => ubah("goal", v)} />
                </div>

                {form.goal === "stay" ? (
                  <div>
                    <label className={labelKelas}>Target Berat (Kg)</label>
                    <p className="rounded-xl bg-neutral-100 px-4 py-3 text-sm text-neutral-600">
                      Targetmu beratmu sekarang{form.berat ? `, ${form.berat} kg` : ""}.
                    </p>
                  </div>
                ) : (
                  <div>
                    <label className={labelKelas}>Target Berat (Kg) — Opsional</label>
                    <input className={inputKelas} type="number" min={20} max={400} step="0.1"
                      value={form.target_berat}
                      onChange={(e) => ubah("target_berat", e.target.value)}
                      placeholder="65" />
                  </div>
                )}

                <div className="sm:col-span-2">
                  <label className={labelKelas}>Alergi Makanan — Opsional</label>
                  <input className={inputKelas} value={form.alergi}
                    onChange={(e) => ubah("alergi", e.target.value)}
                    placeholder="udang, kacang" />
                </div>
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
