/** Empat ilustrasi hitam-putih, satu per kemampuan di halaman masuk.
 *  Sengaja SVG inline (bukan berkas gambar) supaya ringan, tajam di layar
 *  mana pun, dan warnanya ikut tema. */

const S = { fill: "none", stroke: "currentColor", strokeLinecap: "round" as const,
            strokeLinejoin: "round" as const };

/** 1 — Bahasa sehari-hari jadi data terstruktur. */
export function IlustrasiBahasa() {
  return (
    <svg viewBox="0 0 320 190" className="h-full w-full text-black" aria-hidden>
      {/* gelembung pesan pengguna */}
      <rect x="14" y="20" width="176" height="56" rx="20" {...S} strokeWidth="2" />
      <path d="M44 76 L36 92 L62 76" {...S} strokeWidth="2" />
      <text x="34" y="44" fontSize="13" fill="currentColor" fontStyle="italic">“gua abis makan</text>
      <text x="34" y="63" fontSize="13" fill="currentColor" fontStyle="italic">nasgor 1 porsi”</text>

      {/* panah proses */}
      <path d="M206 48 H254" {...S} strokeWidth="2" />
      <path d="M246 40 L254 48 L246 56" {...S} strokeWidth="2" />

      {/* hasil terstruktur */}
      <rect x="150" y="104" width="156" height="70" rx="12" {...S} strokeWidth="2" />
      <circle cx="168" cy="126" r="4" fill="currentColor" />
      <text x="180" y="130" fontSize="12" fill="currentColor">nasi goreng</text>
      <circle cx="168" cy="152" r="4" fill="currentColor" />
      <text x="180" y="156" fontSize="12" fill="currentColor">1 porsi · 465 kkal</text>

      {/* garis penghubung */}
      <path d="M102 92 Q102 139 150 139" {...S} strokeWidth="2" strokeDasharray="4 5" />
    </svg>
  );
}

/** 2 — Olahraga dikonversi ke kalori lewat MET. */
export function IlustrasiOlahraga() {
  return (
    <svg viewBox="0 0 320 190" className="h-full w-full text-black" aria-hidden>
      {/* pelari */}
      <circle cx="56" cy="42" r="13" {...S} strokeWidth="2" />
      <path d="M56 55 L50 92" {...S} strokeWidth="2" />
      <path d="M50 92 L34 120 M50 92 L72 116" {...S} strokeWidth="2" />
      <path d="M54 66 L26 58 M54 70 L84 80" {...S} strokeWidth="2" />
      {/* garis gerak */}
      <path d="M12 36 H34 M6 52 H26 M14 68 H30" {...S} strokeWidth="2" opacity="0.45" />

      {/* rumus MET */}
      <rect x="104" y="30" width="200" height="46" rx="12" {...S} strokeWidth="2" />
      <text x="120" y="59" fontSize="13" fill="currentColor" fontFamily="monospace">
        MET x berat x jam
      </text>

      {/* panah turun */}
      <path d="M204 84 V112" {...S} strokeWidth="2" />
      <path d="M196 104 L204 112 L212 104" {...S} strokeWidth="2" />

      {/* hasil */}
      <rect x="120" y="120" width="168" height="48" rx="24" fill="currentColor" />
      <text x="204" y="150" fontSize="16" fill="#fff" textAnchor="middle" fontWeight="600">
        −203 kkal
      </text>
      <text x="56" y="152" fontSize="12" fill="currentColor" textAnchor="middle">jogging</text>
      <text x="56" y="168" fontSize="12" fill="currentColor" textAnchor="middle">30 menit</text>
    </svg>
  );
}

/** 3 — Cincin progres sisa jatah kalori + batang harian. */
export function IlustrasiProgres() {
  const r = 46, k = 2 * Math.PI * r, isi = 0.68;
  return (
    <svg viewBox="0 0 320 190" className="h-full w-full text-black" aria-hidden>
      <g transform="translate(74,95)">
        <circle r={r} {...S} strokeWidth="12" opacity="0.18" />
        <circle r={r} {...S} strokeWidth="12" transform="rotate(-90)"
                strokeDasharray={`${k * isi} ${k}`} />
        <text y="-2" fontSize="20" fill="currentColor" textAnchor="middle" fontWeight="700">
          1.049
        </text>
        <text y="18" fontSize="11" fill="currentColor" textAnchor="middle">kkal tersisa</text>
      </g>

      {/* batang harian */}
      {[34, 52, 40, 64, 46, 58, 70].map((t, i) => (
        <rect key={i} x={166 + i * 21} y={150 - t} width="12" height={t} rx="4"
              fill={i === 6 ? "currentColor" : "none"} stroke="currentColor"
              strokeWidth="2" opacity={i === 6 ? 1 : 0.5} />
      ))}
      <path d="M160 158 H306" {...S} strokeWidth="2" opacity="0.35" />
      <text x="233" y="176" fontSize="11" fill="currentColor" textAnchor="middle">
        7 hari terakhir
      </text>
    </svg>
  );
}

/** 4 — Piring gizi seimbang. */
export function IlustrasiMenu() {
  return (
    <svg viewBox="0 0 320 190" className="h-full w-full text-black" aria-hidden>
      <g transform="translate(96,95)">
        <circle r="68" {...S} strokeWidth="2" />
        <circle r="54" {...S} strokeWidth="2" opacity="0.35" />
        {/* pembagi piring */}
        <path d="M0 -54 V54 M-54 0 H0" {...S} strokeWidth="2" opacity="0.35" />
        {/* kuadran terisi */}
        <path d="M0 0 L0 -54 A54 54 0 0 1 54 0 Z" fill="currentColor" opacity="0.12" />
        <path d="M0 0 L54 0 A54 54 0 0 1 0 54 Z" fill="currentColor" opacity="0.28" />
        <text x="26" y="-24" fontSize="10" fill="currentColor" textAnchor="middle">pokok</text>
        <text x="26" y="34" fontSize="10" fill="currentColor" textAnchor="middle">protein</text>
        <text x="-28" y="-24" fontSize="10" fill="currentColor" textAnchor="middle">sayur</text>
        <text x="-28" y="34" fontSize="10" fill="currentColor" textAnchor="middle">buah</text>
      </g>

      {/* jadwal makan */}
      {["Sarapan", "Selingan", "Makan siang", "Selingan", "Makan malam"].map((t, i) => (
        <g key={i} transform={`translate(186,${24 + i * 30})`}>    {/* "Selingan" muncul 2x -> pakai indeks */}
          <circle cx="6" cy="-4" r="5" fill={i % 2 ? "none" : "currentColor"}
                  stroke="currentColor" strokeWidth="2" />
          <text x="20" y="0" fontSize="12" fill="currentColor">{t}</text>
        </g>
      ))}
    </svg>
  );
}

export const ILUSTRASI = [
  IlustrasiBahasa, IlustrasiOlahraga, IlustrasiProgres, IlustrasiMenu,
] as const;
