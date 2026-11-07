'use client';

import { useEffect, useRef, useState } from "react";

type Props = { judul: string; teks: string };

export default function PetunjukInfo({ judul, teks }: Props) {
  const [buka, setBuka] = useState(false);
  const [terkunci, setTerkunci] = useState(false);
  const wadah = useRef<HTMLSpanElement>(null);

  useEffect(() => {
    if (!terkunci) return;
    const diLuar = (e: MouseEvent) => {
      if (wadah.current && !wadah.current.contains(e.target as Node)) {
        setTerkunci(false);
        setBuka(false);
      }
    };
    const tombol = (e: KeyboardEvent) => {
      if (e.key === "Escape") { setTerkunci(false); setBuka(false); }
    };
    document.addEventListener("mousedown", diLuar);
    document.addEventListener("keydown", tombol);
    return () => {
      document.removeEventListener("mousedown", diLuar);
      document.removeEventListener("keydown", tombol);
    };
  }, [terkunci]);

  return (
    <span ref={wadah} className="relative inline-flex">
      <button type="button" aria-label={`Apa itu ${judul}?`} aria-expanded={buka}
        onClick={() => { const k = !terkunci; setTerkunci(k); setBuka(k); }}
        onMouseEnter={() => setBuka(true)}
        onMouseLeave={() => { if (!terkunci) setBuka(false); }}
        onFocus={() => setBuka(true)}
        onBlur={() => { if (!terkunci) setBuka(false); }}
        className="flex h-4 w-4 items-center justify-center rounded-full
                   text-neutral-400 outline-none transition hover:text-black
                   focus-visible:text-black">
        <svg viewBox="0 0 24 24" aria-hidden className="h-4 w-4" fill="none"
             stroke="currentColor" strokeWidth="2" strokeLinecap="round"
             strokeLinejoin="round">
          <circle cx="12" cy="12" r="9" />
          <path d="M12 11v5M12 7.6v.3" />
        </svg>
      </button>

      {buka && (
        <span role="tooltip"
          className="absolute left-0 top-full z-30 mt-2 w-64 rounded-2xl bg-black
                     px-4 py-3 text-left text-xs leading-relaxed text-white
                     shadow-xl shadow-black/20">
          <span className="mb-1 block font-semibold">{judul}</span>
          {teks}
        </span>
      )}
    </span>
  );
}
