'use client';

import { useCallback, useEffect, useMemo, useState } from "react";
import AuthPage from "@/components/auth/AuthPage";
import Beranda from "@/components/beranda/Beranda";
import ChatPanel from "@/components/chat/ChatPanel";
import MasukanDialog from "@/components/panel/MasukanDialog";
import Notifikasi from "@/components/ui/Notifikasi";
import OnboardingForm from "@/components/onboarding/OnboardingForm";
import TerkunciPanel from "@/components/panel/TerkunciPanel";
import BantuanDialog from "@/components/panel/BantuanDialog";
import DialogPeringatan from "@/components/ui/DialogPeringatan";
import ProfilPanel from "@/components/panel/ProfilPanel";
import RingkasanPanel from "@/components/panel/RingkasanPanel";
import RingkasanRingkas from "@/components/panel/RingkasanRingkas";
import RiwayatPanel from "@/components/panel/RiwayatPanel";
import Sidebar, { type Halaman as HalamanAktif } from "@/components/panel/Sidebar";
import {
  api, daftarkanSesiHabis, token, type CatatanMakan, type CatatanOlahraga,
  type HariPercakapan, type HariRiwayat, type Pesan, type RincianHari,
  type Ringkasan,
  type Rujukan,
} from "@/lib/api";

type Tahap = "memuat" | "beranda" | "auth" | "onboarding" | "aplikasi" | "terkunci";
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
  const [rujukan, setRujukan] = useState<Rujukan | null>(null);
  const [peringatan, setPeringatan] = useState<string | null>(null);
  const [bantuanTampil, setBantuanTampil] = useState(false);
  const [makan, setMakan] = useState<CatatanMakan[]>([]);
  const [olahraga, setOlahraga] = useState<CatatanOlahraga[]>([]);
  const [nama, setNama] = useState<string | null>(null);
  const [email, setEmail] = useState<string | null>(null);
  const [riwayat, setRiwayat] = useState<HariRiwayat[]>([]);
  const [hariChat, setHariChat] = useState<HariPercakapan[]>([]);
  const [tanggalChat, setTanggalChat] = useState<string | null>(null);
  const [rincianLampau, setRincianLampau] = useState<RincianHari | null>(null);
  const [memuatHari, setMemuatHari] = useState(false);
  const [hariIni, setHariIni] = useState("");
  const [halaman, setHalaman] = useState<HalamanAktif>("percakapan");
  const [modeAuth, setModeAuth] = useState<"masuk" | "daftar">("masuk");
  const [memuatData, setMemuatData] = useState(true);
  const [notifikasi, setNotifikasi] = useState<string | null>(null);
  const [masukanTampil, setMasukanTampil] = useState(false);

  const tutupNotifikasi = useCallback(() => setNotifikasi(null), []);

  const hapusCatatan = useCallback(async (
    hapus: (id: string) => Promise<{
      ringkasan: Ringkasan;
      catatan_makan: CatatanMakan[];
      catatan_olahraga: CatatanOlahraga[];
    }>,
    id: string,
  ) => {
    try {
      const d = await hapus(id);
      setRingkasan(d.ringkasan);
      setMakan(d.catatan_makan);
      setOlahraga(d.catatan_olahraga);
      setNotifikasi("Catatan dihapus.");
    } catch {
      setNotifikasi("Gagal menghapus catatan.");
    }
  }, []);

  const hapusMakan = useCallback(
    (id: string) => hapusCatatan(api.hapusCatatanMakan, id), [hapusCatatan]);

  const hapusOlahraga = useCallback(
    (id: string) => hapusCatatan(api.hapusCatatanOlahraga, id), [hapusCatatan]);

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
    setRincianLampau(null);
    setRiwayat(r.riwayat);
    setEmail(s.email);

    api.percakapanRiwayat()
      .then((rc) => setHariChat(rc.hari))
      .catch(() => {});
  }, []);

  const ringkasanTampil = useMemo<Ringkasan | null>(() => {
    if (!rincianLampau) return ringkasan;
    const sisa = rincianLampau.target_kalori == null
      ? null : rincianLampau.target_kalori - rincianLampau.total_makan;
    return {
      bmr: ringkasan?.bmr ?? null,
      tdee: ringkasan?.tdee ?? null,
      protein_g: ringkasan?.protein_g ?? null,
      lemak_g: ringkasan?.lemak_g ?? null,
      karbo_g: ringkasan?.karbo_g ?? null,
      goal: ringkasan?.goal ?? null,
      total_makan: rincianLampau.total_makan,
      total_olahraga: rincianLampau.total_olahraga,
      net_kalori: rincianLampau.net_kalori,
      target_kalori: rincianLampau.target_kalori,
      sisa_kalori: sisa,
    };
  }, [ringkasan, rincianLampau]);

  const makanTampil = rincianLampau?.catatan_makan ?? makan;
  const olahragaTampil = rincianLampau?.catatan_olahraga ?? olahraga;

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
    setTanggalChat(tanggal);

    if (!tanggal) {
      setRincianLampau(null);
      setMemuatHari(false);
      api.percakapan().then((p) => setPesan(p.pesan)).catch(() => {});
      api.dashboard()
        .then((d) => {
          setRingkasan(d.ringkasan);
          setMakan(d.catatan_makan);
          setOlahraga(d.catatan_olahraga);
        })
        .catch(() => {});
      return;
    }

    setMemuatHari(true);
    api.percakapan(tanggal).then((p) => setPesan(p.pesan)).catch(() => {});
    api.rincianHari(tanggal)
      .then(setRincianLampau)
      .catch(() => {})
      .finally(() => setMemuatHari(false));
  }, []);

  useEffect(() => {
    let aktif = true;

    async function pulihkanSesi(): Promise<Tahap> {
      if (!token.ambil()) return modeDariHash() ? "auth" : "beranda";
      try {
        const s = await api.saya();
        bersihkanHash();
        if (!s.punya_profil) return "onboarding";
        if (!s.layak) { setRujukan(s.rujukan); return "terkunci"; }
        return "aplikasi";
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

  function selesaiOnboarding(sambutan: string[], rujuk: Rujukan | null,
                             peringatan?: string | null) {
    setPesan(sambutan.map((t) => ({ peran: "asisten" as const, teks: t })));
    if (rujuk) { setRujukan(rujuk); setTahap("terkunci"); return; }
    if (peringatan) setPeringatan(peringatan);
    setTahap("aplikasi");
    setMemuatData(false);
    muatData().catch(() => {});
  }

  const bersihkanSesi = useCallback(() => {
    token.hapus();
    setPesan([]); setRingkasan(null); setMakan([]); setOlahraga([]); setNama(null);
    setEmail(null); setRiwayat([]); setHalaman("percakapan");
    setHariChat([]); setTanggalChat(null); setHariIni(""); setRincianLampau(null);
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
  if (tahap === "terkunci") {
    return (
      <TerkunciPanel pesan={rujukan?.pesan ?? ""} bmi={rujukan?.bmi}
        onKeluar={keluar} />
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
      {peringatan && (
        <DialogPeringatan teks={peringatan} onTutup={() => setPeringatan(null)} />
      )}
      <Sidebar aktif={halaman} onPindah={setHalaman} nama={nama} email={email}
        onKeluar={keluar} hariChat={daftarHariChat} tanggalChat={tanggalChat}
        hariIni={hariIni} onPilihHari={bukaHariChat}
        onBeriMasukan={() => setMasukanTampil(true)}
        onBantuan={() => setBantuanTampil(true)} />

      {bantuanTampil && (
        <BantuanDialog onTutup={() => setBantuanTampil(false)} />
      )}

      {masukanTampil && (
        <MasukanDialog halaman={halaman}
          onTutup={() => setMasukanTampil(false)}
          onTerkirim={setNotifikasi} />
      )}

      <main className="min-w-0 overflow-hidden p-4 lg:p-6">
        <div className="grid h-full min-h-0 grid-cols-1 gap-5 lg:grid-cols-[1fr_340px]
                        xl:grid-cols-[1fr_380px]">
          <div className="flex min-h-0 min-w-0 flex-col gap-3">
            {halaman === "percakapan" && !tanggalChat && (
              <RingkasanRingkas ringkasan={ringkasan}
                onBuka={() => setHalaman("ringkasan")} />
            )}

            <div className="min-h-0 min-w-0 flex-1">
              {halaman === "percakapan" ? (
                <ChatPanel
                  pesanAwal={pesan}
                  memuatAwal={memuatData}
                  tanggalLampau={tanggalChat}
                  onKembaliHariIni={() => bukaHariChat(null)}
                  nama={nama}
                  targetKalori={ringkasan?.target_kalori ?? null}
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
                  ringkasan={ringkasanTampil} makan={makanTampil}
                  olahraga={olahragaTampil} memuat={memuatHari}
                  tanggal={tanggalChat} onHapusMakan={hapusMakan}
                  onHapusOlahraga={hapusOlahraga}
                />
              ) : halaman === "riwayat" ? (
                <RiwayatPanel riwayat={riwayat} />
              ) : (
                <ProfilPanel onSimpan={(r, rujuk) => {
                  if (rujuk) { setRujukan(rujuk); setTahap("terkunci"); return; }
                  setRingkasan(r);
                  setNotifikasi("Profil tersimpan!");
                  muatData().catch(() => {});
                }} />
              )}
            </div>
          </div>

          <div className="hidden min-h-0 lg:block">
            <RingkasanPanel
              ringkasan={ringkasanTampil} makan={makanTampil}
              olahraga={olahragaTampil} memuat={memuatHari}
              tanggal={tanggalChat} onHapusMakan={hapusMakan}
                  onHapusOlahraga={hapusOlahraga}
            />
          </div>
        </div>
      </main>
    </div>
  );
}
