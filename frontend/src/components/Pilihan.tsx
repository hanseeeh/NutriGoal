"use client";

import { useEffect, useRef, useState } from "react";

export type Opsi = { nilai: string; label: string };

type Props = {
  nilai: string;
  opsi: readonly Opsi[];
  onPilih: (nilai: string) => void;
  label: string;
};

export default function Pilihan({ nilai, opsi, onPilih, label }: Props) {
  const [buka, setBuka] = useState(false);
  const [sorot, setSorot] = useState(0);
  const wadah = useRef<HTMLDivElement>(null);
  const terpilih = opsi.find((o) => o.nilai === nilai) ?? opsi[0];

  useEffect(() => {
    if (!buka) return;
    const diLuar = (e: MouseEvent) => {
      if (wadah.current && !wadah.current.contains(e.target as Node)) setBuka(false);
    };
    document.addEventListener("mousedown", diLuar);
    return () => document.removeEventListener("mousedown", diLuar);
  }, [buka]);

  function bukaTutup() {
    setSorot(Math.max(0, opsi.findIndex((o) => o.nilai === nilai)));
    setBuka((b) => !b);
  }

  function pilih(v: string) {
    onPilih(v);
    setBuka(false);
  }

  function papanKetik(e: React.KeyboardEvent) {
    if (e.key === "Escape") { setBuka(false); return; }
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      if (!buka) { bukaTutup(); return; }
      const maju = e.key === "ArrowDown" ? 1 : opsi.length - 1;
      setSorot((s) => (s + maju) % opsi.length);
      return;
    }
    if (buka && (e.key === "Enter" || e.key === " ")) {
      e.preventDefault();
      pilih(opsi[sorot].nilai);
    }
  }

  return (
    <div ref={wadah} className="relative">
      <button
        type="button" aria-haspopup="listbox" aria-expanded={buka} aria-label={label}
        onClick={bukaTutup} onKeyDown={papanKetik}
        className={`flex w-full items-center justify-between gap-3 rounded-2xl border
                    bg-neutral-50 px-4 py-3.5 text-left text-base text-black
                    outline-none transition ${
          buka ? "border-neutral-900 bg-white ring-4 ring-black/5"
               : "border-neutral-200 hover:border-neutral-400"}`}
      >
        <span>{terpilih.label}</span>
        <svg viewBox="0 0 24 24" aria-hidden
             className={`h-4 w-4 shrink-0 text-neutral-500 transition-transform ${
               buka ? "rotate-180" : ""}`}
             fill="none" stroke="currentColor" strokeWidth="2.2"
             strokeLinecap="round" strokeLinejoin="round">
          <path d="m6 9 6 6 6-6" />
        </svg>
      </button>

      {buka && (
        <ul role="listbox" aria-label={label}
          className="absolute left-0 right-0 top-full z-20 mt-2 overflow-hidden rounded-2xl
                     border border-neutral-200 bg-white p-1.5 shadow-xl shadow-black/10">
          {opsi.map((o, i) => (
            <li key={o.nilai} role="option" aria-selected={o.nilai === nilai}>
              <button
                type="button" tabIndex={-1} onClick={() => pilih(o.nilai)}
                onMouseEnter={() => setSorot(i)}
                className={`flex w-full items-center justify-between rounded-xl px-3.5 py-2.5
                            text-left text-base transition ${
                  i === sorot ? "bg-neutral-100 text-black" : "text-neutral-600"}`}
              >
                <span>{o.label}</span>
                {o.nilai === nilai && (
                  <svg viewBox="0 0 24 24" className="h-4 w-4 shrink-0" aria-hidden
                       fill="none" stroke="currentColor" strokeWidth="2.4"
                       strokeLinecap="round" strokeLinejoin="round">
                    <path d="m5 12.5 4.5 4.5L19 7" />
                  </svg>
                )}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
