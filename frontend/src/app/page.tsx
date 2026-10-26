"use client";

import { useCallback, useEffect, useState } from "react";
import AuthPage from "@/components/AuthPage";
import Beranda from "@/components/Beranda";
import ChatPanel from "@/components/ChatPanel";
import Notifikasi from "@/components/Notifikasi";
import OnboardingForm from "@/components/OnboardingForm";
import ProfilPanel from "@/components/ProfilPanel";
import RingkasanPanel from "@/components/RingkasanPanel";
import RiwayatPanel from "@/components/RiwayatPanel";
import Sidebar, { type Halaman as HalamanAktif } from "@/components/Sidebar";
import {
  api, token, type CatatanMakan, type CatatanOlahraga, type HariRiwayat,
  type Pesan, type Ringkasan,
} from "@/lib/api";

type Tahap = "memuat" | "beranda" | "auth" | "onboarding" | "aplikasi";
type ModeAuth = "masuk" | "daftar";

function modeDariHash(): ModeAuth | null {
  if (typeof window === "undefined") return null;
  const h = window.location.hash;
  if (h === "#masuk") return "masuk";
  if (h === "#daftar") return "daftar";
  return null;
}

function bersihkanHash() {
  if (modeDariHash()) {
    window.history.replaceState(null, "", window.location.pathname);
  }
}

export default function Halaman() {
  const [tahap, setTahap] = useState<Tahap>("memuat");
  const [pesan, setPesan] = useState<Pesan[]>([]);
  const [ringkasan, setRingkasan] = useState<Ringkasan | null>(null);
  const [makan, setMakan] = useState<CatatanMakan[]>([]);
  const [olahraga, setOlahraga] = useState<CatatanOlahraga[]>([]);
  const [nama, setNama] = useState<string | null>(null);
  const [email, setEmail] = useState<string | null>(null);
  const [riwayat, setRiwayat] = useState<HariRiwayat[]>([]);
  const [halaman, setHalaman] = useState<HalamanAktif>("percakapan");
  const [modeAuth, setModeAuth] = useState<"masuk" | "daftar">("masuk");
  const [sibuk, setSibuk] = useState(false);
  const [memuatData, setMemuatData] = useState(true);
  const [notifikasi, setNotifikasi] = useState<string | null>(null);

  const tutupNotifikasi = useCallback(() => setNotifikasi(null), []);

  const muatData = useCallback(async () => {
    const [d, p, r, s] = await Promise.all([
      api.dashboard(), api.percakapan(), api.riwayat(), api.saya(),
    ]);
    setRingkasan(d.ringkasan);
    setMakan(d.catatan_makan);
    setOlahraga(d.catatan_olahraga);
    setNama(d.profil.nama);
    setPesan(p.pesan);
    setRiwayat(r.riwayat);
    setEmail(s.email);
  }, []);

  useEffect(() => {
    let aktif = true;

    async function pulihkanSesi(): Promise<Tahap> {
      if (!token.ambil()) return modeDariHash() ? "auth" : "beranda";
      try {
        const s = await api.saya();
        bersihkanHash();
        return s.punya_profil ? "aplikasi" : "onboarding";
      } catch {
        token.hapus();
        return "beranda";
      }
    }

    pulihkanSesi().then((t) => {
      if (!aktif) return;
      const m = modeDariHash();
      if (m) setModeAuth(m);
      setTahap(t);
      if (t !== "aplikasi") return;
      muatData()
        .catch(() => {})
        .finally(() => { if (aktif) setMemuatData(false); });
    });

    return () => { aktif = false; };
  }, [muatData]);

  useEffect(() => {
    function ikutiRiwayat() {
      if (token.ambil()) return;
      const m = modeDariHash();
      setModeAuth(m ?? "masuk");
      setTahap(m ? "auth" : "beranda");
    }
    window.addEventListener("popstate", ikutiRiwayat);
    return () => window.removeEventListener("popstate", ikutiRiwayat);
  }, []);

  function sesudahMasuk(punyaProfil: boolean, pesanSukses: string) {
    setNotifikasi(pesanSukses);
    bersihkanHash();
    if (!punyaProfil) { setTahap("onboarding"); return; }
    setTahap("aplikasi");
    muatData()
      .catch(() => {})
      .finally(() => setMemuatData(false));
  }

  function selesaiOnboarding(sambutan: string[]) {
    setPesan(sambutan.map((t) => ({ peran: "asisten" as const, teks: t })));
    setTahap("aplikasi");
    setMemuatData(false);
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
    setEmail(null); setRiwayat([]); setHalaman("percakapan");
    setMemuatData(true);
    setTahap("beranda");
    setNotifikasi(null);
  }

  function bukaAuth(mode: ModeAuth) {
    setModeAuth(mode);
    setTahap("auth");
    window.history.pushState(null, "", `#${mode}`);
  }

  function kembaliKeBeranda() {
    bersihkanHash();
    setTahap("beranda");
  }

  const notif = notifikasi && (
    <Notifikasi pesan={notifikasi} onTutup={tutupNotifikasi} />
  );

  if (tahap === "memuat") {
    return <p className="py-32 text-center text-sm text-neutral-500">Memuat…</p>;
  }
  if (tahap === "beranda") {
    return (
      <Beranda onMasuk={() => bukaAuth("masuk")} onDaftar={() => bukaAuth("daftar")} />
    );
  }
  if (tahap === "auth") {
    return (
      <>
        <AuthPage onMasuk={sesudahMasuk} modeAwal={modeAuth}
          onKembali={kembaliKeBeranda}
          onGantiMode={(m) => {
            setModeAuth(m);
            window.history.replaceState(null, "", `#${m}`);
          }} />
        {notif}
      </>
    );
  }
  if (tahap === "onboarding") {
    return (
      <>
        <OnboardingForm onSelesai={selesaiOnboarding} onKeluar={keluar} />
        {notif}
      </>
    );
  }

  return (
    <div className="grid h-screen grid-cols-[76px_1fr] bg-neutral-50 lg:grid-cols-[248px_1fr]">
      {notif}
      <Sidebar aktif={halaman} onPindah={setHalaman} nama={nama} email={email}
        onKeluar={keluar} />

      <main className="min-w-0 overflow-hidden p-4 lg:p-6">
        <div className="grid h-full min-h-0 grid-cols-1 gap-5 lg:grid-cols-[1fr_340px]
                        xl:grid-cols-[1fr_380px]">
          <div className="min-h-0">
            {halaman === "percakapan" ? (
              <ChatPanel
                pesanAwal={pesan}
                memuatAwal={memuatData}
                onRingkasan={(r) => {
                  setRingkasan(r);
                  api.dashboard()
                    .then((d) => { setMakan(d.catatan_makan); setOlahraga(d.catatan_olahraga); })
                    .catch(() => {});
                }}
              />
            ) : halaman === "riwayat" ? (
              <RiwayatPanel riwayat={riwayat} />
            ) : (
              <ProfilPanel onSimpan={(r) => {
                setRingkasan(r);
                setNotifikasi("Profil tersimpan!");
                muatData().catch(() => {});
              }} />
            )}
          </div>

          <div className="hidden min-h-0 lg:block">
            <RingkasanPanel
              ringkasan={ringkasan} makan={makan} olahraga={olahraga}
              riwayat={riwayat} onTutupHari={tutupHari} sibuk={sibuk}
            />
          </div>
        </div>
      </main>
    </div>
  );
}
