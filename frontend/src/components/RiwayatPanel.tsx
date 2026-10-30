"use client";

import { useEffect, useState } from "react";
import { api, type HariRiwayat, type RincianHari } from "@/lib/api";
import { durasiSingkat } from "@/lib/format";

const HARI = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"];
const BULAN = [
  "Januari", "Februari", "Maret", "April", "Mei", "Juni",
  "Juli", "Agustus", "September", "Oktober", "November", "Desember",
];

const n = (v: number | null | undefined) =>
  v == null ? "—" : Math.round(v).toLocaleString("id-ID");

function kunci(t: Date) {
  const b = String(t.getMonth() + 1).padStart(2, "0");
  const h = String(t.getDate()).padStart(2, "0");
  return `${t.getFullYear()}-${b}-${h}`;
}

function geserSenin(hari: number) {
  return (hari + 6) % 7;
}

function susunBulan(tahun: number, bulan: number) {
  const awal = new Date(tahun, bulan, 1);
  const jumlah = new Date(tahun, bulan + 1, 0).getDate();
  const kosong = geserSenin(awal.getDay());
  const sel: (Date | null)[] = Array(kosong).fill(null);
  for (let i = 1; i <= jumlah; i++) sel.push(new Date(tahun, bulan, i));
  return sel;
}

type Props = { riwayat: HariRiwayat[] };

