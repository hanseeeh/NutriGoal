const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";
const KUNCI_TOKEN = "nutrigoal_token";

export const token = {
  ambil: () => (typeof window === "undefined" ? null : localStorage.getItem(KUNCI_TOKEN)),
  simpan: (t: string) => localStorage.setItem(KUNCI_TOKEN, t),
  hapus: () => localStorage.removeItem(KUNCI_TOKEN),
};

export type Ringkasan = {
  total_makan: number;
  total_olahraga: number;
  net_kalori: number;
  target_kalori: number | null;
  sisa_kalori: number | null;
  bmr: number | null;
  tdee: number | null;
  protein_g: number | null;
  lemak_g: number | null;
  karbo_g: number | null;
  goal: string | null;
};

export type ProfilMasuk = {
  nama: string;
  gender: "pria" | "wanita";
  tanggal_lahir: string;
  tinggi: number;
  berat: number;
  target_berat?: number | null;
  aktivitas: "sangat_ringan" | "ringan" | "sedang" | "berat";
  goal?: "cutting" | "stay" | "bulking" | null;
  alergi: string[];
};

export type Profil = ProfilMasuk & { email: string | null; umur: number };

export type HariRiwayat = {
  tanggal: string;
  total_makan: number;
  total_olahraga: number;
  net_kalori: number;
  target_kalori: number | null;
  selisih: number | null;
};

export type RincianHari = {
  tanggal: string;
  catatan_makan: CatatanMakan[];
  catatan_olahraga: CatatanOlahraga[];
  total_makan: number;
  total_olahraga: number;
  net_kalori: number;
  target_kalori: number | null;
  ditutup: boolean;
};

export type CatatanMakan = { id?: string; nama: string; kalori: number; porsi: number };
export type CatatanOlahraga = {
  id?: string;
  nama: string;
  durasi_jam: number;
  kalori: number;
};
export type Rujukan = {
  kategori: string; alasan: string; bmi: number | null; pesan: string;
};

export type Pesan = {
  peran: "pengguna" | "asisten";
  teks: string;
  opsi?: string[];
};

export type HariPercakapan = {
  tanggal: string;
  jumlah: number;
  cuplikan: string;
};

export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message);
  }
}

const PESAN_SESI_HABIS = "Sesi kamu sudah berakhir. Silakan masuk lagi.";

let saatSesiHabis: (() => void) | null = null;

export function daftarkanSesiHabis(penangan: (() => void) | null) {
  saatSesiHabis = penangan;
}

async function minta<T>(jalur: string, init?: RequestInit): Promise<T> {
  const t = token.ambil();
  let res: Response;
  try {
    res = await fetch(`${BASE}${jalur}`, {
      ...init,
      headers: {
        "Content-Type": "application/json",
        ...(t ? { Authorization: `Bearer ${t}` } : {}),
        ...(init?.headers ?? {}),
      },
    });
  } catch {
    throw new ApiError(
      "Tidak bisa menghubungi server NutriGoal. Pastikan server backend " +
      "sedang berjalan, lalu coba lagi.", 0);
  }
  if (res.status === 401 && t) {
    token.hapus();
    saatSesiHabis?.();
    throw new ApiError(PESAN_SESI_HABIS, 401);
  }
  if (!res.ok) {
    let pesan = `${res.status} ${res.statusText}`;
    try {
      const j = await res.json();
      if (j?.detail) pesan = typeof j.detail === "string" ? j.detail : pesan;
    } catch {
      pesan = `${res.status} ${res.statusText}`;
    }
    throw new ApiError(pesan, res.status);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => minta<{ status: string; db: boolean; model: boolean }>("/api/health"),

  daftar: (email: string, sandi: string, captcha_token?: string) =>
    minta<{ token: string | null; punya_profil: boolean; pesan: string }>(
      "/api/auth/daftar",
      { method: "POST", body: JSON.stringify({ email, sandi, captcha_token }) }),

  masuk: (email: string, sandi: string, captcha_token?: string) =>
    minta<{ token: string; punya_profil: boolean }>(
      "/api/auth/masuk",
      { method: "POST", body: JSON.stringify({ email, sandi, captcha_token }) }),

  lupaSandi: (email: string) =>
    minta<{ pesan: string }>("/api/auth/lupa-sandi", {
      method: "POST", body: JSON.stringify({ email }),
    }),

  saya: () =>
    minta<{
      email: string | null; nama: string | null; punya_profil: boolean;
      ringkasan: Ringkasan | null; layak: boolean; rujukan: Rujukan | null;
    }>("/api/saya"),

  profil: () => minta<Profil>("/api/profil"),

  riwayat: () => minta<{ riwayat: HariRiwayat[] }>("/api/riwayat"),

  rincianHari: (tanggal: string) =>
    minta<RincianHari>(`/api/riwayat/${tanggal}`),

  batasUsia: () => minta<{ umur_min: number; umur_maks: number }>("/api/batas-usia"),

  cekKelayakan: (k: { tanggal_lahir: string; tinggi?: number; berat?: number }) =>
    minta<{ layak: boolean; rujukan: Rujukan | null }>(
      "/api/kelayakan", { method: "POST", body: JSON.stringify(k) }),

  simpanProfil: (p: ProfilMasuk) =>
    minta<{
      layak: boolean; sambutan: string[]; ringkasan: Ringkasan;
      peringatan: string | null; rujukan: Rujukan | null;
    }>(
      "/api/profil", { method: "POST", body: JSON.stringify(p) }),

  chat: (teks: string) =>
    minta<{
      balasan: string; pesan?: string[]; opsi?: string[]; ringkasan: Ringkasan;
    }>("/api/chat", {
      method: "POST", body: JSON.stringify({ teks }),
    }),

  hapusCatatanMakan: (id: string) =>
    minta<{
      ringkasan: Ringkasan;
      catatan_makan: CatatanMakan[];
      catatan_olahraga: CatatanOlahraga[];
    }>(`/api/catatan/makan/${id}`, { method: "DELETE" }),

  hapusCatatanOlahraga: (id: string) =>
    minta<{
      ringkasan: Ringkasan;
      catatan_makan: CatatanMakan[];
      catatan_olahraga: CatatanOlahraga[];
    }>(`/api/catatan/olahraga/${id}`, { method: "DELETE" }),

  dashboard: () =>
    minta<{
      ringkasan: Ringkasan;
      catatan_makan: CatatanMakan[];
      catatan_olahraga: CatatanOlahraga[];
      profil: { nama: string | null; berat: number | null; target_berat: number | null };
    }>("/api/dashboard"),

  saran: () => minta<{ saran: string | null }>("/api/saran"),

  percakapan: (tanggal?: string) =>
    minta<{ tanggal: string; pesan: Pesan[] }>(
      tanggal ? `/api/percakapan?tanggal=${tanggal}` : "/api/percakapan"),

  percakapanRiwayat: () =>
    minta<{ hari: HariPercakapan[] }>("/api/percakapan-riwayat"),

  kirimMasukan: (teks: string, halaman?: string) =>
    minta<{ pesan: string }>("/api/masukan", {
      method: "POST", body: JSON.stringify({ teks, halaman }),
    }),

};
