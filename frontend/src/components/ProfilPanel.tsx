"use client";

import { useEffect, useState } from "react";
import Pilihan from "@/components/Pilihan";
import { api, type ProfilMasuk, type Ringkasan } from "@/lib/api";

type Props = { onSimpan: (r: Ringkasan) => void };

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

type Isian = {
  nama: string; gender: string; umur: string; tinggi: string; berat: string;
  target_berat: string; aktivitas: string; goal: string; alergi: string;
};

const KOSONG: Isian = {
  nama: "", gender: "pria", umur: "", tinggi: "", berat: "",
  target_berat: "", aktivitas: "sedang", goal: "cutting", alergi: "",
};

export default function ProfilPanel({ onSimpan }: Props) {
  const [form, setForm] = useState<Isian>(KOSONG);
  const [email, setEmail] = useState<string | null>(null);
  const [siap, setSiap] = useState(false);
  const [memuat, setMemuat] = useState(false);
  const [galat, setGalat] = useState<string | null>(null);
  const [sukses, setSukses] = useState(false);

  useEffect(() => {
    let aktif = true;

    async function ambil() {
      try {
        const p = await api.profil();
        return {
          isi: {
            nama: p.nama ?? "", gender: p.gender, umur: String(p.umur),
            tinggi: String(p.tinggi), berat: String(p.berat),
            target_berat: p.target_berat == null ? "" : String(p.target_berat),
            aktivitas: p.aktivitas, goal: p.goal ?? "cutting",
            alergi: (p.alergi ?? []).join(", "),
          } as Isian,
          email: p.email,
          galat: null as string | null,
        };
      } catch (e) {
        return {
          isi: KOSONG, email: null,
          galat: e instanceof Error ? e.message : "Gagal memuat profil",
        };
      }
    }

    ambil().then((h) => {
      if (!aktif) return;
      setForm(h.isi);
      setEmail(h.email);
      setGalat(h.galat);
      setSiap(true);
    });

    return () => { aktif = false; };
  }, []);

  const ubah = (k: keyof Isian, v: string) => {
    setForm((f) => ({ ...f, [k]: v }));
    setSukses(false);
  };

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
        target_berat: form.goal === "stay"
          ? Number(form.berat)
          : form.target_berat ? Number(form.target_berat) : null,
        aktivitas: form.aktivitas as ProfilMasuk["aktivitas"],
        goal: form.goal as ProfilMasuk["goal"],
        alergi: form.alergi.split(",").map((a) => a.trim()).filter(Boolean),
      };
      const hasil = await api.simpanProfil(data);
      onSimpan(hasil.ringkasan);
      setSukses(true);
    } catch (err) {
      setGalat(err instanceof Error ? err.message : "Gagal menyimpan profil");
    } finally {
      setMemuat(false);
    }
  }

  if (!siap) {
    return (
      <div className="flex h-full items-center justify-center rounded-3xl border
                      border-neutral-200 bg-white">
        <p className="text-sm text-neutral-500">Memuat profil…</p>
      </div>
    );
  }

  return (
    <div className="h-full overflow-y-auto rounded-3xl border border-neutral-200 bg-white">
      <div className="mx-auto max-w-2xl px-6 py-10 sm:px-10">
        <h1 className="text-3xl font-bold tracking-tight text-black">Profil</h1>
        <p className="mt-2 text-sm text-neutral-500">
          Mengubah data di sini akan menghitung ulang BMR, TDEE, dan target kalorimu.
        </p>

        {email && (
          <div className="mt-6 rounded-2xl bg-neutral-100 px-4 py-3">
            <p className="text-xs font-semibold uppercase tracking-[0.14em] text-neutral-400">
              Akun
            </p>
            <p className="mt-1 text-sm font-medium text-black">{email}</p>
          </div>
        )}

        <form onSubmit={kirim} className="mt-8 grid grid-cols-1 gap-5 xl:grid-cols-2">
          <div className="xl:col-span-2">
            <label className={labelKelas}>Nama panggilan</label>
            <input className={inputKelas} value={form.nama}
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
              value={form.umur} onChange={(e) => ubah("umur", e.target.value)} />
          </div>

          <div>
            <label className={labelKelas}>Tinggi (cm)</label>
            <input className={inputKelas} type="number" required min={50} max={250}
              step="0.1" value={form.tinggi}
              onChange={(e) => ubah("tinggi", e.target.value)} />
          </div>

          <div>
            <label className={labelKelas}>Berat (kg)</label>
            <input className={inputKelas} type="number" required min={20} max={400}
              step="0.1" value={form.berat}
              onChange={(e) => ubah("berat", e.target.value)} />
          </div>

          <div>
            <label className={labelKelas}>Aktivitas harian</label>
            <Pilihan label="Aktivitas harian" opsi={AKTIVITAS} nilai={form.aktivitas}
              onPilih={(v) => ubah("aktivitas", v)} />
          </div>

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
                onChange={(e) => ubah("target_berat", e.target.value)} placeholder="65" />
            </div>
          )}

          <div>
            <label className={labelKelas}>Alergi Makanan — Opsional</label>
            <input className={inputKelas} value={form.alergi}
              onChange={(e) => ubah("alergi", e.target.value)}
              placeholder="udang, kacang" />
          </div>

          {galat && (
            <p className="rounded-xl bg-neutral-100 px-4 py-3 text-sm text-black xl:col-span-2">
              {galat}
            </p>
          )}
          {sukses && (
            <p className="rounded-xl border border-neutral-300 px-4 py-3 text-sm
                          text-neutral-700 xl:col-span-2">
              Profil tersimpan. Target kalorimu sudah dihitung ulang.
            </p>
          )}

          <div className="xl:col-span-2">
            <button type="submit" disabled={memuat}
              className="w-full rounded-full bg-black px-5 py-3.5 text-sm font-semibold
                         text-white shadow-sm shadow-black/20 transition
                         hover:bg-neutral-800 active:scale-[0.99]
                         disabled:cursor-not-allowed disabled:bg-neutral-300
                         disabled:shadow-none sm:w-auto sm:px-10">
              {memuat ? "Menyimpan…" : "Simpan perubahan"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
