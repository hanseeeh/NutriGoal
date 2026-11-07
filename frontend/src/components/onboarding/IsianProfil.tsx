'use client';

import { useEffect, useState } from "react";
import Pilihan from "@/components/ui/Pilihan";
import { api } from "@/lib/api";
import {
  AKTIVITAS, BATAS, BULAN, CATATAN_AKTIVITAS, GENDER, TUJUAN, ambilBatasUsia,
  gabungTanggal, hariDalamBulan, inputKelas, labelKelas, opsiHari, opsiTahun,
  pecahTanggal, type BatasUsia, type Galat, type Isian,
} from "@/lib/profil";

type Dasar = {
  form: Isian;
  ubah: (k: keyof Isian, v: string) => void;
  kelas?: string;
  galat?: Galat;
};

type Teks = Dasar & { placeholder?: string; autoFocus?: boolean };

function Bidang({ label, kelas, anak, wajib, galat }: {
  label: string;
  kelas?: string;
  anak: React.ReactNode;
  wajib?: boolean;
  galat?: string;
}) {
  return (
    <div className={kelas}>
      <label className={labelKelas}>
        {label}
        {wajib && <span className="ml-1 text-black" aria-hidden>*</span>}
        {wajib && <span className="sr-only"> (wajib diisi)</span>}
      </label>
      {anak}
      {galat && <PesanGalat teks={galat} />}
    </div>
  );
}

function PesanGalat({ teks }: { teks: string }) {
  return (
    <p role="alert"
       className="mt-2 flex items-start gap-2 text-sm font-medium text-black">
      <svg viewBox="0 0 24 24" aria-hidden
           className="mt-0.5 h-4 w-4 shrink-0" fill="none" stroke="currentColor"
           strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
        <circle cx="12" cy="12" r="9" />
        <path d="M12 7.5v5M12 16.2v.3" />
      </svg>
      {teks}
    </p>
  );
}

function kelasIsian(galat?: string) {
  return galat
    ? `${inputKelas} border-black bg-white ring-4 ring-black/10`
    : inputKelas;
}

export function IsianNama({ form, ubah, kelas, autoFocus, galat }: Teks) {
  return (
    <Bidang label="Nama panggilan" kelas={kelas} wajib galat={galat?.nama} anak={
      <input className={kelasIsian(galat?.nama)} value={form.nama}
        autoFocus={autoFocus} maxLength={40} aria-invalid={!!galat?.nama}
        onChange={(e) => ubah("nama", e.target.value)} placeholder="Hans" />
    } />
  );
}

export function IsianGender({ form, ubah, kelas }: Dasar) {
  return (
    <Bidang label="Jenis kelamin" kelas={kelas} wajib anak={
      <Pilihan label="Jenis kelamin" opsi={GENDER} nilai={form.gender}
        onPilih={(v) => ubah("gender", v)} />
    } />
  );
}

export function IsianTanggalLahir({ form, ubah, kelas, galat }: Dasar) {
  const batas = useBatasUsia();
  const [bagian, setBagian] = useState(() => pecahTanggal(form.tanggal_lahir));
  const [terakhir, setTerakhir] = useState(form.tanggal_lahir);

  if (form.tanggal_lahir !== terakhir) {
    setTerakhir(form.tanggal_lahir);
    if (form.tanggal_lahir) setBagian(pecahTanggal(form.tanggal_lahir));
  }

  const { tahun, bulan, hari } = bagian;

  function pilihBagian(t: string, b: string, h: string) {
    const maks = hariDalamBulan(t, b);
    const hh = h && Number(h) > maks ? String(maks).padStart(2, "0") : h;
    setBagian({ tahun: t, bulan: b, hari: hh });
    ubah("tanggal_lahir", gabungTanggal(t, b, hh));
  }

  return (
    <Bidang label="Tanggal lahir" kelas={kelas} wajib
      galat={galat?.tanggal_lahir} anak={
      <div className="grid grid-cols-[1fr_1.4fr_1fr] gap-2.5">
        <Pilihan label="Tanggal" opsi={opsiHari(tahun, bulan)} nilai={hari}
          kosong="Tgl" onPilih={(v) => pilihBagian(tahun, bulan, v)} />
        <Pilihan label="Bulan" opsi={BULAN} nilai={bulan}
          kosong="Bulan" onPilih={(v) => pilihBagian(tahun, v, hari)} />
        <Pilihan label="Tahun" opsi={opsiTahun(batas)} nilai={tahun}
          kosong="Tahun" onPilih={(v) => pilihBagian(v, bulan, hari)} />
      </div>
    } />
  );
}

