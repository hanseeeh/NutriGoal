const MENIT_PER_JAM = 60;

export function durasiSingkat(jam: number | string): string {
  const total = Math.round(Number(jam) * MENIT_PER_JAM);
  if (!Number.isFinite(total) || total <= 0) return "0 mnt";
  if (total < MENIT_PER_JAM) return `${total} mnt`;
  const j = Math.floor(total / MENIT_PER_JAM);
  const m = total % MENIT_PER_JAM;
  return m === 0 ? `${j} jam` : `${j} jam ${m} mnt`;
}

export function angkaRingkas(v: number | null | undefined): string {
  return v == null ? "—" : Math.round(v).toLocaleString("id-ID");
}
