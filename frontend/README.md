<div align="center">

# Nutrify Frontend

*Web app untuk memantau kondisi tanaman pakcoy dan larutan nutrisi hidroponik NFT secara real-time.*

<br />

![React](https://img.shields.io/badge/React-19-61DAFB?style=flat-square&logo=react&logoColor=black)
![TypeScript](https://img.shields.io/badge/TypeScript-6-3178C6?style=flat-square&logo=typescript&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-646CFF?style=flat-square&logo=vite&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-4-06B6D4?style=flat-square&logo=tailwindcss&logoColor=white)
![shadcn/ui](https://img.shields.io/badge/shadcn%2Fui-171717?style=flat-square&logo=shadcnui&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-171717?style=flat-square)

[README Utama](../README.md) · [API](../docs/API.md) · [Design](../docs/Design.md)

</div>

<br />

Frontend Nutrify adalah antarmuka web untuk membaca data dari API Nutrify: kondisi sensor,
hasil klasifikasi daun, riwayat pengamatan, saran perawatan, dan pengelolaan perangkat.
Semua teks antarmuka berbahasa Indonesia.

---

## Halaman

| Halaman   | Fungsi                                                                 |
| --------- | ---------------------------------------------------------------------- |
| Dashboard | Ringkasan kondisi terkini, grafik kondisi harian, Alerts, dan saran    |
| Live      | Tampilan webcam langsung beserta hasil klasifikasi tiap lubang tanam   |
| Plants    | Status 6 lubang tanam                                                  |
| Sensors   | Pembacaan pH, EC, TDS, dan suhu air                                    |
| History   | Daftar pengamatan, gambar, dan ekspor                                  |
| Dataset   | Pelabelan pengamatan dan ekspor dataset                                |
| Models    | Pohon C4.5, perbandingan model, dan uji prediksi                       |
| Advisor   | Saran perawatan dan aturan                                             |
| Devices   | Status perangkat dan pengelolaan kunci API                             |
| Settings  | Ambang batas, interval analisis, dan kalibrasi area (ROI) kamera       |

Halaman login memakai akun admin atau viewer. Hanya admin yang dapat mengubah data
dan pengaturan.

---

## Teknologi

| Bagian        | Teknologi                                         |
| ------------- | ------------------------------------------------- |
| Framework     | React 19, TypeScript, Vite                        |
| UI            | Tailwind CSS 4, shadcn/ui                         |
| Routing       | TanStack Router (file-based routes)               |
| Data server   | TanStack Query, TanStack Table, Axios             |
| State klien   | Zustand                                           |
| Formulir      | React Hook Form, Zod                              |
| Grafik        | Recharts                                          |
| Pengujian     | Vitest                                            |

---

## Menjalankan

Kebutuhan: Node.js 22 (atau 20.19 ke atas), pnpm, dan API Nutrify yang sudah berjalan di
http://127.0.0.1:5000. Cek versi Node dengan node -v, karena Node versi lama (misalnya 18)
membuat instalasi gagal.

Dari folder frontend:

bash
pnpm install
cp .env.example .env
pnpm dev


Di Windows PowerShell, ganti cp .env.example .env dengan Copy-Item .env.example .env.

Aplikasi terbuka di http://localhost:5173. Masuk dengan ADMIN_EMAIL dan ADMIN_PASSWORD
dari backend/.env.

### Variabel lingkungan

| Variabel            | Fungsi                                                            |
| ------------------- | ----------------------------------------------------------------- |
| VITE_API_BASE_URL | Alamat API backend, contoh http://127.0.0.1:5000/api            |

---

## Perintah

| Perintah                    | Fungsi                                            |
| --------------------------- | ------------------------------------------------- |
| pnpm dev                  | Menjalankan server pengembangan                   |
| pnpm build                | Pemeriksaan tipe lalu build produksi              |
| pnpm preview              | Pratinjau hasil build                             |
| pnpm lint                 | Menjalankan ESLint                                |
| pnpm format               | Merapikan semua berkas dengan Prettier            |
| pnpm format:check         | Memeriksa format tanpa mengubah berkas            |
| pnpm knip                 | Mencari berkas, ekspor, dan dependensi tak terpakai |
| pnpm test                 | Menjalankan pengujian sekali di browser headless  |
| pnpm test:browser:install | Memasang browser untuk pengujian                  |

---

## Struktur


src/
├── components/   Komponen UI bersama
├── config/       Konfigurasi aplikasi
├── context/      React context
├── features/     Modul per fitur: dashboard, live, plants, sensors, history,
│                 dataset, models, advisor, devices, settings, auth, alerts, errors
├── hooks/        Hook bersama
├── lib/          Utilitas bersama
├── locales/      Teks antarmuka (id.ts)
├── routes/       Rute TanStack Router
├── stores/       Store Zustand
├── styles/       Gaya global
└── test-utils/   Pembantu pengujian


src/routeTree.gen.ts dibuat otomatis oleh TanStack Router, jangan diubah manual.

---

## Konvensi

- Semua teks antarmuka berbahasa Indonesia disimpan di src/locales/id.ts.
- Kode dan nama berkas memakai bahasa Inggris. Dokumen teknis di docs/ juga berbahasa Inggris.
- Data dari server melalui TanStack Query. Sesi login dan state antarmuka memakai Zustand.
- Waktu dari API berformat UTC dan ditampilkan dalam zona Asia/Jakarta.
- Token login disimpan di localStorage dan berlaku 12 jam. Alasannya ada di
  [ADR 0005](../docs/adr/0005-token-in-local-storage.md).

---

## Lisensi

Berbasis [shadcn-admin](https://github.com/satnaing/shadcn-admin) karya Sat Naing,
dirilis di bawah Lisensi MIT. Lihat [LICENSE](LICENSE).