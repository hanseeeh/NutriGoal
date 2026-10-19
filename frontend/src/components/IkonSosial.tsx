/** Ikon penyedia login sosial — glif putih di atas lingkaran hitam.
 *  Disederhanakan agar konsisten dengan tema hitam-putih halaman. */

export function IkonGoogle() {
  return (
    <svg viewBox="0 0 24 24" className="h-5 w-5" fill="currentColor" aria-hidden>
      <path d="M21.6 12.23c0-.73-.06-1.26-.2-1.82H12v3.3h5.52c-.11.9-.71 2.26-2.05 3.17l-.2.12 2.98 2.3.2.02c1.9-1.75 2.99-4.32 2.99-7.09Z" />
      <path d="M12 21.6c2.7 0 4.97-.89 6.63-2.42l-3.16-2.45c-.85.59-1.98 1-3.47 1a6.02 6.02 0 0 1-5.7-4.15l-.12.01-3.1 2.4-.4.11A10 10 0 0 0 12 21.6Z" />
      <path d="M6.3 13.58a6.17 6.17 0 0 1 0-3.94l-.01-.13-3.14-2.44-.1.05a10.01 10.01 0 0 0 0 9.03l3.25-2.57Z" />
      <path d="M12 5.6c1.88 0 3.15.81 3.87 1.49l2.83-2.76C16.96 2.75 14.7 1.8 12 1.8a10 10 0 0 0-8.95 5.52L6.3 9.9A6.02 6.02 0 0 1 12 5.6Z" />
    </svg>
  );
}

export function IkonApple() {
  return (
    <svg viewBox="0 0 24 24" className="h-5 w-5" fill="currentColor" aria-hidden>
      <path d="M16.37 12.71c.02-2.17 1.77-3.21 1.85-3.26-1.01-1.48-2.58-1.68-3.14-1.7-1.34-.14-2.61.78-3.29.78-.68 0-1.72-.76-2.83-.74-1.46.02-2.8.85-3.55 2.15-1.51 2.63-.39 6.52 1.09 8.65.72 1.04 1.58 2.21 2.71 2.17 1.09-.04 1.5-.7 2.82-.7 1.31 0 1.69.7 2.84.68 1.17-.02 1.91-1.06 2.63-2.11.83-1.21 1.17-2.38 1.19-2.44-.03-.01-2.28-.88-2.3-3.48Z" />
      <path d="M14.2 6.33c.6-.73 1-1.74.89-2.75-.86.03-1.9.57-2.52 1.3-.55.64-1.04 1.67-.91 2.65.96.08 1.94-.49 2.54-1.2Z" />
    </svg>
  );
}

export function IkonFacebook() {
  return (
    <svg viewBox="0 0 24 24" className="h-5 w-5" fill="currentColor" aria-hidden>
      <path d="M13.5 21.9v-8.2h2.76l.41-3.2H13.5V8.45c0-.93.26-1.56 1.59-1.56h1.7V4.03c-.3-.04-1.3-.13-2.48-.13-2.45 0-4.13 1.5-4.13 4.25V10.5H7.4v3.2h2.78v8.2h3.32Z" />
    </svg>
  );
}

export const SOSIAL = [
  { nama: "Google", Ikon: IkonGoogle },
  { nama: "Apple", Ikon: IkonApple },
  { nama: "Facebook", Ikon: IkonFacebook },
] as const;
