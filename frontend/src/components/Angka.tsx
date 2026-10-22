"use client";

import { useEffect, useRef, useState } from "react";

const DURASI = 1400;

type Props = { nilai: number; awalan?: string; akhiran?: string };

export default function Angka({ nilai, awalan = "", akhiran = "" }: Props) {
  const wadah = useRef<HTMLSpanElement>(null);
  const [kini, setKini] = useState(0);

  useEffect(() => {
    const el = wadah.current;
    if (!el) return;
    let rangka = 0;

    const pengamat = new IntersectionObserver(
      ([masuk]) => {
        if (!masuk.isIntersecting) return;
        pengamat.disconnect();
        const mulai = performance.now();
        const jalan = (saat: number) => {
          const maju = Math.min(1, (saat - mulai) / DURASI);
          setKini(Math.round(nilai * (1 - Math.pow(1 - maju, 3))));
          if (maju < 1) rangka = requestAnimationFrame(jalan);
        };
        rangka = requestAnimationFrame(jalan);
      },
      { threshold: 0.4 },
    );

    pengamat.observe(el);
    return () => {
      pengamat.disconnect();
      cancelAnimationFrame(rangka);
    };
  }, [nilai]);

  return (
    <span ref={wadah}>
      {awalan}{kini.toLocaleString("id-ID")}{akhiran}
    </span>
  );
}
