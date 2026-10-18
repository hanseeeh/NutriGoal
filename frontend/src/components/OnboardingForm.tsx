"use client";

import { useState } from "react";
import { api, type ProfilMasuk } from "@/lib/api";

type Props = { onSelesai: (id: string, sambutan: string[]) => void };

const inputKelas =
  "w-full rounded-lg border border-neutral-300 bg-white px-3 py-2 text-sm " +
  "text-neutral-900 outline-none focus:border-red-500 focus:ring-1 focus:ring-red-500";
const labelKelas = "mb-1 block text-xs font-semibold text-neutral-600";

export default function OnboardingForm({ onSelesai }: Props) {
  const [form, setForm] = useState({
    nama: "", gender: "pria", umur: "", tinggi: "", berat: "",
    target_berat: "", aktivitas: "sedang", goal: "cutting", alergi: "",
  });
  const [memuat, setMemuat] = useState(false);
  const [galat, setGalat] = useState<string | null>(null);

  const ubah = (k: string, v: string) => setForm((f) => ({ ...f, [k]: v }));

  async function kirim(e: React.FormEvent) {
    e.preventDefault();
    setGalat(null);
    setMemuat(true);
    try {
      const data: ProfilMasuk = {
        nama: form.nama.trim() || "kamu",
        gender: form.gender as ProfilMasuk["gender"],
        umur: Number(form.umur),
        tinggi: Number(form.tinggi),
        berat: Number(form.berat),
        target_berat: form.target_berat ? Number(form.target_berat) : null,
        aktivitas: form.aktivitas as ProfilMasuk["aktivitas"],
        goal: form.goal as ProfilMasuk["goal"],
        alergi: form.alergi.split(",").map((a) => a.trim()).filter(Boolean),
      };
      const hasil = await api.buatPengguna(data);
      onSelesai(hasil.pengguna_id, hasil.sambutan);
    } catch (err) {
      setGalat(err instanceof Error ? err.message : "Gagal menghubungi server");
    } finally {
      setMemuat(false);
    }
  }

  return (
    <div className="mx-auto w-full max-w-2xl px-4 py-10">
      <h2 className="text-2xl font-bold text-neutral-900">Data Diri</h2>
      <p className="mt-1 text-sm text-neutral-500">
        Dipakai menghitung kebutuhan kalori harianmu (BMR, TDEE, target, makro).
      </p>

      <form onSubmit={kirim} className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div className="sm:col-span-2">
          <label className={labelKelas}>Nama panggilan</label>
          <input className={inputKelas} value={form.nama}
            onChange={(e) => ubah("nama", e.target.value)} placeholder="Budi" />
        </div>

        <div>
          <label className={labelKelas}>Jenis kelamin</label>
          <select className={inputKelas} value={form.gender}
            onChange={(e) => ubah("gender", e.target.value)}>
            <option value="pria">Pria</option>
            <option value="wanita">Wanita</option>
          </select>
        </div>

        <div>
          <label className={labelKelas}>Umur (tahun)</label>
          <input className={inputKelas} type="number" required min={1} max={120}
            value={form.umur} onChange={(e) => ubah("umur", e.target.value)} placeholder="25" />
        </div>

        <div>
          <label className={labelKelas}>Tinggi (cm)</label>
          <input className={inputKelas} type="number" required min={50} max={250} step="0.1"
            value={form.tinggi} onChange={(e) => ubah("tinggi", e.target.value)} placeholder="175" />
        </div>

        <div>
          <label className={labelKelas}>Berat (kg)</label>
          <input className={inputKelas} type="number" required min={20} max={400} step="0.1"
            value={form.berat} onChange={(e) => ubah("berat", e.target.value)} placeholder="70" />
        </div>

        <div>
          <label className={labelKelas}>Target berat (kg) — opsional</label>
          <input className={inputKelas} type="number" min={20} max={400} step="0.1"
            value={form.target_berat} onChange={(e) => ubah("target_berat", e.target.value)}
            placeholder="65" />
        </div>

        <div>
          <label className={labelKelas}>Tingkat aktivitas</label>
          <select className={inputKelas} value={form.aktivitas}
            onChange={(e) => ubah("aktivitas", e.target.value)}>
            <option value="ringan">Ringan (jarang olahraga)</option>
            <option value="sedang">Sedang (3-5x seminggu)</option>
            <option value="berat">Berat (hampir tiap hari)</option>
          </select>
        </div>

        <div>
          <label className={labelKelas}>Tujuan</label>
          <select className={inputKelas} value={form.goal}
            onChange={(e) => ubah("goal", e.target.value)}>
            <option value="cutting">Cutting (turun berat)</option>
            <option value="bulking">Bulking (naik berat)</option>
          </select>
        </div>

        <div>
          <label className={labelKelas}>Alergi — pisahkan dengan koma</label>
          <input className={inputKelas} value={form.alergi}
            onChange={(e) => ubah("alergi", e.target.value)} placeholder="udang, kacang" />
        </div>

        {galat && (
          <p className="sm:col-span-2 rounded-lg bg-red-50 px-3 py-2 text-sm text-red-700">
            {galat}
          </p>
        )}

        <div className="sm:col-span-2">
          <button type="submit" disabled={memuat}
            className="w-full rounded-lg bg-red-700 px-4 py-2.5 text-sm font-semibold text-white
                       hover:bg-red-800 disabled:cursor-not-allowed disabled:bg-neutral-400">
            {memuat ? "Menghitung target & menyiapkan saran…" : "Mulai"}
          </button>
          {memuat && (
            <p className="mt-2 text-center text-xs text-neutral-500">
              Butuh ±15 detik karena jawaban dirangkai LLM lokal.
            </p>
          )}
        </div>
      </form>
    </div>
  );
}
