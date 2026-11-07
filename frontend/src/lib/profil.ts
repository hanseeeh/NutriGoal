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
  { nilai: "sangat_ringan", label: "Sangat ringan (tidak pernah olahraga)" },
  { nilai: "ringan", label: "Ringan (1-3x seminggu)" },
  { nilai: "sedang", label: "Sedang (3-5x seminggu)" },
  { nilai: "berat", label: "Berat (hampir tiap hari)" },
] as const;

export const CATATAN_AKTIVITAS: Record<string, string> = {
  sangat_ringan: "Hampir sepanjang hari duduk atau berbaring, dan tidak ada "
    + "olahraga rutin sama sekali.",
  ringan: "Sebagian besar hari duduk, misalnya kerja kantor atau kuliah, "
    + "dengan olahraga ringan 1-3 kali seminggu.",
  sedang: "Olahraga 3-5 kali seminggu, atau pekerjaan yang membuatmu "
    + "banyak berdiri dan berjalan sepanjang hari.",
  berat: "Olahraga berat hampir tiap hari, atau pekerjaan fisik berat "
    + "seperti kerja lapangan dan angkat beban berulang.",
};

export const TUJUAN = [
  { nilai: "cutting", label: "Cutting (turun berat)" },
  { nilai: "stay", label: "Stay (jaga berat)" },
  { nilai: "bulking", label: "Bulking (naik berat)" },
] as const;

export const BULAN = [
  { nilai: "01", label: "Januari" }, { nilai: "02", label: "Februari" },
  { nilai: "03", label: "Maret" }, { nilai: "04", label: "April" },
  { nilai: "05", label: "Mei" }, { nilai: "06", label: "Juni" },
  { nilai: "07", label: "Juli" }, { nilai: "08", label: "Agustus" },
  { nilai: "09", label: "September" }, { nilai: "10", label: "Oktober" },
  { nilai: "11", label: "November" }, { nilai: "12", label: "Desember" },
] as const;

const UMUR_TERTUA = 120;

export function hariDalamBulan(tahun: string, bulan: string): number {
  const t = Number(tahun), b = Number(bulan);
  if (!t || !b) return 31;
  return new Date(t, b, 0).getDate();
}

export function opsiHari(tahun: string, bulan: string) {
  return Array.from({ length: hariDalamBulan(tahun, bulan) }, (_, i) => {
    const n = String(i + 1).padStart(2, "0");
    return { nilai: n, label: String(i + 1) };
  });
}

export type BatasUsia = { umur_min: number; umur_maks: number };

export function opsiTahun(batas: BatasUsia | null) {
  const kini = new Date().getFullYear();
  return Array.from({ length: UMUR_TERTUA }, (_, i) => {
    const tahun = kini - i;
    const t = String(tahun);
    if (!batas) return { nilai: t, label: t };
    const umur_maks = kini - tahun;
    const umur_min = umur_maks - 1;
    const mati = umur_maks < batas.umur_min || umur_min > batas.umur_maks;
    return { nilai: t, label: t, mati };
  });
}

let _batas: Promise<BatasUsia> | null = null;

export function ambilBatasUsia(
  muat: () => Promise<BatasUsia>,
): Promise<BatasUsia> {
  if (!_batas) _batas = muat().catch((e) => { _batas = null; throw e; });
  return _batas;
}

export function pecahTanggal(iso: string) {
  const [tahun = "", bulan = "", hari = ""] = iso.split("-");
  return { tahun, bulan, hari };
}

export function gabungTanggal(tahun: string, bulan: string, hari: string): string {
  if (!tahun || !bulan || !hari) return "";
  const maks = hariDalamBulan(tahun, bulan);
  const h = Math.min(Number(hari), maks);
  return `${tahun}-${bulan}-${String(h).padStart(2, "0")}`;
}

export const BATAS_LAHIR = (() => {
  const kini = new Date();
  const geser = (tahun: number) => {
    const d = new Date(kini);
    d.setFullYear(d.getFullYear() - tahun);
    return d.toISOString().slice(0, 10);
  };
  return { paling_tua: geser(120), paling_muda: geser(1) };
})();

export type Isian = {
  nama: string; gender: string; tanggal_lahir: string; tinggi: string;
  berat: string; target_berat: string; aktivitas: string; goal: string;
  alergi: string;
};

export const ISIAN_KOSONG: Isian = {
  nama: "", gender: "pria", tanggal_lahir: "", tinggi: "", berat: "",
  target_berat: "", aktivitas: "sedang", goal: "cutting", alergi: "",
};

export const BATAS = {
  tinggi: { min: 50, maks: 250, satuan: "cm" },
  berat: { min: 20, maks: 400, satuan: "kg" },
  target_berat: { min: 20, maks: 400, satuan: "kg" },
} as const;

export type Galat = Partial<Record<keyof Isian, string>>;

export const BIDANG_LANGKAH: (keyof Isian)[][] = [
  ["nama", "gender", "tanggal_lahir"],
  ["tinggi", "berat", "aktivitas"],
  ["goal", "target_berat"],
];

function periksaAngka(teks: string, nama: keyof typeof BATAS,
                      label: string): string | null {
  const b = BATAS[nama];
  const n = Number(teks);
  if (!teks.trim()) return `${label} wajib diisi.`;
  if (!Number.isFinite(n)) return `${label} harus berupa angka.`;
  if (n < b.min) return `${label} minimal ${b.min} ${b.satuan}.`;
  if (n > b.maks) return `${label} maksimal ${b.maks} ${b.satuan}.`;
  return null;
}

export function periksaBidang(form: Isian, k: keyof Isian): string | null {
  if (k === "nama") {
    if (!form.nama.trim()) return "Nama panggilan wajib diisi.";
    if (form.nama.trim().length > 40) return "Nama panggilan maksimal 40 huruf.";
    return null;
  }
  if (k === "tanggal_lahir") {
    const { tahun, bulan, hari } = pecahTanggal(form.tanggal_lahir);
    if (!tahun || !bulan || !hari) return "Lengkapi tanggal, bulan, dan tahun lahir.";
    return null;
  }
  if (k === "tinggi") return periksaAngka(form.tinggi, "tinggi", "Tinggi badan");
  if (k === "berat") return periksaAngka(form.berat, "berat", "Berat badan");
  if (k === "target_berat") {
    if (form.goal === "stay" || !form.target_berat.trim()) return null;
    return periksaAngka(form.target_berat, "target_berat", "Target berat");
  }
  return null;
}

export function periksaIsian(form: Isian, bidang: (keyof Isian)[]): Galat {
  const galat: Galat = {};
  for (const k of bidang) {
    const pesan = periksaBidang(form, k);
    if (pesan) galat[k] = pesan;
  }
  return galat;
}

export function keProfilMasuk(form: Isian): ProfilMasuk {
  return {
    nama: form.nama.trim(),
    gender: form.gender as ProfilMasuk["gender"],
    tanggal_lahir: form.tanggal_lahir,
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
