import type { ProfilMasuk } from "@/lib/api";

export const inputKelas =
  "w-full rounded-2xl border border-neutral-200 bg-neutral-50 px-4 py-3.5 text-base " +
  "text-black placeholder-neutral-400 outline-none transition " +
  "focus:border-neutral-900 focus:bg-white focus:ring-4 focus:ring-black/5";

export const labelKelas = "mb-2 block text-sm font-semibold text-neutral-700";

export const GENDER = [
  { nilai: "pria", label: "Pria" },
  { nilai: "wanita", label: "Wanita" },
] as const;

export const AKTIVITAS = [
  { nilai: "ringan", label: "Ringan (jarang olahraga)" },
  { nilai: "sedang", label: "Sedang (3-5x seminggu)" },
  { nilai: "berat", label: "Berat (hampir tiap hari)" },
] as const;

export const TUJUAN = [
  { nilai: "cutting", label: "Cutting (turun berat)" },
  { nilai: "stay", label: "Stay (jaga berat)" },
  { nilai: "bulking", label: "Bulking (naik berat)" },
] as const;

export type Isian = {
  nama: string; gender: string; umur: string; tinggi: string; berat: string;
  target_berat: string; aktivitas: string; goal: string; alergi: string;
};

export const ISIAN_KOSONG: Isian = {
  nama: "", gender: "pria", umur: "", tinggi: "", berat: "",
  target_berat: "", aktivitas: "sedang", goal: "cutting", alergi: "",
};

export function keProfilMasuk(form: Isian): ProfilMasuk {
  return {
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
}
