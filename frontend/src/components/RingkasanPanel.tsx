"use client";

import type {
  CatatanMakan, CatatanOlahraga, HariRiwayat, Ringkasan,
} from "@/lib/api";

type Props = {
  ringkasan: Ringkasan | null;
  makan: CatatanMakan[];
  olahraga: CatatanOlahraga[];
  riwayat: HariRiwayat[];
  onTutupHari: () => void;
  sibuk: boolean;
};

const n = (v: number | null | undefined) =>
  v == null ? "—" : Math.round(v).toLocaleString("id-ID");

const HARI = ["Min", "Sen", "Sel", "Rab", "Kam", "Jum", "Sab"];

function Kartu({ judul, anak }: { judul: string; anak: React.ReactNode }) {
  return (
    <section className="rounded-3xl border border-neutral-200 bg-white p-5">
      <h2 className="text-xs font-semibold uppercase tracking-[0.14em] text-neutral-400">
        {judul}
      </h2>
      {anak}
    </section>
  );
}

function Baris({ label, nilai }: { label: string; nilai: string }) {
  return (
    <div className="flex items-baseline justify-between py-2">
      <span className="text-sm text-neutral-500">{label}</span>
      <span className="text-sm font-semibold text-black">{nilai}</span>
    </div>
  );
}

function Cincin({ persen, lewat }: { persen: number; lewat: boolean }) {
  const r = 52, keliling = 2 * Math.PI * r;
  return (
    <svg viewBox="0 0 128 128" className="h-32 w-32 -rotate-90" aria-hidden>
      <circle cx="64" cy="64" r={r} fill="none" stroke="currentColor" strokeWidth="12"
              className="text-white/15" />
      {persen > 0 && (
        <circle cx="64" cy="64" r={r} fill="none" stroke="currentColor" strokeWidth="12"
                strokeLinecap="round"
                className={lewat ? "text-white/50" : "text-white"}
                strokeDasharray={`${(keliling * persen) / 100} ${keliling}`} />
      )}
    </svg>
  );
}

