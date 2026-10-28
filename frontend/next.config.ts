import type { NextConfig } from "next";

// Diteruskan ke backend bila frontend memanggil /api dengan jalur relatif.
// Dipakai saat aplikasi diakses dari perangkat lain lewat tunnel: frontend
// dan API jadi satu asal, sehingga CORS tidak diperlukan dan backend tidak
// perlu ikut diekspos. Saat NEXT_PUBLIC_API_URL berisi alamat penuh
// (bawaan untuk pemakaian lokal), aturan ini tidak pernah terpakai.
const BACKEND = process.env.BACKEND_URL ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${BACKEND}/api/:path*` }];
  },
};

export default nextConfig;
