'use client';

import { useEffect, useState } from "react";
import { IsianAktivitas, IsianAlergi, IsianBerat, IsianGender, IsianNama, IsianTanggalLahir, IsianTargetBerat, IsianTinggi, IsianTujuan,} 
from "@/components/onboarding/IsianProfil";
import { api, type Ringkasan, type Rujukan } from "@/lib/api";
import {
  BIDANG_LANGKAH, ISIAN_KOSONG, keProfilMasuk, periksaIsian,
  type Galat, type Isian,
} from "@/lib/profil";

type Props = { onSimpan: (r: Ringkasan, rujukan: Rujukan | null) => void };

export default function ProfilPanel({ onSimpan }: Props) {
  const [form, setForm] = useState<Isian>(ISIAN_KOSONG);
  const [email, setEmail] = useState<string | null>(null);
  const [siap, setSiap] = useState(false);
  const [memuat, setMemuat] = useState(false);
  const [galat, setGalat] = useState<string | null>(null);
  const [sukses, setSukses] = useState(false);
  const [galatBidang, setGalatBidang] = useState<Galat>({});

  useEffect(() => {
    let aktif = true;

    async function ambil() {
      try {
        const p = await api.profil();
        return {
          isi: {
            nama: p.nama ?? "", gender: p.gender,
            tanggal_lahir: p.tanggal_lahir ?? "",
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
          isi: ISIAN_KOSONG, email: null,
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
    setGalatBidang((g) => (k in g ? { ...g, [k]: undefined } : g));
    setSukses(false);
  };

  const bidang = { form, ubah, galat: galatBidang };

  async function kirim(e: React.FormEvent) {
    e.preventDefault();
    setGalat(null);
    const g = periksaIsian(form, BIDANG_LANGKAH.flat());
    setGalatBidang(g);
    if (Object.keys(g).length) return;
    setMemuat(true);
    try {
      const hasil = await api.simpanProfil(keProfilMasuk(form));
      onSimpan(hasil.ringkasan, hasil.layak ? null : hasil.rujukan);
      if (hasil.layak) setSukses(true);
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

        <form onSubmit={kirim} noValidate
              className="mt-8 grid grid-cols-1 gap-5 xl:grid-cols-2">
          <IsianNama {...bidang} kelas="xl:col-span-2" />
          <IsianGender {...bidang} />
          <IsianTanggalLahir {...bidang} kelas="xl:col-span-2" />
          <IsianTinggi {...bidang} />
          <IsianBerat {...bidang} />
          <IsianAktivitas {...bidang} kelas="xl:col-span-2" />
          <IsianTujuan {...bidang} kelas="xl:col-span-2" />
          <IsianTargetBerat {...bidang} kelas="xl:col-span-2" />
          <IsianAlergi {...bidang} kelas="xl:col-span-2" />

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
