'use client';

import type { Ringkasan } from "@/lib/api";
import { angkaRingkas } from "@/lib/format";

type Props = { ringkasan: Ringkasan | null; onBuka: () => void };

export default function RingkasanRingkas({ ringkasan, onBuka }: Props) {
  const target = ringkasan?.target_kalori ?? 0;
  const masuk = ringkasan?.total_makan ?? 0;
  const sisa = ringkasan?.sisa_kalori ?? 0;
  const persen = target > 0 ? Math.min(100, Math.max(0, (masuk / target) * 100)) : 0;
  const lewat = sisa < 0;

  return (
    <button onClick={onBuka}
      className="flex w-full items-center gap-4 rounded-2xl border border-neutral-200
                 bg-white px-4 py-3 text-left transition hover:border-neutral-400
                 lg:hidden">
      <span className="min-w-0 flex-1">
        <span className="flex items-baseline gap-2">
          <span className="text-xl font-bold text-black">
            {lewat ? angkaRingkas(Math.abs(sisa)) : angkaRingkas(sisa)}
          </span>
          <span className="text-xs text-neutral-500">
            {lewat ? "kkal lewat target" : "kkal sisa hari ini"}
          </span>
        </span>
        <span className="mt-2 block h-1.5 w-full overflow-hidden rounded-full
                         bg-neutral-200">
          <span className={`block h-full rounded-full transition-all ${
            lewat ? "bg-neutral-400" : "bg-black"}`}
            style={{ width: `${persen}%` }} />
        </span>
        <span className="mt-1.5 block text-[11px] text-neutral-400">
          Masuk {angkaRingkas(ringkasan?.total_makan)} · Keluar {angkaRingkas(ringkasan?.total_olahraga)} ·
          Target {angkaRingkas(target)} kkal
        </span>
      </span>

      <svg viewBox="0 0 24 24" aria-hidden
           className="h-4 w-4 shrink-0 text-neutral-400"
           fill="none" stroke="currentColor" strokeWidth="2"
           strokeLinecap="round" strokeLinejoin="round">
        <path d="m9 5 7 7-7 7" />
      </svg>
    </button>
  );
}
