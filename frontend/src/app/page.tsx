"use client";

import { useCallback, useEffect, useState } from "react";
import AuthPage from "@/components/AuthPage";
import ChatPanel from "@/components/ChatPanel";
import DashboardPanel from "@/components/DashboardPanel";
import OnboardingForm from "@/components/OnboardingForm";
import {
  api, token, type CatatanMakan, type CatatanOlahraga, type Pesan, type Ringkasan,
} from "@/lib/api";

type Tahap = "memuat" | "auth" | "onboarding" | "aplikasi";

export default function Halaman() {
  const [tahap, setTahap] = useState<Tahap>("memuat");
  const [pesan, setPesan] = useState<Pesan[]>([]);
  const [ringkasan, setRingkasan] = useState<Ringkasan | null>(null);
  const [makan, setMakan] = useState<CatatanMakan[]>([]);
  const [olahraga, setOlahraga] = useState<CatatanOlahraga[]>([]);
  const [nama, setNama] = useState<string | null>(null);
  const [sibuk, setSibuk] = useState(false);

  const muatData = useCallback(async () => {
    const [d, p] = await Promise.all([api.dashboard(), api.percakapan()]);
    setRingkasan(d.ringkasan);
    setMakan(d.catatan_makan);
    setOlahraga(d.catatan_olahraga);
    setNama(d.profil.nama);
    setPesan(p.pesan);
  }, []);

  useEffect(() => {
    let aktif = true;

    async function pulihkanSesi(): Promise<Tahap> {
      if (!token.ambil()) return "auth";
      try {
        const s = await api.saya();
        if (!s.punya_profil) return "onboarding";
        await muatData();
        return "aplikasi";
      } catch {
        token.hapus();
        return "auth";
      }
    }

    pulihkanSesi().then((t) => {
      if (aktif) setTahap(t);
    });

    return () => { aktif = false; };
  }, [muatData]);

  function sesudahMasuk(punyaProfil: boolean) {
    if (!punyaProfil) { setTahap("onboarding"); return; }
    muatData().then(() => setTahap("aplikasi")).catch(() => setTahap("onboarding"));
  }

  function selesaiOnboarding(sambutan: string[]) {
    setPesan(sambutan.map((t) => ({ peran: "asisten" as const, teks: t })));
    setTahap("aplikasi");
    muatData().catch(() => {});
    api.saran()
      .then((h) => {
        if (h.saran) setPesan((p) => [...p, { peran: "asisten", teks: h.saran! }]);
      })
      .catch(() => {});
  }

  async function tutupHari() {
    setSibuk(true);
    try {
      const h = await api.tutupHari();
      setPesan((p) => [...p, { peran: "asisten", teks: h.pesan }]);
      await muatData();
    } finally {
      setSibuk(false);
    }
  }

  function keluar() {
    token.hapus();
    setPesan([]); setRingkasan(null); setMakan([]); setOlahraga([]); setNama(null);
    setTahap("auth");
  }

  if (tahap === "memuat") {
    return <p className="py-32 text-center text-sm text-neutral-500">Memuat…</p>;
  }
  if (tahap === "auth") return <AuthPage onMasuk={sesudahMasuk} />;

  return (
    <div className="flex min-h-screen flex-col bg-neutral-50">
      <header className="border-b border-neutral-200 bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3">
          <div>
            <h1 className="text-lg font-bold text-black">NutriGoal</h1>
            <p className="text-xs text-neutral-500">
              Perencanaan pola makan berbasis rule-based &amp; LLM
            </p>
          </div>
          <button onClick={keluar}
            className="rounded-lg border border-neutral-300 px-3 py-1.5 text-xs
                       text-neutral-600 hover:border-black hover:text-black">
            Keluar
          </button>
        </div>
      </header>

      <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-5">
        {tahap === "onboarding" ? (
          <OnboardingForm onSelesai={selesaiOnboarding} />
        ) : (
          <div className="grid h-[calc(100vh-140px)] grid-cols-1 gap-5 lg:grid-cols-[1fr_340px]">
            <ChatPanel
              pesanAwal={pesan}
              onRingkasan={(r) => {
                setRingkasan(r);
                api.dashboard()
                  .then((d) => { setMakan(d.catatan_makan); setOlahraga(d.catatan_olahraga); })
                  .catch(() => {});
              }}
            />
            <DashboardPanel
              ringkasan={ringkasan} makan={makan} olahraga={olahraga}
              namaPengguna={nama} onTutupHari={tutupHari} sibuk={sibuk}
            />
          </div>
        )}
      </main>
    </div>
  );
}
