"use client";

import type { CatatanMakan, CatatanOlahraga, Ringkasan } from "@/lib/api";

type Props = {
  ringkasan: Ringkasan | null;
  makan: CatatanMakan[];
  olahraga: CatatanOlahraga[];
  namaPengguna: string | null;
  onTutupHari: () => void;
  sibuk: boolean;
};

const n = (v: number | null | undefined) =>
  v == null ? "—" : Math.round(v).toLocaleString("id-ID");

function Baris({ label, nilai, warna = "text-neutral-900" }:
  { label: string; nilai: string; warna?: string }) {
  return (
    <div className="flex items-baseline justify-between py-1.5">
      <span className="text-xs text-neutral-500">{label}</span>
      <span className={`text-sm font-semibold ${warna}`}>{nilai}</span>
    </div>
  );
}

export default function DashboardPanel({
  ringkasan, makan, olahraga, namaPengguna, onTutupHari, sibuk,
}: Props) {
  const target = ringkasan?.target_kalori ?? 0;
  const net = ringkasan?.net_kalori ?? 0;
  const sisa = ringkasan?.sisa_kalori ?? 0;
  const persen = target > 0 ? Math.min(100, Math.max(0, (net / target) * 100)) : 0;
  const lewat = sisa < 0;

  return (
    <aside className="flex h-full flex-col gap-4 overflow-y-auto">
      {/* Ringkasan kalori */}
      <section className="rounded-xl border border-neutral-200 bg-white p-4">
        <h2 className="text-sm font-bold text-neutral-900">
          Hari Ini{namaPengguna ? ` — ${namaPengguna}` : ""}
        </h2>

        <div className="mt-3">
          <div className="flex items-end justify-between">
            <span className="text-3xl font-bold text-neutral-900">{n(net)}</span>
            <span className="text-xs text-neutral-500">dari target {n(target)} kkal</span>
          </div>
          <div className="mt-2 h-2.5 w-full overflow-hidden rounded-full bg-neutral-200">
            <div
              className={`h-full rounded-full transition-all ${lewat ? "bg-red-600" : "bg-green-600"}`}
              style={{ width: `${persen}%` }}
            />
          </div>
          <p className={`mt-1.5 text-xs font-semibold ${lewat ? "text-red-600" : "text-green-700"}`}>
            {lewat ? `Lewat ${n(Math.abs(sisa))} kkal` : `Sisa jatah ${n(sisa)} kkal`}
          </p>
        </div>

        <div className="mt-3 divide-y divide-neutral-100 border-t border-neutral-100 pt-1">
          <Baris label="Masuk (makan)" nilai={`${n(ringkasan?.total_makan)} kkal`} />
          <Baris label="Keluar (olahraga)" nilai={`−${n(ringkasan?.total_olahraga)} kkal`}
            warna="text-orange-700" />
          <Baris label="Bersih (net)" nilai={`${n(net)} kkal`} />
        </div>
      </section>

      {/* Target & makro */}
      <section className="rounded-xl border border-neutral-200 bg-white p-4">
        <h2 className="text-sm font-bold text-neutral-900">Target Gizi</h2>
        <div className="mt-2 divide-y divide-neutral-100">
          <Baris label="BMR" nilai={`${n(ringkasan?.bmr)} kkal`} />
          <Baris label="TDEE" nilai={`${n(ringkasan?.tdee)} kkal`} />
          <Baris label={`Target (${ringkasan?.goal ?? "—"})`} nilai={`${n(target)} kkal`} />
          <Baris label="Protein" nilai={`${n(ringkasan?.protein_g)} g`} />
          <Baris label="Lemak" nilai={`${n(ringkasan?.lemak_g)} g`} />
          <Baris label="Karbohidrat" nilai={`${n(ringkasan?.karbo_g)} g`} />
        </div>
      </section>

      {/* Catatan hari ini */}
      <section className="rounded-xl border border-neutral-200 bg-white p-4">
        <h2 className="text-sm font-bold text-neutral-900">Catatan Hari Ini</h2>

        <h3 className="mt-3 text-xs font-semibold text-neutral-500">MAKANAN</h3>
        {makan.length === 0 ? (
          <p className="mt-1 text-xs text-neutral-400">Belum ada.</p>
        ) : (
          <ul className="mt-1 space-y-1">
            {makan.map((m, i) => (
              <li key={i} className="flex justify-between text-sm">
                <span className="truncate pr-2 text-neutral-700">{m.nama}</span>
                <span className="shrink-0 font-medium text-neutral-900">
                  {n(Number(m.kalori))} kkal
                </span>
              </li>
            ))}
          </ul>
        )}

        <h3 className="mt-4 text-xs font-semibold text-neutral-500">OLAHRAGA</h3>
        {olahraga.length === 0 ? (
          <p className="mt-1 text-xs text-neutral-400">Belum ada.</p>
        ) : (
          <ul className="mt-1 space-y-1">
            {olahraga.map((o, i) => (
              <li key={i} className="flex justify-between text-sm">
                <span className="truncate pr-2 text-neutral-700">
                  {o.nama} · {Number(o.durasi_jam) * 60} mnt
                </span>
                <span className="shrink-0 font-medium text-orange-700">
                  −{n(Number(o.kalori))} kkal
                </span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <button onClick={onTutupHari} disabled={sibuk}
        className="rounded-xl border border-neutral-300 px-4 py-2.5 text-sm font-semibold
                   text-neutral-700 hover:border-red-400 hover:text-red-700
                   disabled:cursor-not-allowed disabled:opacity-50">
        Tutup hari & lihat progres
      </button>
    </aside>
  );
}
