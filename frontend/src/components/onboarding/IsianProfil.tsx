'use client';

import { useEffect, useState } from "react";
import Pilihan from "@/components/ui/Pilihan";
import { api } from "@/lib/api";
import {
  AKTIVITAS, BULAN, CATATAN_AKTIVITAS, GENDER, TUJUAN, ambilBatasUsia, gabungTanggal,
  hariDalamBulan, inputKelas, labelKelas, opsiHari, opsiTahun, pecahTanggal,
  type BatasUsia, type Isian,
} from "@/lib/profil";

type Dasar = {
  form: Isian;
  ubah: (k: keyof Isian, v: string) => void;
  kelas?: string;
};

type Teks = Dasar & { placeholder?: string; autoFocus?: boolean };

function Bidang({ label, kelas, anak }: {
  label: string;
  kelas?: string;
  anak: React.ReactNode;
}) {
  return (
    <div className={kelas}>
      <label className={labelKelas}>{label}</label>
      {anak}
    </div>
  );
}

export function IsianNama({ form, ubah, kelas, autoFocus }: Teks) {
  return (
    <Bidang label="Nama panggilan" kelas={kelas} anak={
      <input className={inputKelas} value={form.nama} autoFocus={autoFocus}
        onChange={(e) => ubah("nama", e.target.value)} placeholder="Hans" />
    } />
  );
}

export function IsianGender({ form, ubah, kelas }: Dasar) {
  return (
    <Bidang label="Jenis kelamin" kelas={kelas} anak={
      <Pilihan label="Jenis kelamin" opsi={GENDER} nilai={form.gender}
        onPilih={(v) => ubah("gender", v)} />
    } />
  );
}

export function IsianTanggalLahir({ form, ubah, kelas }: Dasar) {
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
    <Bidang label="Tanggal lahir" kelas={kelas} anak={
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

export function IsianTinggi({ form, ubah, kelas, placeholder, autoFocus }: Teks) {
  return (
    <Bidang label="Tinggi (cm)" kelas={kelas} anak={
      <input className={inputKelas} type="number" required min={50} max={250}
        step="0.1" autoFocus={autoFocus} value={form.tinggi}
        onChange={(e) => ubah("tinggi", e.target.value)} placeholder={placeholder} />
    } />
  );
}

export function IsianBerat({ form, ubah, kelas, placeholder }: Teks) {
  return (
    <Bidang label="Berat (kg)" kelas={kelas} anak={
      <input className={inputKelas} type="number" required min={20} max={400}
        step="0.1" value={form.berat}
        onChange={(e) => ubah("berat", e.target.value)} placeholder={placeholder} />
    } />
  );
}

export function IsianAktivitas({ form, ubah, kelas }: Dasar) {
  return (
    <Bidang label="Aktivitas harian" kelas={kelas} anak={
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
    <Bidang label="Tujuan" kelas={kelas} anak={
      <Pilihan label="Tujuan" opsi={TUJUAN} nilai={form.goal}
        onPilih={(v) => ubah("goal", v)} />
    } />
  );
}

export function IsianTargetBerat({ form, ubah, kelas }: Dasar) {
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
    <Bidang label="Target Berat (Kg) — Opsional" kelas={kelas} anak={
      <input className={inputKelas} type="number" min={20} max={400} step="0.1"
        value={form.target_berat}
        onChange={(e) => ubah("target_berat", e.target.value)} placeholder="65" />
    } />
  );
}

export function IsianAlergi({ form, ubah, kelas }: Dasar) {
  return (
    <Bidang label="Alergi Makanan — Opsional" kelas={kelas} anak={
      <input className={inputKelas} value={form.alergi}
        onChange={(e) => ubah("alergi", e.target.value)}
        placeholder="udang, kacang" />
    } />
  );
}