export default function RingkasanPanel({
  ringkasan, makan, olahraga, riwayat, onTutupHari, sibuk,
}: Props) {
  const target = ringkasan?.target_kalori ?? 0;
  const net = ringkasan?.net_kalori ?? 0;
  const sisa = ringkasan?.sisa_kalori ?? 0;
  const persen = target > 0 ? Math.min(100, Math.max(0, (net / target) * 100)) : 0;
  const lewat = sisa < 0;
  const tertinggi = Math.max(1, ...riwayat.map((h) => h.net_kalori));

  return (
    <aside className="flex h-full flex-col gap-4 overflow-y-auto pb-1">
      <section className="rounded-3xl bg-black p-6 text-white">
        <h2 className="text-xs font-semibold uppercase tracking-[0.14em] text-white/50">
          Hari ini
        </h2>
        <div className="mt-4 flex items-center gap-5">
          <div className="relative shrink-0">
            <Cincin persen={persen} lewat={lewat} />
            <div className="absolute inset-0 flex flex-col items-center justify-center">
              <span className="text-2xl font-bold">{n(net)}</span>
              <span className="text-[11px] text-white/60">kkal</span>
            </div>
          </div>
          <div className="min-w-0">
            <p className="text-sm text-white/60">dari target</p>
            <p className="text-lg font-semibold">{n(target)} kkal</p>
            <p className="mt-3 text-sm font-semibold">
              {lewat ? `Lewat ${n(Math.abs(sisa))} kkal` : `Sisa ${n(sisa)} kkal`}
            </p>
          </div>
        </div>

        <div className="mt-5 grid grid-cols-3 gap-3 border-t border-white/15 pt-4">
          <div>
            <p className="text-[11px] text-white/50">Masuk</p>
            <p className="text-sm font-semibold">{n(ringkasan?.total_makan)}</p>
          </div>
          <div>
            <p className="text-[11px] text-white/50">Keluar</p>
            <p className="text-sm font-semibold">−{n(ringkasan?.total_olahraga)}</p>
          </div>
          <div>
            <p className="text-[11px] text-white/50">Bersih</p>
            <p className="text-sm font-semibold">{n(net)}</p>
          </div>
        </div>
      </section>

      <Kartu judul="Target gizi" anak={
        <div className="mt-2 divide-y divide-neutral-100">
          <Baris label="BMR" nilai={`${n(ringkasan?.bmr)} kkal`} />
          <Baris label="TDEE" nilai={`${n(ringkasan?.tdee)} kkal`} />
          <Baris label={`Target (${ringkasan?.goal ?? "—"})`} nilai={`${n(target)} kkal`} />
          <Baris label="Protein" nilai={`${n(ringkasan?.protein_g)} g`} />
          <Baris label="Lemak" nilai={`${n(ringkasan?.lemak_g)} g`} />
          <Baris label="Karbohidrat" nilai={`${n(ringkasan?.karbo_g)} g`} />
        </div>
      } />

      <Kartu judul="Catatan hari ini" anak={
        <div className="mt-3 space-y-4">
          <div>
            <p className="text-xs font-semibold text-neutral-500">Makanan</p>
            {makan.length === 0 ? (
              <p className="mt-1 text-sm text-neutral-400">Belum ada.</p>
            ) : (
              <ul className="mt-1.5 space-y-1.5">
                {makan.map((m, i) => (
                  <li key={i} className="flex justify-between gap-3 text-sm">
                    <span className="truncate text-neutral-700">{m.nama}</span>
                    <span className="shrink-0 font-semibold text-black">
                      {n(Number(m.kalori))} kkal
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </div>

          <div>
            <p className="text-xs font-semibold text-neutral-500">Olahraga</p>
            {olahraga.length === 0 ? (
              <p className="mt-1 text-sm text-neutral-400">Belum ada.</p>
            ) : (
              <ul className="mt-1.5 space-y-1.5">
                {olahraga.map((o, i) => (
                  <li key={i} className="flex justify-between gap-3 text-sm">
                    <span className="truncate text-neutral-700">
                      {o.nama} · {Math.round(Number(o.durasi_jam) * 60)} mnt
                    </span>
                    <span className="shrink-0 font-semibold text-neutral-500">
                      −{n(Number(o.kalori))} kkal
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      } />

      <Kartu judul="Riwayat hari" anak={
        riwayat.length === 0 ? (
          <p className="mt-3 text-sm text-neutral-400">
            Belum ada hari yang ditutup. Tekan tombol di bawah untuk menyimpan hari ini.
          </p>
        ) : (
          <>
            <div className="mt-4 flex h-24 items-end gap-1.5">
              {riwayat.slice(-14).map((h) => (
                <div key={h.tanggal} className="flex flex-1 flex-col items-center gap-1.5">
                  <div className="flex w-full flex-1 items-end">
                    <div
                      className={`w-full rounded-t-md ${
                        h.selisih != null && h.selisih < 0 ? "bg-neutral-300" : "bg-black"}`}
                      style={{ height: `${Math.max(4, (h.net_kalori / tertinggi) * 100)}%` }}
                      title={`${h.tanggal}: ${n(h.net_kalori)} kkal`} />
                  </div>
                  <span className="text-[10px] text-neutral-400">
                    {HARI[new Date(h.tanggal).getDay()]}
                  </span>
                </div>
              ))}
            </div>

            <ul className="mt-4 divide-y divide-neutral-100">
              {riwayat.slice(-5).reverse().map((h) => (
                <li key={h.tanggal} className="flex items-baseline justify-between py-2">
                  <span className="text-sm text-neutral-500">
                    {new Date(h.tanggal).toLocaleDateString("id-ID",
                      { day: "numeric", month: "short" })}
                  </span>
                  <span className="text-sm font-semibold text-black">
                    {n(h.net_kalori)} kkal
                    {h.selisih != null && (
                      <span className="ml-2 font-normal text-neutral-400">
                        {h.selisih >= 0 ? `sisa ${n(h.selisih)}` : `lewat ${n(-h.selisih)}`}
                      </span>
                    )}
                  </span>
                </li>
              ))}
            </ul>
          </>
        )
      } />

      <button onClick={onTutupHari} disabled={sibuk}
        className="rounded-full border border-neutral-300 px-4 py-3 text-sm font-semibold
                   text-neutral-700 transition hover:border-black hover:text-black
                   disabled:cursor-not-allowed disabled:opacity-50">
        {sibuk ? "Menyimpan…" : "Tutup hari & lihat progres"}
      </button>
    </aside>
  );
}
