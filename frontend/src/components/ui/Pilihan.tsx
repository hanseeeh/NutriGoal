'use client';

import { useEffect, useRef, useState } from "react";

export type Opsi = { nilai: string; label: string; mati?: boolean };

type Props = {
  nilai: string;
  opsi: readonly Opsi[];
  onPilih: (nilai: string) => void;
  label: string;
  kosong?: string;
};

export default function Pilihan({ nilai, opsi, onPilih, label, kosong }: Props) {
  const [buka, setBuka] = useState(false);
  const [sorot, setSorot] = useState(0);
  const wadah = useRef<HTMLDivElement>(null);
  const daftar = useRef<HTMLUListElement>(null);
  const cocok = opsi.find((o) => o.nilai === nilai);
  const terpilih = cocok ?? (kosong ? null : opsi[0]);

  useEffect(() => {
    if (!buka) return;
    const diLuar = (e: MouseEvent) => {
      if (wadah.current && !wadah.current.contains(e.target as Node)) setBuka(false);
    };
    document.addEventListener("mousedown", diLuar);
    return () => document.removeEventListener("mousedown", diLuar);
  }, [buka]);

  useEffect(() => {
    if (!buka) return;
    daftar.current?.children[sorot]?.scrollIntoView({ block: "nearest" });
  }, [buka, sorot]);

  function bukaTutup() {
    const ada = opsi.findIndex((o) => o.nilai === nilai && !o.mati);
    setSorot(ada >= 0 ? ada : Math.max(0, opsi.findIndex((o) => !o.mati)));
    setBuka((b) => !b);
  }

  function pilih(o: Opsi) {
    if (o.mati) return;
    onPilih(o.nilai);
    setBuka(false);
  }

  function geser(dari: number, arah: number): number {
    for (let i = 1; i <= opsi.length; i++) {
      const j = (dari + arah * i + opsi.length * i) % opsi.length;
      if (!opsi[j].mati) return j;
    }
    return dari;
  }

  function papanKetik(e: React.KeyboardEvent) {
    if (e.key === "Escape") { setBuka(false); return; }
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      if (!buka) { bukaTutup(); return; }
      setSorot((s) => geser(s, e.key === "ArrowDown" ? 1 : -1));
      return;
    }
    if (buka && (e.key === "Enter" || e.key === " ")) {
      e.preventDefault();
      pilih(opsi[sorot]);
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
        <span className={terpilih ? "" : "text-neutral-400"}>
          {terpilih ? terpilih.label : kosong}
        </span>
        <svg viewBox="0 0 24 24" aria-hidden
             className={`h-4 w-4 shrink-0 text-neutral-500 transition-transform ${
               buka ? "rotate-180" : ""}`}
             fill="none" stroke="currentColor" strokeWidth="2.2"
             strokeLinecap="round" strokeLinejoin="round">
          <path d="m6 9 6 6 6-6" />
        </svg>
      </button>

      {buka && (
        <ul role="listbox" aria-label={label} ref={daftar}
          className="absolute left-0 right-0 top-full z-20 mt-2 max-h-64 overflow-y-auto
                     overscroll-contain rounded-2xl border border-neutral-200 bg-white
                     p-1.5 shadow-xl shadow-black/10">
          {opsi.map((o, i) => (
            <li key={o.nilai} role="option" aria-selected={o.nilai === nilai}
              aria-disabled={o.mati}>
              <button
                type="button" tabIndex={-1} onClick={() => pilih(o)}
                disabled={o.mati}
                onMouseEnter={() => { if (!o.mati) setSorot(i); }}
                className={`flex w-full items-center justify-between rounded-xl px-3.5 py-2.5
                            text-left text-base transition ${
                  o.mati ? "cursor-not-allowed text-neutral-300"
                    : i === sorot ? "bg-neutral-100 text-black" : "text-neutral-600"}`}
              >
                <span>{o.label}</span>
                {o.nilai === nilai && !o.mati && (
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
