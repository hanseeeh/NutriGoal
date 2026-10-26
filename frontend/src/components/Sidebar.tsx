"use client";

import Logo from "@/components/Logo";

export type Halaman = "percakapan" | "riwayat" | "profil";

type Props = {
  aktif: Halaman;
  onPindah: (h: Halaman) => void;
  nama: string | null;
  email: string | null;
  onKeluar: () => void;
};

const S = { fill: "none", stroke: "currentColor", strokeWidth: 1.8,
            strokeLinecap: "round" as const, strokeLinejoin: "round" as const };

function IkonChat() {
  return (
    <svg viewBox="0 0 24 24" className="h-5 w-5 shrink-0" aria-hidden {...S}>
      <path d="M21 12a8 8 0 0 1-11.6 7.1L4 20.5l1.4-5.1A8 8 0 1 1 21 12Z" />
    </svg>
  );
}

function IkonProfil() {
  return (
    <svg viewBox="0 0 24 24" className="h-5 w-5 shrink-0" aria-hidden {...S}>
      <circle cx="12" cy="8.5" r="3.8" />
      <path d="M4.8 20a7.2 7.2 0 0 1 14.4 0" />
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

const MENU = [
  { id: "percakapan" as const, label: "Percakapan", Ikon: IkonChat },
  { id: "riwayat" as const, label: "Riwayat", Ikon: IkonKalender },
  { id: "profil" as const, label: "Profil", Ikon: IkonProfil },
];

export default function Sidebar({ aktif, onPindah, nama, email, onKeluar }: Props) {
  const inisial = (nama ?? email ?? "?").trim().charAt(0).toUpperCase();

  return (
    <aside className="flex h-full flex-col justify-between border-r border-neutral-200
                      bg-white px-4 py-6 lg:px-5">
      <div>
        <div className="px-1">
          <span className="lg:hidden"><Logo tulisan={false} /></span>
          <span className="hidden lg:block"><Logo /></span>
        </div>

        <nav className="mt-8 space-y-1.5">
          {MENU.map(({ id, label, Ikon }) => (
            <button key={id} onClick={() => onPindah(id)}
              aria-current={aktif === id}
              className={`flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm
                          font-medium transition ${
                aktif === id
                  ? "bg-black text-white"
                  : "text-neutral-600 hover:bg-neutral-100 hover:text-black"}`}>
              <Ikon />
              <span className="hidden lg:block">{label}</span>
            </button>
          ))}
        </nav>
      </div>

      <div className="space-y-3">
        <div className="hidden items-center gap-3 rounded-xl bg-neutral-100 px-3 py-2.5 lg:flex">
          <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full
                           bg-black text-xs font-bold text-white">{inisial}</span>
          <span className="min-w-0">
            <span className="block truncate text-sm font-semibold text-black">
              {nama ?? "Pengguna"}
            </span>
            <span className="block truncate text-xs text-neutral-500">{email ?? ""}</span>
          </span>
        </div>

        <button onClick={onKeluar}
          className="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm
                     font-medium text-neutral-600 transition hover:bg-neutral-100
                     hover:text-black">
          <IkonKeluar />
          <span className="hidden lg:block">Keluar</span>
        </button>
      </div>
    </aside>
  );
}
