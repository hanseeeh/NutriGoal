type Props = { ukuran?: "kecil" | "sedang"; tulisan?: boolean };

const UKURAN = {
  kecil: { gambar: "h-7 w-7", teks: "text-sm" },
  sedang: { gambar: "h-9 w-9", teks: "text-base" },
};

export default function Logo({ ukuran = "sedang", tulisan = true }: Props) {
  const k = UKURAN[ukuran];
  return (
    <span className="flex items-center gap-2.5">
      <img src="/logo/nutrigoal.png" alt="NutriGoal"
        className={`${k.gambar} shrink-0 object-contain`} />
      {tulisan && (
        <span className={`${k.teks} font-bold tracking-tight text-black`}>
          NutriGoal
        </span>
      )}
    </span>
  );
}
