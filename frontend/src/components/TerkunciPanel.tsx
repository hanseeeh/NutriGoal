"use client";

type Props = {
  pesan: string;
  bmi?: number | null;
  onKeluar: () => void;
};

const KONTAK = process.env.NEXT_PUBLIC_KONTAK_PENELITI ?? "";

export default function TerkunciPanel({ pesan, bmi, onKeluar }: Props) {
  return (
    <main className="flex min-h-dvh items-center justify-center bg-neutral-50 px-5 py-12">
      <section className="w-full max-w-lg rounded-[2rem] border border-neutral-200
                          bg-white p-8 shadow-sm sm:p-10">
        <p className="text-[10px] font-semibold uppercase tracking-[0.2em] text-neutral-400">
          NutriGoal
        </p>
        <h1 className="mt-3 text-2xl font-bold tracking-tight text-black sm:text-3xl">
          Perhitungan dihentikan
        </h1>

        <p className="mt-5 whitespace-pre-wrap text-base leading-relaxed text-neutral-700">
          {pesan}
        </p>

        {bmi ? (
          <p className="mt-4 text-sm text-neutral-500">
            BMI kamu sekarang <span className="font-semibold text-black">{bmi}</span>.
          </p>
        ) : null}

        <div className="mt-6 rounded-2xl bg-neutral-100 p-4 text-sm leading-relaxed
                        text-neutral-600">
          Aplikasi ini hanya menghitung kebutuhan gizi untuk dewasa dengan berat
          dalam rentang sehat, jadi fitur pencatatannya tidak diaktifkan untukmu.
          Ini bukan diagnosis.
          {KONTAK ? (
            <>
              {" "}Kalau kamu ingin datamu dihapus, hubungi{" "}
              <span className="font-semibold text-black">{KONTAK}</span>.
            </>
          ) : null}
        </div>

        <button type="button" onClick={onKeluar}
          className="mt-7 w-full rounded-full bg-black px-6 py-3.5 text-sm font-semibold
                     text-white transition hover:bg-neutral-800
                     focus:outline-none focus:ring-4 focus:ring-black/10">
          Keluar
        </button>
      </section>
    </main>
  );
}
