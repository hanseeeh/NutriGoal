/** Klien API NutriGoal. Seluruh akses data lewat backend FastAPI —
 *  browser tidak pernah menghubungi Supabase langsung.
 *  Identitas dikirim lewat header Authorization (token Supabase Auth). */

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
  umur: number;
  tinggi: number;
  berat: number;
  target_berat?: number | null;
  aktivitas: "ringan" | "sedang" | "berat";
  goal?: "cutting" | "bulking" | null;
  alergi: string[];
};

export type CatatanMakan = { nama: string; kalori: number; porsi: number };
export type CatatanOlahraga = { nama: string; durasi_jam: number; kalori: number };
export type Pesan = { peran: "pengguna" | "asisten"; teks: string };

/** Galat yang membawa kode status, supaya 401 bisa ditangani khusus. */
export class ApiError extends Error {
  constructor(message: string, readonly status: number) {
    super(message);
  }
}

async function minta<T>(jalur: string, init?: RequestInit): Promise<T> {
  const t = token.ambil();
  const res = await fetch(`${BASE}${jalur}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(t ? { Authorization: `Bearer ${t}` } : {}),
      ...(init?.headers ?? {}),
    },
  });
  if (!res.ok) {
    let pesan = `${res.status} ${res.statusText}`;
    try {
      const j = await res.json();
      if (j?.detail) pesan = typeof j.detail === "string" ? j.detail : pesan;
    } catch {
      /* body bukan JSON — pakai pesan bawaan */
    }
    throw new ApiError(pesan, res.status);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => minta<{ status: string; db: boolean; model: boolean }>("/api/health"),

  // ---- autentikasi ----
  daftar: (email: string, sandi: string) =>
    minta<{ token: string | null; punya_profil: boolean; pesan: string }>(
      "/api/auth/daftar", { method: "POST", body: JSON.stringify({ email, sandi }) }),

  masuk: (email: string, sandi: string) =>
    minta<{ token: string; punya_profil: boolean }>(
      "/api/auth/masuk", { method: "POST", body: JSON.stringify({ email, sandi }) }),

  lupaSandi: (email: string) =>
    minta<{ pesan: string }>("/api/auth/lupa-sandi", {
      method: "POST", body: JSON.stringify({ email }),
    }),

  saya: () =>
    minta<{
      email: string | null; nama: string | null; punya_profil: boolean;
      ringkasan: Ringkasan | null; layak: boolean;
    }>("/api/saya"),

  // ---- aplikasi ----
  simpanProfil: (p: ProfilMasuk) =>
    minta<{ layak: boolean; sambutan: string[]; ringkasan: Ringkasan }>(
      "/api/profil", { method: "POST", body: JSON.stringify(p) }),

  chat: (teks: string) =>
    minta<{ balasan: string; ringkasan: Ringkasan }>("/api/chat", {
      method: "POST", body: JSON.stringify({ teks }),
    }),

  dashboard: () =>
    minta<{
      ringkasan: Ringkasan;
      catatan_makan: CatatanMakan[];
      catatan_olahraga: CatatanOlahraga[];
      profil: { nama: string | null; berat: number | null; target_berat: number | null };
    }>("/api/dashboard"),

  /** Rekomendasi menu — terpisah dari onboarding supaya sambutan tampil dulu. */
  saran: () => minta<{ saran: string | null }>("/api/saran"),

  percakapan: () => minta<{ pesan: Pesan[] }>("/api/percakapan"),

  tutupHari: () =>
    minta<{ pesan: string; ringkasan: Ringkasan }>("/api/tutup-hari", { method: "POST" }),
};
