'use client';

import { useEffect, useRef, useState, type ReactNode } from "react";

type Props = { anak: ReactNode; jeda?: number; className?: string };

export default function Muncul({ anak, jeda = 0, className = "" }: Props) {
  const wadah = useRef<HTMLDivElement>(null);
  const [tampil, setTampil] = useState(false);

  useEffect(() => {
    const el = wadah.current;
    if (!el) return;

    if (!("IntersectionObserver" in window)) {
      const rangka = requestAnimationFrame(() => setTampil(true));
      return () => cancelAnimationFrame(rangka);
    }

    const pengamat = new IntersectionObserver(
      ([masuk]) => {
        if (!masuk.isIntersecting) return;
        setTampil(true);
        pengamat.disconnect();
      },
      { threshold: 0.12, rootMargin: "0px 0px -6% 0px" },
    );
    pengamat.observe(el);
    return () => pengamat.disconnect();
  }, []);

  return (
    <div ref={wadah} style={{ transitionDelay: `${jeda}ms` }}
      className={`muncul ${tampil ? "muncul-tampil" : ""} ${className}`}>
      {anak}
    </div>
  );
}
