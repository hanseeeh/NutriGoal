'use client';

import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";

const MAKS = 2000;
const MIN = 3;

type Props = {
  halaman: string;
  onTutup: () => void;
  onTerkirim: (pesan: string) => void;
};

export default function MasukanDialog({ halaman, onTutup, onTerkirim }: Props) {
  const [teks, setTeks] = useState("");
  const [kirim, setKirim] = useState(false);
  const [galat, setGalat] = useState<string | null>(null);
  const area = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    const fokus = requestAnimationFrame(() => area.current?.focus());
    return () => cancelAnimationFrame(fokus);
  }, []);

  useEffect(() => {
    function tombol(e: KeyboardEvent) {
      if (e.key === "Escape") onTutup();
    }
    window.addEventListener("keydown", tombol);
    return () => window.removeEventListener("keydown", tombol);
  }, [onTutup]);

  const bersih = teks.trim();
  const bisaKirim = bersih.length >= MIN && !kirim;

  async function simpan() {
    if (!bisaKirim) return;
    setKirim(true);
    setGalat(null);
    try {
      const h = await api.kirimMasukan(bersih, halaman);
      onTerkirim(h.pesan);
      onTutup();
    } catch (e) {
      setGalat(e instanceof Error ? e.message : "Gagal mengirim masukan.");
      setKirim(false);
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-black/40
                    p-0 backdrop-blur-sm sm:items-center sm:p-6"
      onClick={onTutup}>
      <div role="dialog" aria-modal aria-label="Beri masukan"
        onClick={(e) => e.stopPropagation()}
        className="muncul muncul-tampil w-full max-w-lg rounded-t-3xl bg-white p-6
                   shadow-2xl sm:rounded-3xl">
        <h2 className="text-lg font-bold tracking-tight text-black">Beri Masukanmu</h2>
        <p className="mt-1.5 text-sm text-neutral-500">
          Ada yang keliru, membingungkan, atau kurang? Tulis apa adanya ini
          dipakai untuk memperbaiki aplikasi.
        </p>

        <textarea ref={area} value={teks} maxLength={MAKS}
          onChange={(e) => setTeks(e.target.value)}
          placeholder="Misalnya: kalori nasi padang kelihatan terlalu rendah, atau tombol riwayat susah dicari di HP."
          rows={5}
          className="mt-4 w-full resize-none rounded-2xl border border-neutral-200
                     px-4 py-3 text-sm text-black outline-none transition
                     placeholder:text-neutral-400 focus:border-black" />

        <div className="mt-1 flex items-center justify-between text-xs">
          <span className="text-neutral-400">
            {bersih.length < MIN ? `Minimal ${MIN} karakter` : ""}
          </span>
          <span className={teks.length >= MAKS ? "font-semibold text-black"
                                               : "text-neutral-400"}>
            {teks.length}/{MAKS}
          </span>
        </div>

        {galat && (
          <p className="mt-3 rounded-xl bg-neutral-100 px-4 py-3 text-sm text-black">
            {galat}
          </p>
        )}

        <div className="mt-5 flex gap-2.5">
          <button onClick={onTutup}
            className="flex-1 rounded-xl border border-neutral-200 px-4 py-3
                       text-sm font-semibold text-neutral-600 transition
                       hover:bg-neutral-100 hover:text-black">
            Batal
          </button>
          <button onClick={simpan} disabled={!bisaKirim}
            className="flex-1 rounded-xl bg-black px-4 py-3 text-sm font-semibold
                       text-white transition hover:bg-neutral-800
                       disabled:cursor-not-allowed disabled:bg-neutral-300">
            {kirim ? "Mengirim…" : "Kirim"}
          </button>
        </div>
      </div>
    </div>
  );
}
