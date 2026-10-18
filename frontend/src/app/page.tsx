"use client";

import { useCallback, useEffect, useState } from "react";
import ChatPanel from "@/components/ChatPanel";
import DashboardPanel from "@/components/DashboardPanel";
import OnboardingForm from "@/components/OnboardingForm";
import {
  api, type CatatanMakan, type CatatanOlahraga, type Pesan, type Ringkasan,
} from "@/lib/api";

const KUNCI = "nutrigoal_pengguna_id";

export default function Halaman() {
  const [penggunaId, setPenggunaId] = useState<string | null>(null);
  const [siap, setSiap] = useState(false);
  const [pesan, setPesan] = useState<Pesan[]>([]);
  const [ringkasan, setRingkasan] = useState<Ringkasan | null>(null);
  const [makan, setMakan] = useState<CatatanMakan[]>([]);
  const [olahraga, setOlahraga] = useState<CatatanOlahraga[]>([]);
  const [nama, setNama] = useState<string | null>(null);
  const [sibuk, setSibuk] = useState(false);

  const muatData = useCallback(async (id: string) => {
    const [d, p] = await Promise.all([api.dashboard(id), api.percakapan(id)]);
    setRingkasan(d.ringkasan);
    setMakan(d.catatan_makan);
    setOlahraga(d.catatan_olahraga);
    setNama(d.profil.nama);
    setPesan(p.pesan);
  }, []);

  // Pulihkan sesi dari localStorage saat halaman dibuka.
  useEffect(() => {
    const id = localStorage.getItem(KUNCI);
    if (!id) { setSiap(true); return; }
    muatData(id)
      .then(() => setPenggunaId(id))
      .catch(() => localStorage.removeItem(KUNCI))
      .finally(() => setSiap(true));
  }, [muatData]);

  function selesaiOnboarding(id: string, sambutan: string[]) {
    localStorage.setItem(KUNCI, id);
    setPenggunaId(id);
    setPesan(sambutan.map((t) => ({ peran: "asisten" as const, teks: t })));
    muatData(id).catch(() => {});
  }

  async function tutupHari() {
    if (!penggunaId) return;
    setSibuk(true);
    try {
      const h = await api.tutupHari(penggunaId);
      setPesan((p) => [...p, { peran: "asisten", teks: h.pesan }]);
      await muatData(penggunaId);
    } finally {
      setSibuk(false);
    }
  }

  function keluar() {
    localStorage.removeItem(KUNCI);
    setPenggunaId(null);
    setPesan([]);
    setRingkasan(null);
    setMakan([]);
    setOlahraga([]);
  }

  return (
    <div className="flex min-h-screen flex-col bg-neutral-50">
      <header className="border-b border-neutral-200 bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3">
          <div>
            <h1 className="text-lg font-bold text-red-700">NutriGoal</h1>
            <p className="text-xs text-neutral-500">
              Perencanaan pola makan berbasis rule-based &amp; LLM
            </p>
          </div>
          {penggunaId && (
            <button onClick={keluar}
              className="rounded-lg border border-neutral-300 px-3 py-1.5 text-xs
                         text-neutral-600 hover:border-red-400 hover:text-red-700">
              Ganti pengguna
            </button>
          )}
        </div>
      </header>

      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-5">
        {!siap ? (
          <p className="py-20 text-center text-sm text-neutral-500">Memuat…</p>
        ) : !penggunaId ? (
          <OnboardingForm onSelesai={selesaiOnboarding} />
        ) : (
          <div className="grid h-[calc(100vh-140px)] grid-cols-1 gap-5 lg:grid-cols-[1fr_340px]">
            <ChatPanel
              penggunaId={penggunaId}
              pesanAwal={pesan}
              onRingkasan={(r) => {
                setRingkasan(r);
                api.dashboard(penggunaId)
                  .then((d) => { setMakan(d.catatan_makan); setOlahraga(d.catatan_olahraga); })
                  .catch(() => {});
              }}
            />
            <DashboardPanel
              ringkasan={ringkasan}
              makan={makan}
              olahraga={olahraga}
              namaPengguna={nama}
              onTutupHari={tutupHari}
              sibuk={sibuk}
            />
          </div>
        )}
      </main>
    </div>
  );
}
