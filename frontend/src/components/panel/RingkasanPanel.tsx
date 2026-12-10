'use client';

import PetunjukInfo from "@/components/ui/PetunjukInfo";
import type {CatatanMakan, CatatanOlahraga, Ringkasan} from "@/lib/api";
import { angkaRingkas, durasiSingkat } from "@/lib/format";

const INFO = {
  bmr: "Basal Metabolic Rate, yaitu kalori yang tubuhmu bakar saat istirahat "
    + "penuh untuk bernapas, memompa darah, dan menjaga suhu tubuh. Dihitung "
    + "dari jenis kelamin, umur, tinggi, dan berat badanmu memakai rumus "
    + "Mifflin-St Jeor.",
  tdee: "Total Daily Energy Expenditure, yaitu perkiraan total kalori yang "
    + "kamu bakar dalam sehari. Diperoleh dari BMR dikalikan faktor aktivitas "
    + "harianmu. Ini kebutuhan energi untuk membuat berat badanmu tetap.",
  target: "Jumlah kalori yang disarankan untuk kamu makan setiap hari, yaitu "
    + "TDEE yang disesuaikan dengan tujuanmu: dikurangi untuk cutting, "
    + "dibiarkan untuk stay, dan ditambah untuk bulking.",
  protein: "Dihitung dari berat badanmu dalam gram per kilogram, disesuaikan "
    + "dengan tujuan. Porsinya paling besar saat cutting, untuk menahan "
    + "hilangnya massa otot selama kalori dikurangi.",
  lemak: "Disetel sekitar seperempat dari target kalori harianmu. Lemak tetap "
    + "diperlukan untuk produksi hormon dan penyerapan vitamin A, D, E, dan K.",
  karbo: "Sisa kalori setelah jatah protein dan lemak dihitung. Karbohidrat "
    + "adalah sumber energi utama untuk aktivitas sehari-hari.",
};

type Props = {
  ringkasan: Ringkasan | null;
  makan: CatatanMakan[];
  olahraga: CatatanOlahraga[];
  tanggal?: string | null;
  memuat?: boolean;
  onHapusMakan?: (id: string) => void;
  onHapusOlahraga?: (id: string) => void;
};

const Bar = ({ lebar, gelap = false }: { lebar: string; gelap?: boolean }) => (
  <span className={`kerangka block h-3 rounded-full ${gelap ? "kerangka-gelap" : ""}`}
    style={{ width: lebar }} />
);

function KerangkaRingkasan() {
  return (
    <aside className="flex h-full flex-col gap-4 overflow-y-auto pb-1" aria-hidden>
      <section className="space-y-4 rounded-3xl bg-black p-6">
        <Bar lebar="35%" gelap />
        <div className="flex items-center gap-5">
          <span className="kerangka kerangka-gelap h-32 w-32 shrink-0 rounded-full" />
          <span className="flex-1 space-y-2.5">
            <Bar lebar="60%" gelap />
            <Bar lebar="80%" gelap />
            <Bar lebar="50%" gelap />
          </span>
        </div>
        <div className="grid grid-cols-2 gap-3 border-t border-white/15 pt-4">
          {[0, 1].map((i) => (
            <span key={i} className="space-y-2">
              <Bar lebar="70%" gelap />
              <Bar lebar="50%" gelap />
            </span>
          ))}
        </div>
      </section>

      {[2, 6, 2].map((baris, i) => (
        <section key={i}
          className="space-y-3 rounded-3xl border border-neutral-200 bg-white p-5">
          <Bar lebar="40%" />
          {Array.from({ length: baris }, (_, j) => (
            <div key={j} className="flex items-center justify-between gap-6">
              <Bar lebar="45%" />
              <Bar lebar="25%" />
            </div>
          ))}
        </section>
      ))}
    </aside>
  );
}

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

function Baris({ label, nilai, info }: {
  label: string;
  nilai: string;
  info?: string;
}) {
  return (
    <div className="flex items-baseline justify-between gap-3 py-2">
      <span className="flex items-center gap-1.5 text-sm text-neutral-500">
        {info && <PetunjukInfo judul={label} teks={info} />}
        {label}
      </span>
      <span className="shrink-0 text-sm font-semibold text-black">{nilai}</span>
    </div>
  );
}

