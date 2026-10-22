"use client";

import { useEffect, useState } from "react";

const LAJU_KETIK = 42;
const JEDA_HASIL = 420;
const JEDA_PINDAH = 2800;

const CONTOH = [
  {
    teks: "gua abis makan nasgor 1 porsi",
    label: "Nasi goreng",
    rinci: "1 porsi · 465 kkal",
    tanda: "makanan",
  },
  {
    teks: "tadi jogging 30 menit",
    label: "Jogging",
    rinci: "30 menit · −203 kkal",
    tanda: "olahraga",
  },
  {
    teks: "sisa kaloriku berapa?",
    label: "Sisa jatah hari ini",
    rinci: "1.049 kkal",
    tanda: "progres",
  },
];

export default function DemoLapor() {
  const [indeks, setIndeks] = useState(0);
  const [ketik, setKetik] = useState(0);
  const [fase, setFase] = useState<"mengetik" | "hasil">("mengetik");

  const kini = CONTOH[indeks];
  const selesaiKetik = ketik >= kini.teks.length;

  useEffect(() => {
    let jam: number;
    if (fase === "mengetik") {
      jam = window.setTimeout(
        () => (selesaiKetik ? setFase("hasil") : setKetik((k) => k + 1)),
        selesaiKetik ? JEDA_HASIL : LAJU_KETIK,
      );
    } else {
      jam = window.setTimeout(() => {
        setIndeks((i) => (i + 1) % CONTOH.length);
        setKetik(0);
        setFase("mengetik");
      }, JEDA_PINDAH);
    }
    return () => clearTimeout(jam);
  }, [fase, ketik, selesaiKetik]);

  return (
    <div className="relative w-full max-w-[460px]">
      <div className="absolute -inset-6 -z-10 rounded-[3rem] bg-neutral-100" />

      <div className="overflow-hidden rounded-[2rem] border border-neutral-200 bg-white
                      shadow-2xl shadow-black/[0.07]">
        <div className="flex items-center gap-2 border-b border-neutral-100 px-5 py-3.5">
          <span className="h-2.5 w-2.5 rounded-full bg-neutral-200" />
          <span className="h-2.5 w-2.5 rounded-full bg-neutral-200" />
          <span className="h-2.5 w-2.5 rounded-full bg-neutral-200" />
          <span className="ml-2 text-xs font-medium text-neutral-400">Percakapan</span>
        </div>

        <div className="flex min-h-[244px] flex-col justify-end gap-3 px-5 py-5">
          <div className="flex justify-end">
            <div className="max-w-[88%] rounded-2xl rounded-br-md bg-black px-4 py-3
                            text-sm leading-relaxed text-white">
              {kini.teks.slice(0, ketik)}
              {!selesaiKetik && (
                <span className="kursor-ketik ml-0.5 inline-block h-[1.05em] w-[2px]
                                 translate-y-[2px] bg-white" />
              )}
            </div>
          </div>

          <div className={`flex justify-start transition-all duration-500 ${
            fase === "hasil" ? "translate-y-0 opacity-100" : "translate-y-2 opacity-0"}`}>
            <div className="w-full max-w-[90%] rounded-2xl rounded-bl-md border
                            border-neutral-200 bg-neutral-50 px-4 py-3.5">
              <span className="text-[10px] font-semibold uppercase tracking-[0.16em]
                               text-neutral-400">
                {kini.tanda}
              </span>
              <p className="mt-1.5 text-sm font-bold text-black">{kini.label}</p>
              <p className="text-sm text-neutral-500">{kini.rinci}</p>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-2 border-t border-neutral-100 px-5 py-4">
          <div className="flex-1 rounded-full bg-neutral-100 px-4 py-2.5 text-xs
                          text-neutral-400">
            Tulis pesan…
          </div>
          <span className="flex h-9 w-9 items-center justify-center rounded-full bg-black">
            <svg viewBox="0 0 24 24" className="h-4 w-4 text-white" aria-hidden
                 fill="none" stroke="currentColor" strokeWidth="2.2"
                 strokeLinecap="round" strokeLinejoin="round">
              <path d="M5 12h13M12 5l7 7-7 7" />
            </svg>
          </span>
        </div>
      </div>

      <div className="mengambang absolute -right-5 -top-5 rounded-2xl border
                      border-neutral-200 bg-white px-4 py-3 shadow-xl shadow-black/5">
        <p className="text-[10px] font-semibold uppercase tracking-[0.14em] text-neutral-400">
          Sisa hari ini
        </p>
        <p className="text-lg font-bold text-black">1.049 kkal</p>
      </div>
    </div>
  );
}
