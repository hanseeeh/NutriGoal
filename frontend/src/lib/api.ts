/** Klien API NutriGoal. Seluruh akses data lewat backend FastAPI —
 *  browser tidak pernah menghubungi Supabase langsung. */

const BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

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

async function minta<T>(jalur: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${jalur}`, {
    headers: { "Content-Type": "application/json" },
    ...init,
  });
  if (!res.ok) {
    const detail = await res.text().catch(() => "");
    throw new Error(`${res.status} ${res.statusText}${detail ? ` — ${detail}` : ""}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => minta<{ status: string; db: boolean; model: boolean }>("/api/health"),

  buatPengguna: (p: ProfilMasuk) =>
    minta<{
      pengguna_id: string;
      layak: boolean;
      sambutan: string[];
      ringkasan: Ringkasan;
    }>("/api/pengguna", { method: "POST", body: JSON.stringify(p) }),

  chat: (pengguna_id: string, teks: string) =>
    minta<{ balasan: string; ringkasan: Ringkasan }>("/api/chat", {
      method: "POST",
      body: JSON.stringify({ pengguna_id, teks }),
    }),

  dashboard: (id: string) =>
    minta<{
      ringkasan: Ringkasan;
      catatan_makan: CatatanMakan[];
      catatan_olahraga: CatatanOlahraga[];
      profil: { nama: string | null; berat: number | null; target_berat: number | null };
    }>(`/api/dashboard/${id}`),

  percakapan: (id: string) => minta<{ pesan: Pesan[] }>(`/api/percakapan/${id}`),

  tutupHari: (id: string) =>
    minta<{ pesan: string; ringkasan: Ringkasan }>(`/api/tutup-hari/${id}`, {
      method: "POST",
    }),
};