export function useBatasUsia(): BatasUsia | null {
  const [batas, setBatas] = useState<BatasUsia | null>(null);
  useEffect(() => {
    let aktif = true;
    ambilBatasUsia(api.batasUsia)
      .then((b) => { if (aktif) setBatas(b); })
      .catch(() => {});
    return () => { aktif = false; };
  }, []);
  return batas;
}

export function IsianTinggi({ form, ubah, kelas, placeholder, autoFocus, galat }: Teks) {
  return (
    <Bidang label="Tinggi (cm)" kelas={kelas} wajib galat={galat?.tinggi} anak={
      <input className={kelasIsian(galat?.tinggi)} type="number"
        min={BATAS.tinggi.min} max={BATAS.tinggi.maks} step="0.1"
        autoFocus={autoFocus} value={form.tinggi} aria-invalid={!!galat?.tinggi}
        onChange={(e) => ubah("tinggi", e.target.value)} placeholder={placeholder} />
    } />
  );
}

export function IsianBerat({ form, ubah, kelas, placeholder, galat }: Teks) {
  return (
    <Bidang label="Berat (kg)" kelas={kelas} wajib galat={galat?.berat} anak={
      <input className={kelasIsian(galat?.berat)} type="number"
        min={BATAS.berat.min} max={BATAS.berat.maks} step="0.1"
        value={form.berat} aria-invalid={!!galat?.berat}
        onChange={(e) => ubah("berat", e.target.value)} placeholder={placeholder} />
    } />
  );
}

export function IsianAktivitas({ form, ubah, kelas }: Dasar) {
  return (
    <Bidang label="Aktivitas harian" kelas={kelas} wajib anak={
      <>
        <Pilihan label="Aktivitas harian" opsi={AKTIVITAS} nilai={form.aktivitas}
          onPilih={(v) => ubah("aktivitas", v)} />
        <p className="mt-2 text-sm leading-relaxed text-neutral-500">
          {CATATAN_AKTIVITAS[form.aktivitas]}
          {" "}Pilihan ini memengaruhi target kalori harianmu, jadi pilih yang
          paling mirip minggu biasamu.
        </p>
      </>
    } />
  );
}

export function IsianTujuan({ form, ubah, kelas }: Dasar) {
  return (
    <Bidang label="Tujuan" kelas={kelas} wajib anak={
      <Pilihan label="Tujuan" opsi={TUJUAN} nilai={form.goal}
        onPilih={(v) => ubah("goal", v)} />
    } />
  );
}

export function IsianTargetBerat({ form, ubah, kelas, galat }: Dasar) {
  if (form.goal === "stay") {
    return (
      <Bidang label="Target Berat (Kg)" kelas={kelas} anak={
        <p className="rounded-xl bg-neutral-100 px-4 py-3 text-sm text-neutral-600">
          Targetmu beratmu sekarang{form.berat ? `, ${form.berat} kg` : ""}.
        </p>
      } />
    );
  }
  return (
    <Bidang label="Target Berat (Kg) — Opsional" kelas={kelas}
      galat={galat?.target_berat} anak={
      <input className={kelasIsian(galat?.target_berat)} type="number"
        min={BATAS.target_berat.min} max={BATAS.target_berat.maks} step="0.1"
        value={form.target_berat} aria-invalid={!!galat?.target_berat}
        onChange={(e) => ubah("target_berat", e.target.value)} placeholder="65" />
    } />
  );
}

export function IsianAlergi({ form, ubah, kelas }: Dasar) {
  return (
    <Bidang label="Alergi Makanan — Opsional" kelas={kelas} anak={
      <>
        <input className={inputKelas} value={form.alergi}
          onChange={(e) => ubah("alergi", e.target.value)}
          placeholder="udang, kacang, susu" />
        <p className="mt-2 text-sm leading-relaxed text-neutral-500">
          Tulis nama bahannya saja, dipisah koma, dan sebutkan satu per satu.
          Contoh: <span className="text-neutral-700">udang, cumi</span>, bukan
          &ldquo;seafood&rdquo;.
        </p>
      </>
    } />
  );
}
