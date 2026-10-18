"use client";

import { useEffect, useRef, useState } from "react";
import { api, type Pesan, type Ringkasan } from "@/lib/api";

type Props = {
  penggunaId: string;
  pesanAwal: Pesan[];
  onRingkasan: (r: Ringkasan) => void;
};

const CONTOH = [
  "gua abis makan nasgor 1 porsi",
  "tadi jogging 30 menit",
  "sisa kaloriku berapa?",
  "enaknya makan apa ya?",
];

export default function ChatPanel({ penggunaId, pesanAwal, onRingkasan }: Props) {
  const [pesan, setPesan] = useState<Pesan[]>(pesanAwal);
  const [teks, setTeks] = useState("");
  const [memuat, setMemuat] = useState(false);
  const bawah = useRef<HTMLDivElement>(null);

  // Badan blok (bukan arrow ringkas): useEffect tak boleh mengembalikan nilai
  // selain fungsi pembersih.
  useEffect(() => {
    setPesan(pesanAwal);
  }, [pesanAwal]);

  useEffect(() => {
    bawah.current?.scrollIntoView({ behavior: "smooth" });
  }, [pesan, memuat]);

  async function kirim(isi: string) {
    const bersih = isi.trim();
    if (!bersih || memuat) return;
    setPesan((p) => [...p, { peran: "pengguna", teks: bersih }]);
    setTeks("");
    setMemuat(true);
    try {
      const hasil = await api.chat(penggunaId, bersih);
      setPesan((p) => [...p, { peran: "asisten", teks: hasil.balasan }]);
      onRingkasan(hasil.ringkasan);
    } catch (err) {
      setPesan((p) => [
        ...p,
        { peran: "asisten", teks: `[Gagal menghubungi server: ${
            err instanceof Error ? err.message : "tidak diketahui"}]` },
      ]);
    } finally {
      setMemuat(false);
    }
  }

  return (
    <section className="flex h-full flex-col rounded-xl border border-neutral-200 bg-white">
      <header className="border-b border-neutral-200 px-4 py-3">
        <h2 className="text-sm font-bold text-neutral-900">Percakapan</h2>
        <p className="text-xs text-neutral-500">
          Lapor makan / olahraga, cek progres, atau minta menu — pakai bahasa sehari-hari.
        </p>
      </header>

      <div className="flex-1 space-y-3 overflow-y-auto px-4 py-4">
        {pesan.map((p, i) => (
          <div key={i} className={p.peran === "pengguna" ? "flex justify-end" : "flex justify-start"}>
            <div
              className={
                "max-w-[80%] whitespace-pre-wrap rounded-2xl px-4 py-2.5 text-sm leading-relaxed " +
                (p.peran === "pengguna"
                  ? "bg-red-700 text-white"
                  : "bg-neutral-100 text-neutral-800")
              }
            >
              {p.teks}
            </div>
          </div>
        ))}

        {memuat && (
          <div className="flex justify-start">
            <div className="rounded-2xl bg-neutral-100 px-4 py-3">
              <span className="flex gap-1">
                {[0, 150, 300].map((d) => (
                  <span key={d}
                    className="h-2 w-2 animate-bounce rounded-full bg-neutral-400"
                    style={{ animationDelay: `${d}ms` }} />
                ))}
              </span>
            </div>
          </div>
        )}
        <div ref={bawah} />
      </div>

      {pesan.length <= 3 && (
        <div className="flex flex-wrap gap-2 px-4 pb-2">
          {CONTOH.map((c) => (
            <button key={c} onClick={() => kirim(c)} disabled={memuat}
              className="rounded-full border border-neutral-300 px-3 py-1 text-xs text-neutral-600
                         hover:border-red-400 hover:text-red-700 disabled:opacity-50">
              {c}
            </button>
          ))}
        </div>
      )}

      <form
        onSubmit={(e) => { e.preventDefault(); kirim(teks); }}
        className="flex gap-2 border-t border-neutral-200 p-3"
      >
        <input
          value={teks}
          onChange={(e) => setTeks(e.target.value)}
          placeholder="Tulis pesan…"
          maxLength={500}
          className="flex-1 rounded-lg border border-neutral-300 px-3 py-2 text-sm text-neutral-900
                     outline-none focus:border-red-500 focus:ring-1 focus:ring-red-500"
        />
        <button type="submit" disabled={memuat || !teks.trim()}
          className="rounded-lg bg-red-700 px-4 py-2 text-sm font-semibold text-white
                     hover:bg-red-800 disabled:cursor-not-allowed disabled:bg-neutral-300">
          Kirim
        </button>
      </form>
    </section>
  );
}
