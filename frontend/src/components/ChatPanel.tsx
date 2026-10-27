"use client";

import { useEffect, useRef, useState } from "react";
import KerangkaChat from "@/components/KerangkaChat";
import { api, type Pesan, type Ringkasan } from "@/lib/api";

type Props = {
  pesanAwal: Pesan[];
  onRingkasan: (r: Ringkasan) => void;
  memuatAwal?: boolean;
  tanggalLampau?: string | null;
  onKembaliHariIni?: () => void;
  nama?: string | null;
  targetKalori?: number | null;
};

const JEDA_PETUNJUK = 5;

const CONTOH = [
  "gua abis makan nasgor 1 porsi",
  "tadi jogging 30 menit",
  "sisa kaloriku berapa?",
  "enaknya makan apa ya?",
];

export default function ChatPanel({
  pesanAwal, onRingkasan, memuatAwal = false,
  tanggalLampau = null, onKembaliHariIni, nama, targetKalori,
}: Props) {
  const [pesan, setPesan] = useState<Pesan[]>(pesanAwal);
  const [teks, setTeks] = useState("");
  const [memuat, setMemuat] = useState(false);
  const [detik, setDetik] = useState(0);
  const bawah = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!memuat) return;
    const jam = window.setInterval(() => setDetik((d) => d + 1), 1000);
    return () => {
      clearInterval(jam);
      setDetik(0);
    };
  }, [memuat]);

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
      const hasil = await api.chat(bersih);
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
    <section className="flex h-full flex-col rounded-3xl border border-neutral-200 bg-white">
      <header className="flex items-start justify-between gap-4 border-b
                         border-neutral-100 px-6 py-5">
        <div className="min-w-0">
          <h2 className="text-lg font-bold tracking-tight text-black">
            {tanggalLampau
              ? new Date(`${tanggalLampau}T00:00:00`).toLocaleDateString("id-ID", {
                  weekday: "long", day: "numeric", month: "long", year: "numeric" })
              : "Percakapan"}
          </h2>
          <p className="mt-0.5 text-sm text-neutral-500">
            {tanggalLampau
              ? "Percakapan hari lampau. Hanya bisa dibaca."
              : "Lapor makan atau olahraga, cek progres, minta menu. Pakai bahasa sehari-hari."}
          </p>
        </div>

        {tanggalLampau && (
          <button onClick={onKembaliHariIni}
            className="shrink-0 rounded-full border border-neutral-300 px-4 py-2
                       text-xs font-semibold text-neutral-700 transition
                       hover:border-black hover:text-black">
            Hari ini
          </button>
        )}
      </header>

      <div className="flex-1 space-y-3 overflow-y-auto px-6 py-5">
        {memuatAwal && pesan.length === 0 && <KerangkaChat />}

        {!memuatAwal && !tanggalLampau && pesan.length === 0 && (
          <div className="flex h-full flex-col items-center justify-center px-4
                          text-center">
            <span className="flex h-14 w-14 items-center justify-center rounded-2xl
                             bg-neutral-100 text-2xl" aria-hidden>👋</span>
            <p className="mt-4 text-lg font-bold text-black">
              {nama ? `Halo ${nama}, hari baru!` : "Hari baru dimulai"}
            </p>
            <p className="mt-2 max-w-sm text-sm leading-relaxed text-neutral-500">
              {targetKalori
                ? `Jatah kalorimu hari ini ${Math.round(targetKalori)
                    .toLocaleString("id-ID")} kkal. Ceritakan apa yang sudah kamu
                   makan, atau olahraga apa yang tadi kamu lakukan.`
                : "Ceritakan apa yang sudah kamu makan, atau olahraga apa yang tadi kamu lakukan."}
            </p>
            <p className="mt-3 text-xs text-neutral-400">
              Catatan kemarin tersimpan di Riwayat.
            </p>
          </div>
        )}

        {pesan.map((p, i) => (
          <div key={i} className={p.peran === "pengguna" ? "flex justify-end" : "flex justify-start"}>
            <div
              className={
                "max-w-[78%] whitespace-pre-wrap rounded-2xl px-4 py-3 text-sm leading-relaxed " +
                (p.peran === "pengguna"
                  ? "bg-black text-white"
                  : "bg-neutral-100 text-neutral-800")
              }
            >
              {p.teks}
            </div>
          </div>
        ))}

        {memuat && (
          <div className="flex justify-start">
            <p className="flex items-center gap-2 py-1 pl-1 text-xs text-neutral-500"
               role="status">
              <span className="flex items-center gap-1" aria-hidden>
                {[0, 180, 360].map((jeda) => (
                  <span key={jeda}
                    className="titik-pikir h-1.5 w-1.5 rounded-full bg-neutral-500"
                    style={{ animationDelay: `${jeda}ms` }} />
                ))}
              </span>
              <span className="tabular-nums">{detik}s</span>
              <span className="text-neutral-300">·</span>
              <span>Menyiapkan jawaban</span>
              {detik >= JEDA_PETUNJUK && (
                <span className="text-neutral-400">· biasanya 10–20 detik</span>
              )}
            </p>
          </div>
        )}
        <div ref={bawah} />
      </div>

      {!tanggalLampau && (
        <div className="flex gap-2 overflow-x-auto px-6 pb-3">
          {CONTOH.map((c) => (
            <button key={c} onClick={() => kirim(c)} disabled={memuat}
              className="shrink-0 whitespace-nowrap rounded-full border border-neutral-200
                         px-3.5 py-1.5 text-xs text-neutral-600 transition
                         hover:border-black hover:text-black disabled:opacity-50">
              {c}
            </button>
          ))}
        </div>
      )}

      {tanggalLampau ? (
        <div className="border-t border-neutral-100 px-6 py-5 text-center">
          <p className="text-sm text-neutral-500">
            Kamu sedang melihat percakapan hari lampau.
          </p>
          <button onClick={onKembaliHariIni}
            className="mt-3 rounded-full bg-black px-6 py-3 text-sm font-semibold
                       text-white transition hover:bg-neutral-800">
            Lanjut mencatat hari ini
          </button>
        </div>
      ) : (
      <form
        onSubmit={(e) => { e.preventDefault(); kirim(teks); }}
        className="flex gap-2 border-t border-neutral-100 p-4"
      >
        <input
          value={teks}
          onChange={(e) => setTeks(e.target.value)}
          placeholder="Tulis pesan…"
          maxLength={500}
          className="min-w-0 flex-1 rounded-full border border-neutral-200 bg-neutral-50
                     px-5 py-3 text-sm text-black placeholder-neutral-400 outline-none
                     transition focus:border-neutral-900 focus:bg-white
                     focus:ring-4 focus:ring-black/5"
        />
        <button type="submit" disabled={memuat || !teks.trim()}
          className="shrink-0 rounded-full bg-black px-5 py-3 text-sm font-semibold
                     text-white transition hover:bg-neutral-800 active:scale-[0.99]
                     disabled:cursor-not-allowed disabled:bg-neutral-300 sm:px-6">
          Kirim
        </button>
      </form>
      )}
    </section>
  );
}
