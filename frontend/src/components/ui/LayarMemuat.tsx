"use client";

import { useEffect, useState } from "react";
import Logo from "@/components/ui/Logo";

type Props = { pesan: string; catatan?: string };

const JEDA_TITIK = [0, 180, 360];

export default function LayarMemuat({ pesan, catatan }: Props) {
  const [detik, setDetik] = useState(0);

  useEffect(() => {
    const jam = setInterval(() => setDetik((d) => d + 1), 1000);
    return () => clearInterval(jam);
  }, []);

  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-7
                    bg-white px-6" role="status" aria-live="polite">
      <Logo ukuran="besar" tulisan={false} />

      <span className="flex items-center gap-2" aria-hidden>
        {JEDA_TITIK.map((jeda) => (
          <span key={jeda} className="titik-pikir h-2.5 w-2.5 rounded-full bg-black"
            style={{ animationDelay: `${jeda}ms` }} />
        ))}
      </span>

      <div className="text-center">
        <p className="text-base font-semibold text-black">{pesan}</p>
        {catatan && (
          <p className="mt-2 text-sm text-neutral-500">{catatan}</p>
        )}
        <p className="mt-4 text-sm tabular-nums text-neutral-400">{detik}s</p>
      </div>
    </div>
  );
}
