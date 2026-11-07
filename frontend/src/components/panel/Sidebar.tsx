'use client';

import Logo from "@/components/ui/Logo";
import type { HariPercakapan } from "@/lib/api";

export type Halaman = "percakapan" | "ringkasan" | "riwayat" | "profil";

type Props = {
  aktif: Halaman;
  onPindah: (h: Halaman) => void;
  nama: string | null;
  email: string | null;
  onKeluar: () => void;
  hariChat: HariPercakapan[];
  tanggalChat: string | null;
  hariIni: string;
  onPilihHari: (tanggal: string | null) => void;
  onBeriMasukan: () => void;
  onBantuan: () => void;
};

function labelHari(tanggal: string) {
  return new Date(`${tanggal}T00:00:00`).toLocaleDateString("id-ID", {
    day: "numeric", month: "short", year: "numeric",
  });
}

const S = { fill: "none", stroke: "currentColor", strokeWidth: 1.8,
            strokeLinecap: "round" as const, strokeLinejoin: "round" as const };

function IkonChat() {
  return (
    <svg viewBox="0 0 24 24" className="h-5 w-5 shrink-0" aria-hidden {...S}>
      <path d="M21 12a8 8 0 0 1-11.6 7.1L4 20.5l1.4-5.1A8 8 0 1 1 21 12Z" />
    </svg>
  );
}

function IkonKeluar() {
  return (
    <svg viewBox="0 0 24 24" className="h-5 w-5 shrink-0" aria-hidden {...S}>
      <path d="M14 4H6.5A2.5 2.5 0 0 0 4 6.5v11A2.5 2.5 0 0 0 6.5 20H14" />
      <path d="M17 8.5 20.5 12 17 15.5M20 12H10" />
    </svg>
  );
}

function IkonKalender() {
  return (
    <svg viewBox="0 0 24 24" className="h-5 w-5 shrink-0" aria-hidden {...S}>
      <rect x="3.5" y="5.5" width="17" height="15" rx="3" />
      <path d="M3.5 10h17M8 3.5v4M16 3.5v4" />
    </svg>
  );
}

function IkonBantuan() {
  return (
    <svg viewBox="0 0 24 24" className="h-5 w-5 shrink-0" aria-hidden {...S}>
      <circle cx="12" cy="12" r="9" />
      <path d="M9.6 9.4a2.5 2.5 0 1 1 3.3 2.4c-.6.2-.9.7-.9 1.3v.6" />
      <path d="M12 16.8v.3" />
    </svg>
  );
}

function IkonMasukan() {
  return (
    <svg viewBox="0 0 24 24" className="h-5 w-5 shrink-0" aria-hidden {...S}>
      <path d="M12 3.5 14.6 9l6 .9-4.3 4.2 1 6-5.3-2.8-5.3 2.8 1-6L3.4 9.9l6-.9Z" />
    </svg>
  );
}

function IkonRingkasan() {
  return (
    <svg viewBox="0 0 24 24" className="h-5 w-5 shrink-0" aria-hidden {...S}>
      <circle cx="12" cy="12" r="8.5" />
      <path d="M12 3.5v8.5l5.5 3.5" />
    </svg>
  );
}

const MENU = [
  { id: "percakapan" as const, label: "Percakapan", Ikon: IkonChat },
  { id: "ringkasan" as const, label: "Ringkasan", Ikon: IkonRingkasan,
    hanyaKecil: true },
  { id: "riwayat" as const, label: "Riwayat", Ikon: IkonKalender },
];