export default function RiwayatPanel({ riwayat }: Props) {
  const hariIni = new Date();
  const [tahun, setTahun] = useState(hariIni.getFullYear());
  const [bulan, setBulan] = useState(hariIni.getMonth());
  const [dipilih, setDipilih] = useState<string>(kunci(hariIni));
  const [rincian, setRincian] = useState<RincianHari | null>(null);
  const [galat, setGalat] = useState<{ tanggal: string; pesan: string } | null>(null);

  const peta = new Map(riwayat.map((h) => [h.tanggal, h]));
  const sel = susunBulan(tahun, bulan);
  const kunciHariIni = kunci(hariIni);

  const pesanGalat = galat?.tanggal === dipilih ? galat.pesan : null;
  const siap = rincian?.tanggal === dipilih;
  const memuat = !pesanGalat && !siap;

  useEffect(() => {
    let aktif = true;

    async function ambil() {
      try {
        return { isi: await api.rincianHari(dipilih), pesan: null as string | null };
      } catch (e) {
        return {
          isi: null,
          pesan: e instanceof Error ? e.message : "Gagal memuat hari itu.",
        };
      }
    }

    ambil().then((h) => {
      if (!aktif) return;
      if (h.isi) {
        setRincian(h.isi);
        setGalat(null);
        return;
      }
      setGalat({ tanggal: dipilih, pesan: h.pesan ?? "Gagal memuat hari itu." });
    });

    return () => { aktif = false; };
  }, [dipilih]);

  function geserBulan(arah: number) {
    const t = new Date(tahun, bulan + arah, 1);
    setTahun(t.getFullYear());
    setBulan(t.getMonth());
  }

  return (
    <div className="@container h-full overflow-y-auto rounded-3xl border
                    border-neutral-200 bg-white">
      <div className="flex min-h-full items-center justify-center px-6 py-10 sm:px-10">
      <div className="w-full max-w-4xl">
        <h1 className="text-3xl font-bold tracking-tight text-black">Riwayat</h1>
        <p className="mt-2 text-sm text-neutral-500">
          Pilih tanggal untuk melihat catatan makan dan olahraga hari itu.
        </p>

        <div className="mt-8 grid gap-6 @3xl:grid-cols-[minmax(0,340px)_minmax(0,1fr)]">
          <section className="rounded-3xl border border-neutral-200 p-5">
            <div className="flex items-center justify-between">
              <button onClick={() => geserBulan(-1)} aria-label="Bulan sebelumnya"
                className="flex h-9 w-9 items-center justify-center rounded-full
                           text-neutral-500 transition hover:bg-neutral-100
                           hover:text-black">
                <svg viewBox="0 0 24 24" className="h-4 w-4" aria-hidden fill="none"
                     stroke="currentColor" strokeWidth="2" strokeLinecap="round"
                     strokeLinejoin="round">
                  <path d="M15 5l-7 7 7 7" />
                </svg>
              </button>
              <p className="text-sm font-bold text-black">
                {BULAN[bulan]} {tahun}
              </p>
              <button onClick={() => geserBulan(1)} aria-label="Bulan berikutnya"
                className="flex h-9 w-9 items-center justify-center rounded-full
                           text-neutral-500 transition hover:bg-neutral-100
                           hover:text-black">
                <svg viewBox="0 0 24 24" className="h-4 w-4" aria-hidden fill="none"
                     stroke="currentColor" strokeWidth="2" strokeLinecap="round"
                     strokeLinejoin="round">
                  <path d="m9 5 7 7-7 7" />
                </svg>
              </button>
            </div>

            <div className="mt-4 grid grid-cols-7 gap-1 text-center">
              {HARI.map((h) => (
                <span key={h} className="py-1 text-[11px] font-semibold
                                         uppercase tracking-wide text-neutral-400">
                  {h}
                </span>
              ))}

              {sel.map((t, i) => {
                if (!t) return <span key={`kosong-${i}`} />;
                const k = kunci(t);
                const ada = peta.get(k);
                const aktif = k === dipilih;
                const kini = k === kunciHariIni;
                const depan = k > kunciHariIni;
                return (
                  <button key={k} onClick={() => setDipilih(k)} disabled={depan}
                    aria-current={aktif}
                    className={`relative flex h-10 items-center justify-center
                                rounded-xl text-sm transition ${
                      aktif ? "bg-black font-bold text-white"
                            : depan ? "cursor-not-allowed text-neutral-300"
                            : "text-neutral-700 hover:bg-neutral-100"}`}>
                    {t.getDate()}
                    {ada && !aktif && (
                      <span className="absolute bottom-1.5 h-1 w-1 rounded-full
                                       bg-black" />
                    )}
                    {kini && !aktif && (
                      <span className="absolute inset-0 rounded-xl border
                                       border-neutral-300" />
                    )}
                  </button>
                );
              })}
            </div>

            <div className="mt-5 flex items-center gap-4 border-t border-neutral-100
                            pt-4 text-xs text-neutral-500">
              <span className="flex items-center gap-1.5">
                <span className="h-1.5 w-1.5 rounded-full bg-black" />
                ada catatan
              </span>
              <span className="flex items-center gap-1.5">
                <span className="h-3 w-3 rounded border border-neutral-300" />
                hari ini
              </span>
            </div>
          </section>

          <section className="min-w-0">
            <h2 className="text-lg font-bold text-black">
              {new Date(`${dipilih}T00:00:00`).toLocaleDateString("id-ID", {
                weekday: "long", day: "numeric", month: "long", year: "numeric",
              })}
            </h2>

            {memuat ? (
              <div className="mt-4 space-y-2.5">
                {[88, 64, 72].map((w) => (
                  <span key={w} className="kerangka block h-4 rounded-full"
                    style={{ width: `${w}%` }} />
                ))}
              </div>
            ) : pesanGalat ? (
              <p className="mt-4 rounded-xl bg-neutral-100 px-4 py-3 text-sm text-black">
                {pesanGalat}
              </p>
            ) : rincian && (
              <>
                <div className="mt-4 grid grid-cols-2 gap-3 @2xl:grid-cols-4">
                  {[
                    ["Masuk", `${n(rincian.total_makan)} kkal`],
                    ["Keluar", `${n(rincian.total_olahraga)} kkal`],
                    ["Bersih", `${n(rincian.net_kalori)} kkal`],
                    ["Target", `${n(rincian.target_kalori)} kkal`],
                  ].map(([label, nilai]) => (
                    <div key={label}
                      className="rounded-2xl border border-neutral-200 px-4 py-3">
                      <p className="text-[11px] font-semibold uppercase
                                    tracking-[0.12em] text-neutral-400">{label}</p>
                      <p className="mt-1 text-sm font-bold text-black">{nilai}</p>
                    </div>
                  ))}
                </div>

                <div className="mt-6 space-y-5">
                  <div>
                    <p className="text-xs font-semibold uppercase tracking-[0.14em]
                                  text-neutral-400">Makanan</p>
                    {rincian.catatan_makan.length === 0 ? (
                      <p className="mt-2 text-sm text-neutral-400">Tidak ada catatan.</p>
                    ) : (
                      <ul className="mt-2 divide-y divide-neutral-100">
                        {rincian.catatan_makan.map((m, i) => (
                          <li key={i} className="flex justify-between gap-3 py-2.5 text-sm">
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
                    <p className="text-xs font-semibold uppercase tracking-[0.14em]
                                  text-neutral-400">Olahraga</p>
                    {rincian.catatan_olahraga.length === 0 ? (
                      <p className="mt-2 text-sm text-neutral-400">Tidak ada catatan.</p>
                    ) : (
                      <ul className="mt-2 divide-y divide-neutral-100">
                        {rincian.catatan_olahraga.map((o, i) => (
                          <li key={i} className="flex justify-between gap-3 py-2.5 text-sm">
                            <span className="truncate text-neutral-700">
                              {o.nama} · {durasiSingkat(o.durasi_jam)}
                            </span>
                            <span className="shrink-0 font-semibold text-neutral-500">
                              {n(Number(o.kalori))} kkal
                            </span>
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                </div>

                {!rincian.ditutup && dipilih !== kunciHariIni && (
                  <p className="mt-6 text-xs text-neutral-400">
                    Hari ini belum punya ringkasan tersimpan.
                  </p>
                )}
              </>
            )}
          </section>
        </div>
      </div>
      </div>
    </div>
  );
}