function BarisCatatan({ label, nilai, samar = false, onHapus }: {
  label: string;
  nilai: string;
  samar?: boolean;
  onHapus?: () => void;
}) {
  return (
    <div className="flex items-center justify-between gap-2 py-2">
      <span className="truncate text-sm text-neutral-500">{label}</span>
      <span className="flex shrink-0 items-center gap-2">
        <span className={`text-sm font-semibold ${samar ? "text-neutral-500" : "text-black"}`}>
          {nilai}
        </span>
        {onHapus ? (
          <button type="button" onClick={onHapus}
            aria-label={`Hapus ${label}`} title={`Hapus ${label}`}
            className="flex h-6 w-6 items-center justify-center rounded-full
                       border border-neutral-200 text-base leading-none
                       text-neutral-400 transition hover:border-neutral-300
                       hover:bg-neutral-100 hover:text-black
                       focus:outline-none focus:ring-2 focus:ring-black/10">
            &times;
          </button>
        ) : null}
      </span>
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
  ringkasan, makan, olahraga, tanggal = null, memuat = false, onHapusMakan,
  onHapusOlahraga,
}: Props) {
  const target = ringkasan?.target_kalori ?? 0;
  const masuk = ringkasan?.total_makan ?? 0;
  const sisa = ringkasan?.sisa_kalori ?? 0;
  const persen = target > 0 ? Math.min(100, Math.max(0, (masuk / target) * 100)) : 0;
  const lewat = sisa < 0;
  const terbakar = ringkasan?.total_olahraga ?? 0;
  const label = tanggal
    ? new Date(`${tanggal}T00:00:00`).toLocaleDateString("id-ID",
        { day: "numeric", month: "long", year: "numeric" })
    : "Hari ini";

  if (memuat) return <KerangkaRingkasan />;

  return (
    <aside className="flex h-full flex-col gap-4 overflow-y-auto pb-1">
      <section className="rounded-3xl bg-black p-6 text-white">
        <h2 className="text-xs font-semibold uppercase tracking-[0.14em] text-white/50">
          Makanan &middot; {label}
        </h2>
        <div className="mt-4 flex items-center gap-5">
          <div className="relative shrink-0">
            <Cincin persen={persen} lewat={lewat} />
            <div className="absolute inset-0 flex flex-col items-center justify-center">
              <span className="text-2xl font-bold">{angkaRingkas(masuk)}</span>
              <span className="text-[11px] text-white/60">kkal</span>
            </div>
          </div>
          <div className="min-w-0">
            <p className="text-sm text-white/60">dari target</p>
            <p className="text-lg font-semibold">{angkaRingkas(target)} kkal</p>
            <p className="mt-3 text-sm font-semibold">
              {lewat ? `Lewat ${angkaRingkas(Math.abs(sisa))} kkal` : `Sisa ${angkaRingkas(sisa)} kkal`}
            </p>
          </div>
        </div>

        <div className="mt-5 grid grid-cols-2 gap-3 border-t border-white/15 pt-4">
          <div>
            <p className="text-[11px] text-white/50">Kalori masuk</p>
            <p className="text-sm font-semibold">{angkaRingkas(masuk)}</p>
          </div>
          <div>
            <p className="text-[11px] text-white/50">Kalori keluar</p>
            <p className="text-sm font-semibold">{angkaRingkas(terbakar)}</p>
          </div>
        </div>
      </section>

      <Kartu judul={`Olahraga · ${label}`} anak={
        <div className="mt-3">
          <p className="flex items-baseline gap-2">
            <span className="text-2xl font-bold text-black">{angkaRingkas(terbakar)}</span>
            <span className="text-sm text-neutral-500">kkal terbakar</span>
          </p>
        </div>
      } />

      <Kartu judul="Target gizi" anak={
        <div className="mt-2 divide-y divide-neutral-100">
          <Baris label="BMR" info={INFO.bmr}
            nilai={`${angkaRingkas(ringkasan?.bmr)} kkal`} />
          <Baris label="TDEE" info={INFO.tdee}
            nilai={`${angkaRingkas(ringkasan?.tdee)} kkal`} />
          <Baris label={`Target (${ringkasan?.goal ?? "—"})`} info={INFO.target}
            nilai={`${angkaRingkas(target)} kkal`} />
          <Baris label="Protein" info={INFO.protein}
            nilai={`${angkaRingkas(ringkasan?.protein_g)} g`} />
          <Baris label="Lemak" info={INFO.lemak}
            nilai={`${angkaRingkas(ringkasan?.lemak_g)} g`} />
          <Baris label="Karbohidrat" info={INFO.karbo}
            nilai={`${angkaRingkas(ringkasan?.karbo_g)} g`} />
        </div>
      } />

      <Kartu judul={`Catatan ${label.toLowerCase()}`} anak={
        <div className="mt-2 space-y-5">
          <div>
            <p className="text-[10px] font-semibold uppercase tracking-[0.12em]
                          text-neutral-400">
              Makanan
            </p>
            {makan.length === 0 ? (
              <p className="mt-2 text-sm text-neutral-400">Belum ada.</p>
            ) : (
              <div className="mt-1 divide-y divide-neutral-100">
                {makan.map((m, i) => (
                  <BarisCatatan key={m.id ?? i} label={m.nama}
                    nilai={`${angkaRingkas(Number(m.kalori))} kkal`}
                    onHapus={onHapusMakan && m.id
                      ? () => onHapusMakan(m.id as string) : undefined} />
                ))}
              </div>
            )}
          </div>

          <div>
            <p className="text-[10px] font-semibold uppercase tracking-[0.12em]
                          text-neutral-400">
              Olahraga
            </p>
            {olahraga.length === 0 ? (
              <p className="mt-2 text-sm text-neutral-400">Belum ada.</p>
            ) : (
              <div className="mt-1 divide-y divide-neutral-100">
                {olahraga.map((o, i) => (
                  <BarisCatatan key={o.id ?? i} samar
                    label={`${o.nama} · ${durasiSingkat(o.durasi_jam)}`}
                    nilai={`${angkaRingkas(Number(o.kalori))} kkal`}
                    onHapus={onHapusOlahraga && o.id
                      ? () => onHapusOlahraga(o.id as string) : undefined} />
                ))}
              </div>
            )}
          </div>
        </div>
      } />

    </aside>
  );
}
