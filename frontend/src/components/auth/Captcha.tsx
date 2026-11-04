'use client';

import { useEffect, useRef } from "react";

const SITE_KEY = process.env.NEXT_PUBLIC_TURNSTILE_SITE_KEY ?? "";
const SKRIP = "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit";

declare global {
  interface Window {
    turnstile?: {
      render: (el: HTMLElement, opsi: Record<string, unknown>) => string;
      reset: (id?: string) => void;
      remove: (id: string) => void;
    };
  }
}

export const captchaAktif = Boolean(SITE_KEY);

function muatSkrip(): Promise<void> {
  if (window.turnstile) return Promise.resolve();
  const ada = document.querySelector<HTMLScriptElement>(`script[src="${SKRIP}"]`);
  if (ada) return new Promise((r) => ada.addEventListener("load", () => r()));
  return new Promise((resolve, reject) => {
    const s = document.createElement("script");
    s.src = SKRIP;
    s.async = true;
    s.onload = () => resolve();
    s.onerror = () => reject(new Error("gagal memuat Turnstile"));
    document.head.appendChild(s);
  });
}

type Props = { onToken: (token: string) => void; reset: number };

export default function Captcha({ onToken, reset }: Props) {
  const wadah = useRef<HTMLDivElement>(null);
  const widget = useRef<string | null>(null);

  useEffect(() => {
    if (!captchaAktif || !wadah.current) return;
    let lepas = false;

    muatSkrip()
      .then(() => {
        if (lepas || !wadah.current || !window.turnstile) return;
        widget.current = window.turnstile.render(wadah.current, {
          sitekey: SITE_KEY,
          theme: "light",
          size: "flexible",
          callback: (token: string) => onToken(token),
          "expired-callback": () => onToken(""),
          "error-callback": () => onToken(""),
        });
      })
      .catch(() => onToken(""));

    return () => {
      lepas = true;
      if (widget.current && window.turnstile) {
        window.turnstile.remove(widget.current);
        widget.current = null;
      }
    };
  }, [onToken]);

  useEffect(() => {
    if (reset && widget.current && window.turnstile) {
      window.turnstile.reset(widget.current);
      onToken("");
    }
  }, [reset, onToken]);

  if (!captchaAktif) return null;
  return <div ref={wadah} className="flex justify-center" />;
}
