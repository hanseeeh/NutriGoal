const S = { fill: "none", stroke: "currentColor", strokeLinecap: "round" as const,
            strokeLinejoin: "round" as const };

export type AngkaIlustrasi = {
  tinggi?: string;
  berat?: string;
  target?: string;
};

const BAWAAN = { tinggi: "175", berat: "70", target: "65" };

function angka(nilai: string | undefined, bawaan: string) {
  const bersih = (nilai ?? "").trim();
  return bersih === "" ? bawaan : bersih;
}

export function IlustrasiKenalan(_: AngkaIlustrasi = {}) {
  return (
    <svg viewBox="0 0 320 190" className="h-full w-full text-black" aria-hidden>
      <rect x="22" y="26" width="276" height="140" rx="20" {...S} strokeWidth="2" />
      <path d="M22 60 H298" {...S} strokeWidth="2" opacity="0.3" />

      <circle cx="78" cy="104" r="22" {...S} strokeWidth="2" />
      <circle cx="78" cy="98" r="8" {...S} strokeWidth="2" />
      <path d="M62 120a16 16 0 0 1 32 0" {...S} strokeWidth="2" />

      <rect x="118" y="86" width="150" height="12" rx="6" fill="currentColor" />
      <rect x="118" y="108" width="68" height="10" rx="5" {...S} strokeWidth="2" opacity="0.55" />
      <rect x="196" y="108" width="48" height="10" rx="5" {...S} strokeWidth="2" opacity="0.55" />

      <circle cx="44" cy="43" r="5" fill="currentColor" opacity="0.5" />
      <circle cx="60" cy="43" r="5" fill="currentColor" opacity="0.3" />
      <circle cx="76" cy="43" r="5" fill="currentColor" opacity="0.18" />
    </svg>
  );
}

export function IlustrasiUkuran({ tinggi, berat }: AngkaIlustrasi = {}) {
  return (
    <svg viewBox="0 0 320 190" className="h-full w-full text-black" aria-hidden>
      <path d="M58 18 V172" {...S} strokeWidth="2" />
      {[0, 1, 2, 3, 4, 5, 6, 7].map((i) => (
        <path key={i} d={`M58 ${26 + i * 20} H${i % 2 ? 72 : 82}`} {...S}
              strokeWidth="2" opacity={i % 2 ? 0.35 : 0.7} />
      ))}

      <circle cx="146" cy="44" r="15" {...S} strokeWidth="2" />
      <rect x="128" y="64" width="36" height="56" rx="18" {...S} strokeWidth="2" />
      <path d="M128 76 Q112 94 116 112" {...S} strokeWidth="2" />
      <path d="M164 76 Q180 94 176 112" {...S} strokeWidth="2" />
      <path d="M138 120 V158 M154 120 V158" {...S} strokeWidth="2" />
      <path d="M132 158 H144 M148 158 H160" {...S} strokeWidth="2" />

      <rect x="206" y="122" width="88" height="36" rx="12" {...S} strokeWidth="2" />
      <path d="M220 122 V110 M280 122 V110" {...S} strokeWidth="2" opacity="0.5" />
      <text x="250" y="146" fontSize="15" fill="currentColor" textAnchor="middle"
            fontWeight="700">{angka(berat, BAWAAN.berat)} kg</text>

      <rect x="196" y="40" width="108" height="34" rx="17" fill="currentColor" />
      <text x="250" y="62" fontSize="14" fill="#fff" textAnchor="middle"
            fontWeight="600">{angka(tinggi, BAWAAN.tinggi)} cm</text>
    </svg>
  );
}

export function IlustrasiTujuan({ target }: AngkaIlustrasi = {}) {
  return (
    <svg viewBox="0 0 320 190" className="h-full w-full text-black" aria-hidden>
      <path d="M26 158 H294" {...S} strokeWidth="2" opacity="0.35" />
      <path d="M26 158 V32" {...S} strokeWidth="2" opacity="0.35" />

      <path d="M46 56 L96 78 L146 72 L196 104 L246 124" {...S} strokeWidth="3" />
      {[[46, 56], [96, 78], [146, 72], [196, 104]].map(([x, y]) => (
        <circle key={x} cx={x} cy={y} r="5" fill="#fff" stroke="currentColor"
                strokeWidth="2.5" />
      ))}

      <g transform="translate(252,128)">
        <circle r="24" {...S} strokeWidth="2.5" />
        <circle r="14" {...S} strokeWidth="2.5" opacity="0.5" />
        <circle r="5" fill="currentColor" />
      </g>

      <rect x="176" y="24" width="124" height="34" rx="17" fill="currentColor" />
      <text x="238" y="46" fontSize="14" fill="#fff" textAnchor="middle"
            fontWeight="600">target {angka(target, BAWAAN.target)} kg</text>
      <path d="M238 58 V96" {...S} strokeWidth="2" strokeDasharray="4 6" opacity="0.5" />
    </svg>
  );
}

export const ILUSTRASI_ONBOARDING = [
  IlustrasiKenalan, IlustrasiUkuran, IlustrasiTujuan,
] as const;