export default function Sidebar({
  aktif, onPindah, nama, email, onKeluar,
  hariChat, tanggalChat, hariIni, onPilihHari, onBeriMasukan, onBantuan,
}: Props) {
  const inisial = (nama ?? email ?? "?").trim().charAt(0).toUpperCase();

  return (
    <aside className="flex h-full flex-col overflow-hidden border-r border-neutral-200
                      bg-white px-4 py-6 lg:px-5">
      <div className="shrink-0">
        <div className="px-1">
          <span className="lg:hidden"><Logo tulisan={false} /></span>
          <span className="hidden lg:block"><Logo /></span>
        </div>

        <nav className="mt-8 space-y-1.5">
          {MENU.map(({ id, label, Ikon, hanyaKecil }) => (
            <button key={id} onClick={() => onPindah(id)}
              aria-current={aktif === id}
              className={`w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm
                          font-medium transition ${
                hanyaKecil ? "flex lg:hidden" : "flex"} ${
                aktif === id
                  ? "bg-black text-white"
                  : "text-neutral-600 hover:bg-neutral-100 hover:text-black"}`}>
              <Ikon />
              <span className="hidden lg:block">{label}</span>
            </button>
          ))}
        </nav>
      </div>

      <div className="mt-6 hidden min-h-0 flex-1 flex-col border-t border-neutral-200
                      pt-6 lg:flex">
        <p className="px-3 text-[11px] font-semibold uppercase tracking-[0.14em]
                      text-neutral-400">
          Riwayat chat
        </p>

        <div className="mt-2 min-h-0 flex-1 space-y-1 overflow-y-auto pr-0.5">
          {hariChat.length === 0 ? (
            <p className="px-3 py-2 text-xs text-neutral-400">Belum ada percakapan.</p>
          ) : hariChat.map(({ tanggal }) => {
            const terpilih = tanggal === (tanggalChat ?? hariIni);
            return (
              <button key={tanggal}
                onClick={() => onPilihHari(tanggal === hariIni ? null : tanggal)}
                aria-current={terpilih}
                className={`w-full truncate rounded-xl px-3 py-2.5 text-left text-sm
                            transition ${
                  terpilih
                    ? "bg-neutral-100 font-semibold text-black"
                    : "text-neutral-700 hover:bg-neutral-50"}`}>
                {labelHari(tanggal)}
              </button>
            );
          })}
        </div>
      </div>

      <div className="mt-4 shrink-0 space-y-1.5 border-t border-neutral-200 pt-4">
        <button onClick={onBantuan} title="Bantuan"
          className="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm
                     font-medium text-neutral-600 transition hover:bg-neutral-100
                     hover:text-black">
          <IkonBantuan />
          <span className="hidden lg:block">Bantuan</span>
        </button>

        <button onClick={onBeriMasukan} title="Beri masukan"
          className="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm
                     font-medium text-neutral-600 transition hover:bg-neutral-100
                     hover:text-black">
          <IkonMasukan />
          <span className="hidden lg:block">Beri masukan</span>
        </button>

        <button onClick={() => onPindah("profil")} aria-current={aktif === "profil"}
          className={`flex w-full items-center gap-3 rounded-xl px-3 py-2.5
                      text-left transition ${
            aktif === "profil"
              ? "bg-black"
              : "bg-neutral-100 hover:bg-neutral-200"}`}>
          <span className={`flex h-8 w-8 shrink-0 items-center justify-center
                            rounded-full text-xs font-bold ${
            aktif === "profil" ? "bg-white text-black" : "bg-black text-white"}`}>
            {inisial}
          </span>
          <span className="hidden min-w-0 lg:block">
            <span className={`block truncate text-sm font-semibold ${
              aktif === "profil" ? "text-white" : "text-black"}`}>
              {nama ?? "Pengguna"}
            </span>
            <span className={`block truncate text-xs ${
              aktif === "profil" ? "text-white/60" : "text-neutral-500"}`}>
              {email ?? "Lihat profil"}
            </span>
          </span>
        </button>

        <button onClick={onKeluar}
          className="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm
                     font-medium text-neutral-600 transition hover:bg-neutral-100
                     hover:text-black">
          <IkonKeluar />
          <span className="hidden lg:block">Log Out</span>
        </button>
      </div>
    </aside>
  );
}
