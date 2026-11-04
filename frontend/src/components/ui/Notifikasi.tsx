'use client';

import { useEffect, useState } from "react";

const DURASI = 4000;

type Props = { pesan: string; onTutup: () => void };

export default function Notifikasi({ pesan, onTutup }: Props) {
  const [tampil, setTampil] = useState(false);

  useEffect(() => {
    const masuk = requestAnimationFrame(() => setTampil(true));
    const sembunyi = setTimeout(() => setTampil(false), DURASI);
    const tutup = setTimeout(onTutup, DURASI + 300);
    return () => {
      cancelAnimationFrame(masuk);
      clearTimeout(sembunyi);
      clearTimeout(tutup);
    };
  }, [pesan, onTutup]);

  return (
    <div
      role="status" aria-live="polite"
      className="pointer-events-none fixed inset-x-0 top-6 z-50 flex justify-center px-4"
    >
      <div
        className={`pointer-events-auto flex items-center gap-3 whitespace-nowrap rounded-full
                    bg-black px-5 py-3 text-sm font-medium text-white shadow-lg
                    shadow-black/20 transition-all duration-300 ${
          tampil ? "translate-y-0 opacity-100" : "-translate-y-3 opacity-0"}`}
      >
        <svg viewBox="0 0 24 24" className="h-5 w-5 shrink-0" fill="none"
             stroke="currentColor" strokeWidth="2" strokeLinecap="round"
             strokeLinejoin="round" aria-hidden>
          <circle cx="12" cy="12" r="9" />
          <path d="m8.5 12.2 2.4 2.4 4.6-5" />
        </svg>
        <span>{pesan}</span>
        <button
          type="button" onClick={onTutup} aria-label="Tutup notifikasi"
          className="ml-1 shrink-0 text-white/60 transition hover:text-white"
        >
          <svg viewBox="0 0 24 24" className="h-4 w-4" fill="none"
               stroke="currentColor" strokeWidth="2.2" strokeLinecap="round">
            <path d="M6 6l12 12M18 6 6 18" />
          </svg>
        </button>
      </div>
    </div>
  );
}
