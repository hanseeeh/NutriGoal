"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import AuthPage from "@/components/AuthPage";
import Beranda from "@/components/Beranda";
import ChatPanel from "@/components/ChatPanel";
import Notifikasi from "@/components/Notifikasi";
import OnboardingForm from "@/components/OnboardingForm";
import ProfilPanel from "@/components/ProfilPanel";
import RingkasanPanel from "@/components/RingkasanPanel";
import RingkasanRingkas from "@/components/RingkasanRingkas";
import RiwayatPanel from "@/components/RiwayatPanel";
import Sidebar, { type Halaman as HalamanAktif } from "@/components/Sidebar";
import {
  api, daftarkanSesiHabis, token, type CatatanMakan, type CatatanOlahraga,
  type HariPercakapan, type HariRiwayat, type Pesan, type Ringkasan,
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

function tanggalLokal() {
  const t = new Date();
  const b = String(t.getMonth() + 1).padStart(2, "0");
  const h = String(t.getDate()).padStart(2, "0");
  return `${t.getFullYear()}-${b}-${h}`;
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
  const [hariChat, setHariChat] = useState<HariPercakapan[]>([]);
  const [tanggalChat, setTanggalChat] = useState<string | null>(null);
  const [hariIni, setHariIni] = useState("");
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
    setHariIni(p.tanggal ?? tanggalLokal());
    setTanggalChat(null);
    setRiwayat(r.riwayat);
    setEmail(s.email);

    api.percakapanRiwayat()
      .then((rc) => setHariChat(rc.hari))
      .catch(() => {});
  }, []);

  const daftarHariChat = useMemo(() => {
    if (!hariIni) return hariChat;
    const pesanHariIni = tanggalChat ? null : pesan;
    const cuplikan = pesanHariIni?.find((p) => p.peran === "pengguna")?.teks ?? "";

    if (!hariChat.some((h) => h.tanggal === hariIni)) {
      return [
        { tanggal: hariIni, jumlah: pesanHariIni?.length ?? 0, cuplikan },
        ...hariChat,
      ];
    }
    if (!pesanHariIni) return hariChat;
    return hariChat.map((h) => h.tanggal === hariIni
      ? { ...h, jumlah: pesanHariIni.length, cuplikan: cuplikan || h.cuplikan }
      : h);
  }, [hariChat, hariIni, pesan, tanggalChat]);

  const bukaHariChat = useCallback((tanggal: string | null) => {
    setHalaman("percakapan");
    if (!tanggal) {
      api.percakapan()
        .then((p) => { setPesan(p.pesan); setTanggalChat(null); })
        .catch(() => {});
      return;
    }
    api.percakapan(tanggal)
      .then((p) => { setPesan(p.pesan); setTanggalChat(tanggal); })
      .catch(() => {});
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
    const lebar = window.matchMedia("(min-width: 1024px)");
    function sesuaikanHalaman() {
      if (!lebar.matches) return;
      setHalaman((h) => (h === "ringkasan" ? "percakapan" : h));
    }
    lebar.addEventListener("change", sesuaikanHalaman);
    return () => lebar.removeEventListener("change", sesuaikanHalaman);
  }, []);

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

  const bersihkanSesi = useCallback(() => {
    token.hapus();
    setPesan([]); setRingkasan(null); setMakan([]); setOlahraga([]); setNama(null);
    setEmail(null); setRiwayat([]); setHalaman("percakapan");
    setHariChat([]); setTanggalChat(null); setHariIni("");
    setMemuatData(true);
    setTahap("beranda");
  }, []);

  function keluar() {
    bersihkanSesi();
    setNotifikasi(null);
  }

  useEffect(() => {
    daftarkanSesiHabis(() => {
      bersihkanSesi();
      bersihkanHash();
      setNotifikasi("Sesi kamu sudah berakhir. Silakan masuk lagi.");
    });
    return () => daftarkanSesiHabis(null);
  }, [bersihkanSesi]);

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
      <>
        <Beranda onMasuk={() => bukaAuth("masuk")} onDaftar={() => bukaAuth("daftar")} />
        {notif}
      </>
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
        onKeluar={keluar} hariChat={daftarHariChat} tanggalChat={tanggalChat}
        hariIni={hariIni} onPilihHari={bukaHariChat} />

      <main className="min-w-0 overflow-hidden p-4 lg:p-6">
        <div className="grid h-full min-h-0 grid-cols-1 gap-5 lg:grid-cols-[1fr_340px]
                        xl:grid-cols-[1fr_380px]">
          <div className="flex min-h-0 flex-col gap-3">
            {halaman === "percakapan" && !tanggalChat && (
              <RingkasanRingkas ringkasan={ringkasan}
                onBuka={() => setHalaman("ringkasan")} />
            )}

            <div className="min-h-0 flex-1">
              {halaman === "percakapan" ? (
                <ChatPanel
                  pesanAwal={pesan}
                  memuatAwal={memuatData}
                  tanggalLampau={tanggalChat}
                  onKembaliHariIni={() => bukaHariChat(null)}
                  onRingkasan={(r) => {
                    setRingkasan(r);
                    api.dashboard()
                      .then((d) => { setMakan(d.catatan_makan); setOlahraga(d.catatan_olahraga); })
                      .catch(() => {});
                    api.percakapanRiwayat()
                      .then((h) => setHariChat(h.hari))
                      .catch(() => {});
                  }}
                />
              ) : halaman === "ringkasan" ? (
                <RingkasanPanel
                  ringkasan={ringkasan} makan={makan} olahraga={olahraga}
                  riwayat={riwayat} onTutupHari={tutupHari} sibuk={sibuk}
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
