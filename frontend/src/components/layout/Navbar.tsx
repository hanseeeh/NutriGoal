"use client";

import { useEffect, useState } from "react";
import Logo from "@/components/ui/Logo";

type Props = { onDaftar: () => void };

const AMBANG_NAIK = 100;
const AMBANG_TURUN = 40;

const TAUTAN = [
  { label: "Fitur", href: "#fitur" },
  { label: "Cara kerja", href: "#cara-kerja" },
  { label: "Kenapa Kita", href: "#kenapa" },
  { label: "FAQ", href: "#faq" },
];

const HALUS = "transition-all duration-700 ease-[cubic-bezier(0.22,1,0.36,1)]";

export default function Navbar({ onDaftar }: Props) {
  const [menyusut, setMenyusut] = useState(false);
  const [buka, setBuka] = useState(false);

  useEffect(() => {
    function pantau() {
      setMenyusut((dulu) =>
        dulu ? window.scrollY > AMBANG_TURUN : window.scrollY > AMBANG_NAIK,
      );
    }
    const rangka = requestAnimationFrame(pantau);
    window.addEventListener("scroll", pantau, { passive: true });
    return () => {
      cancelAnimationFrame(rangka);
      window.removeEventListener("scroll", pantau);
    };
  }, []);

  return (
    <header className="sticky top-0 z-50 md:px-6 md:pb-4 md:pt-5">
      <div
        className={`${HALUS} mx-auto flex w-full max-w-none items-center justify-between
                    border-0 border-b border-neutral-200 bg-white px-4 py-3 shadow-none
                    md:border ${
          menyusut
            ? "md:max-w-[920px] md:rounded-full md:border-neutral-200 md:bg-white/75 md:px-6 md:shadow-xl md:shadow-black/[0.07] md:backdrop-blur-xl"
            : "md:max-w-[1240px] md:rounded-2xl md:border-transparent md:bg-transparent md:px-2 md:shadow-none md:backdrop-blur-0"
        }`}
      >
        <a href="#" className="flex shrink-0 items-center gap-2.5">
          <Logo tulisan={false} />
          <span
            className={`${HALUS} max-w-[140px] overflow-hidden whitespace-nowrap text-base font-bold tracking-tight text-black opacity-100 ${
              menyusut ? "md:max-w-0 md:opacity-0" : "md:max-w-[140px] md:opacity-100"
            }`}
          >
            NutriGoal
          </span>
        </a>

        <nav className="hidden items-center gap-8 md:flex">
          {TAUTAN.map(({ label, href }) => (
            <a key={href} href={href}
              className="group relative whitespace-nowrap text-base font-medium
                         text-neutral-700 transition-colors hover:text-black">
              {label}
              <span className="absolute -bottom-1.5 left-0 h-0.5 w-0 bg-black
                               transition-all duration-300 group-hover:w-full" />
            </a>
          ))}
        </nav>

        <button onClick={onDaftar}
          className="hidden whitespace-nowrap rounded-full bg-black px-5 py-2.5 text-sm
                     font-semibold text-white transition hover:bg-neutral-800
                     active:scale-[0.98] md:inline-block">
          Coba Sekarang!
        </button>

        <button type="button" aria-label="Buka menu" aria-expanded={buka}
          onClick={() => setBuka((b) => !b)}
          className="flex flex-col items-end gap-1.5 py-1 md:hidden">
          <span className={`h-0.5 w-6 bg-black transition-transform duration-300 ${
            buka ? "translate-y-2 rotate-45" : ""}`} />
          <span className={`h-0.5 w-6 bg-black transition-opacity duration-300 ${
            buka ? "opacity-0" : "opacity-100"}`} />
          <span className={`h-0.5 w-6 bg-black transition-transform duration-300 ${
            buka ? "-translate-y-2 -rotate-45" : ""}`} />
        </button>
      </div>

      <div className={`overflow-hidden px-4 transition-all duration-500
                       ease-[cubic-bezier(0.22,1,0.36,1)] md:hidden ${
        buka ? "mt-2 max-h-96 opacity-100" : "mt-0 max-h-0 opacity-0"}`}>
        <nav className="flex flex-col gap-1 rounded-2xl border border-neutral-200
                        bg-white p-3 shadow-xl shadow-black/5">
          {TAUTAN.map(({ label, href }) => (
            <a key={href} href={href} onClick={() => setBuka(false)}
              className="rounded-xl px-4 py-3 text-base font-medium text-neutral-700
                         transition hover:bg-neutral-100 hover:text-black">
              {label}
            </a>
          ))}
          <button onClick={() => { setBuka(false); onDaftar(); }}
            className="mt-1 rounded-full bg-black px-5 py-3 text-sm font-semibold
                       text-white transition hover:bg-neutral-800">
            Coba Sekarang!
          </button>
        </nav>
      </div>
    </header>
  );
}
