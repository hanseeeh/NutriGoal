'use client';

type Props = { teks: string; onTutup: () => void };

export default function DialogPeringatan({ teks, onTutup }: Props) {
  return (
    <div className="fixed inset-0 z-50 flex items-end justify-center bg-black/40
                    p-0 backdrop-blur-sm sm:items-center sm:p-6">
      <div role="alertdialog" aria-modal aria-labelledby="judul-peringatan"
        className="muncul muncul-tampil w-full max-w-lg rounded-t-3xl bg-white p-6
                   shadow-2xl sm:rounded-3xl">
        <div className="flex items-center gap-3">
          <span className="flex h-10 w-10 shrink-0 items-center justify-center
                           rounded-full bg-black text-white">
            <svg viewBox="0 0 24 24" aria-hidden className="h-5 w-5" fill="none"
                 stroke="currentColor" strokeWidth="2.2" strokeLinecap="round"
                 strokeLinejoin="round">
              <path d="M12 9v4.5M12 17.2v.3" />
              <path d="M10.3 3.9 2.6 17.1a2 2 0 0 0 1.7 3h15.4a2 2 0 0 0 1.7-3
                       L13.7 3.9a2 2 0 0 0-3.4 0Z" />
            </svg>
          </span>
          <h2 id="judul-peringatan"
            className="text-lg font-bold tracking-tight text-black">
            Peringatan
          </h2>
        </div>

        <p className="mt-4 text-sm leading-relaxed text-neutral-600">{teks}</p>

        <button type="button" onClick={onTutup} autoFocus
          className="mt-6 w-full rounded-full bg-black px-5 py-3.5 text-sm
                     font-semibold text-white shadow-sm shadow-black/20
                     transition hover:bg-neutral-800 active:scale-[0.99]">
          Saya mengerti
        </button>
      </div>
    </div>
  );
}
